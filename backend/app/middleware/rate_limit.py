import time
import asyncio
from typing import Dict, Optional, Callable
from collections import defaultdict, deque
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import redis.asyncio as redis
import json
import logging

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger("app.middleware.rate_limit")


class RateLimitExceeded(HTTPException):
    """Rate limit exceeded exception"""
    
    def __init__(self, detail: str = "Rate limit exceeded", retry_after: Optional[int] = None):
        headers = {}
        if retry_after:
            headers["Retry-After"] = str(retry_after)
        
        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=detail,
            headers=headers
        )


class InMemoryRateLimiter:
    """In-memory rate limiter using sliding window"""
    
    def __init__(self):
        self.requests: Dict[str, deque] = defaultdict(deque)
        self.lock = asyncio.Lock()
    
    async def is_allowed(
        self,
        key: str,
        limit: int,
        window: int
    ) -> tuple[bool, int, int]:
        """Check if request is allowed
        
        Returns:
            (is_allowed, remaining_requests, reset_time)
        """
        async with self.lock:
            now = time.time()
            window_start = now - window
            
            # Clean old requests
            request_times = self.requests[key]
            while request_times and request_times[0] < window_start:
                request_times.popleft()
            
            # Check if limit exceeded
            current_requests = len(request_times)
            
            if current_requests >= limit:
                # Calculate reset time (when oldest request expires)
                reset_time = int(request_times[0] + window) if request_times else int(now + window)
                return False, 0, reset_time
            
            # Add current request
            request_times.append(now)
            
            remaining = limit - current_requests - 1
            reset_time = int(now + window)
            
            return True, remaining, reset_time
    
    async def cleanup_expired(self):
        """Clean up expired entries"""
        async with self.lock:
            now = time.time()
            keys_to_remove = []
            
            for key, request_times in self.requests.items():
                # Remove requests older than maximum window (1 hour)
                cutoff = now - 3600
                while request_times and request_times[0] < cutoff:
                    request_times.popleft()
                
                # Remove empty entries
                if not request_times:
                    keys_to_remove.append(key)
            
            for key in keys_to_remove:
                del self.requests[key]


class RedisRateLimiter:
    """Redis-based rate limiter using sliding window log"""
    
    def __init__(self, redis_url: str):
        self.redis_url = redis_url
        self.redis_client: Optional[redis.Redis] = None
    
    async def connect(self):
        """Connect to Redis"""
        try:
            self.redis_client = redis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=True
            )
            await self.redis_client.ping()
            logger.info("Connected to Redis for rate limiting")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self.redis_client = None
    
    async def is_allowed(
        self,
        key: str,
        limit: int,
        window: int
    ) -> tuple[bool, int, int]:
        """Check if request is allowed using Redis"""
        if not self.redis_client:
            # Fallback to allowing request if Redis is unavailable
            return True, limit - 1, int(time.time() + window)
        
        try:
            now = time.time()
            window_start = now - window
            
            # Use Redis pipeline for atomic operations
            pipe = self.redis_client.pipeline()
            
            # Remove expired entries
            pipe.zremrangebyscore(key, 0, window_start)
            
            # Count current requests
            pipe.zcard(key)
            
            # Add current request
            pipe.zadd(key, {str(now): now})
            
            # Set expiry for the key
            pipe.expire(key, window + 60)  # Add buffer for cleanup
            
            results = await pipe.execute()
            current_requests = results[1]
            
            if current_requests >= limit:
                # Remove the request we just added since it's not allowed
                await self.redis_client.zrem(key, str(now))
                
                # Get reset time (oldest request + window)
                oldest_requests = await self.redis_client.zrange(key, 0, 0, withscores=True)
                if oldest_requests:
                    reset_time = int(oldest_requests[0][1] + window)
                else:
                    reset_time = int(now + window)
                
                return False, 0, reset_time
            
            remaining = limit - current_requests - 1
            reset_time = int(now + window)
            
            return True, remaining, reset_time
            
        except Exception as e:
            logger.error(f"Redis rate limiting error: {e}")
            # Fallback to allowing request
            return True, limit - 1, int(time.time() + window)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware"""
    
    def __init__(self, app):
        super().__init__(app)
        
        # Initialize rate limiter
        if settings.REDIS_URL:
            self.limiter = RedisRateLimiter(settings.REDIS_URL)
        else:
            self.limiter = InMemoryRateLimiter()
            
        # Rate limit configurations
        self.rate_limits = {
            "default": {
                "requests": settings.RATE_LIMIT_REQUESTS,
                "window": settings.RATE_LIMIT_WINDOW
            },
            "auth": {
                "requests": 10,  # 10 requests per minute for auth endpoints
                "window": 60
            },
            "api": {
                "requests": settings.RATE_LIMIT_REQUESTS,
                "window": settings.RATE_LIMIT_WINDOW
            }
        }
        
        # Paths that should be excluded from rate limiting
        self.exclude_paths = [
            "/health",
            "/docs",
            "/redoc",
            "/openapi.json"
        ]
        
        logger.info(f"Rate limit middleware initialized with {type(self.limiter).__name__}")
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Apply rate limiting to requests"""
        
        # Skip rate limiting for excluded paths
        if self._should_exclude_path(request.url.path):
            return await call_next(request)
        
        # Connect to Redis if needed
        if isinstance(self.limiter, RedisRateLimiter) and not self.limiter.redis_client:
            await self.limiter.connect()
        
        # Get client identifier
        client_id = self._get_client_id(request)
        
        # Determine rate limit configuration
        rate_limit_config = self._get_rate_limit_config(request)
        
        # Create rate limit key
        rate_limit_key = f"rate_limit:{client_id}:{rate_limit_config['type']}"
        
        try:
            # Check rate limit
            is_allowed, remaining, reset_time = await self.limiter.is_allowed(
                rate_limit_key,
                rate_limit_config["requests"],
                rate_limit_config["window"]
            )
            
            if not is_allowed:
                retry_after = max(0, reset_time - int(time.time()))
                
                logger.warning(
                    "Rate limit exceeded",
                    extra={
                        "client_id": client_id,
                        "path": request.url.path,
                        "rate_limit_type": rate_limit_config['type'],
                        "retry_after": retry_after,
                        "event_type": "rate_limit_exceeded"
                    }
                )
                
                raise RateLimitExceeded(
                    detail=f"Rate limit exceeded. Try again in {retry_after} seconds.",
                    retry_after=retry_after
                )
            
            # Process request
            response = await call_next(request)
            
            # Add rate limit headers
            response.headers["X-RateLimit-Limit"] = str(rate_limit_config["requests"])
            response.headers["X-RateLimit-Remaining"] = str(remaining)
            response.headers["X-RateLimit-Reset"] = str(reset_time)
            response.headers["X-RateLimit-Window"] = str(rate_limit_config["window"])
            
            return response
            
        except RateLimitExceeded:
            raise
        except Exception as e:
            logger.error(f"Rate limiting error: {e}")
            # Continue with request if rate limiting fails
            return await call_next(request)
    
    def _should_exclude_path(self, path: str) -> bool:
        """Check if path should be excluded from rate limiting"""
        return any(path.startswith(exclude_path) for exclude_path in self.exclude_paths)
    
    def _get_client_id(self, request: Request) -> str:
        """Get client identifier for rate limiting"""
        # Try to get user ID from request state (if authenticated)
        user = getattr(request.state, 'current_user', None)
        if user:
            return f"user:{user.id}"
        
        # Fallback to IP address
        client_ip = self._get_client_ip(request)
        return f"ip:{client_ip}"
    
    def _get_client_ip(self, request: Request) -> str:
        """Get client IP address"""
        # Check for forwarded headers
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
        
        if request.client:
            return request.client.host
        
        return "unknown"
    
    def _get_rate_limit_config(self, request: Request) -> dict:
        """Get rate limit configuration for request"""
        path = request.url.path
        
        # Auth endpoints have stricter limits
        if path.startswith("/api/v1/auth/"):
            config = self.rate_limits["auth"].copy()
            config["type"] = "auth"
            return config
        
        # API endpoints
        if path.startswith("/api/"):
            config = self.rate_limits["api"].copy()
            config["type"] = "api"
            return config
        
        # Default rate limit
        config = self.rate_limits["default"].copy()
        config["type"] = "default"
        return config
    
    async def cleanup_task(self):
        """Background task to cleanup expired entries"""
        while True:
            try:
                if isinstance(self.limiter, InMemoryRateLimiter):
                    await self.limiter.cleanup_expired()
                
                # Sleep for 5 minutes
                await asyncio.sleep(300)
                
            except Exception as e:
                logger.error(f"Error in rate limit cleanup task: {e}")
                await asyncio.sleep(60)  # Retry after 1 minute


class IPWhitelistMiddleware(BaseHTTPMiddleware):
    """Middleware to whitelist specific IP addresses from rate limiting"""
    
    def __init__(self, app, whitelist_ips: Optional[list] = None):
        super().__init__(app)
        self.whitelist_ips = set(whitelist_ips or [])
        
        # Add common internal IPs
        self.whitelist_ips.update([
            "127.0.0.1",
            "::1",
            "localhost"
        ])
        
        logger.info(f"IP whitelist middleware initialized with {len(self.whitelist_ips)} whitelisted IPs")
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Check if IP is whitelisted"""
        
        client_ip = self._get_client_ip(request)
        
        # Mark request as whitelisted if IP is in whitelist
        if client_ip in self.whitelist_ips:
            request.state.ip_whitelisted = True
            logger.debug(f"Whitelisted IP detected: {client_ip}")
        
        return await call_next(request)
    
    def _get_client_ip(self, request: Request) -> str:
        """Get client IP address"""
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
        
        if request.client:
            return request.client.host
        
        return "unknown"