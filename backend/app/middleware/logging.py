import time
import uuid
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
import logging

from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger("app.middleware.logging")


class LoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for logging HTTP requests and responses"""
    
    def __init__(self, app):
        super().__init__(app)
        self.logger = get_logger("app.requests")
        
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request and log details"""
        
        # Generate request ID
        request_id = str(uuid.uuid4())
        
        # Add request ID to request state
        request.state.request_id = request_id
        
        # Start timing
        start_time = time.time()
        
        # Get client info
        client_ip = self._get_client_ip(request)
        user_agent = request.headers.get("user-agent", "")
        
        # Get user info if available
        user_info = self._get_user_info(request)
        
        # Log request start
        self.logger.info(
            "Request started",
            extra={
                "request_id": request_id,
                "method": request.method,
                "url": str(request.url),
                "path": request.url.path,
                "query_params": dict(request.query_params),
                "client_ip": client_ip,
                "user_agent": user_agent,
                "user_info": user_info,
                "headers": dict(request.headers) if settings.LOG_LEVEL == "DEBUG" else {},
                "event_type": "request_start"
            }
        )
        
        # Process request
        try:
            response = await call_next(request)
            
            # Calculate processing time
            process_time = time.time() - start_time
            
            # Log successful response
            self.logger.info(
                "Request completed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "url": str(request.url),
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "process_time": round(process_time, 4),
                    "client_ip": client_ip,
                    "user_info": user_info,
                    "response_headers": dict(response.headers) if settings.LOG_LEVEL == "DEBUG" else {},
                    "event_type": "request_complete"
                }
            )
            
            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id
            
            # Add processing time to response headers
            response.headers["X-Process-Time"] = str(round(process_time, 4))
            
            return response
            
        except Exception as e:
            # Calculate processing time
            process_time = time.time() - start_time
            
            # Log error
            self.logger.error(
                "Request failed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "url": str(request.url),
                    "path": request.url.path,
                    "process_time": round(process_time, 4),
                    "client_ip": client_ip,
                    "user_info": user_info,
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "event_type": "request_error"
                },
                exc_info=True
            )
            
            # Re-raise the exception
            raise
    
    def _get_client_ip(self, request: Request) -> str:
        """Get client IP address from request"""
        # Check for forwarded headers (when behind proxy/load balancer)
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            # Take the first IP in the chain
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
        
        # Fallback to direct client IP
        if request.client:
            return request.client.host
        
        return "unknown"
    
    def _get_user_info(self, request: Request) -> dict:
        """Get user information from request state"""
        user = getattr(request.state, 'current_user', None)
        if user:
            return {
                "user_id": user.id,
                "username": user.username,
                "role": user.role.value,
                "is_ldap_user": user.is_ldap_user
            }
        return {}
    
    def _should_log_body(self, request: Request) -> bool:
        """Determine if request body should be logged"""
        # Only log body in debug mode
        if settings.LOG_LEVEL != "DEBUG":
            return False
        
        # Don't log body for certain content types
        content_type = request.headers.get("content-type", "")
        if any(ct in content_type.lower() for ct in [
            "multipart/form-data",
            "application/octet-stream",
            "image/",
            "video/",
            "audio/"
        ]):
            return False
        
        # Don't log body for certain paths
        sensitive_paths = [
            "/api/v1/auth/login",
            "/api/v1/auth/register",
            "/api/v1/auth/change-password",
            "/api/v1/auth/reset-password"
        ]
        
        if request.url.path in sensitive_paths:
            return False
        
        return True


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Middleware to add request context to all log messages"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Add request context to logging"""
        
        # Get or create request ID
        request_id = getattr(request.state, 'request_id', str(uuid.uuid4()))
        
        # Create context filter
        class RequestContextFilter(logging.Filter):
            def filter(self, record):
                record.request_id = request_id
                record.path = request.url.path
                record.method = request.method
                return True
        
        # Add filter to all loggers
        context_filter = RequestContextFilter()
        
        # Get all loggers and add filter
        loggers_to_update = [
            logging.getLogger("app"),
            logging.getLogger("app.auth"),
            logging.getLogger("app.database"),
            logging.getLogger("app.services"),
            logging.getLogger("app.api"),
        ]
        
        for logger_obj in loggers_to_update:
            logger_obj.addFilter(context_filter)
        
        try:
            response = await call_next(request)
            return response
        finally:
            # Remove filter after request
            for logger_obj in loggers_to_update:
                logger_obj.removeFilter(context_filter)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Middleware to add security headers to responses"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Add security headers to response"""
        
        response = await call_next(request)
        
        # Add security headers
        security_headers = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "Content-Security-Policy": (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: https:; "
                "font-src 'self' data:; "
                "connect-src 'self'; "
                "frame-ancestors 'none';"
            )
        }
        
        # Add HSTS header for HTTPS
        if request.url.scheme == "https":
            security_headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        
        # Apply headers
        for header, value in security_headers.items():
            response.headers[header] = value
        
        return response


class PerformanceMiddleware(BaseHTTPMiddleware):
    """Middleware to track performance metrics"""
    
    def __init__(self, app):
        super().__init__(app)
        self.logger = get_logger("app.performance")
        
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Track request performance"""
        
        start_time = time.time()
        
        # Process request
        response = await call_next(request)
        
        # Calculate metrics
        process_time = time.time() - start_time
        
        # Log performance metrics for slow requests
        if process_time > settings.SLOW_REQUEST_THRESHOLD:
            self.logger.warning(
                "Slow request detected",
                extra={
                    "request_id": getattr(request.state, 'request_id', 'unknown'),
                    "method": request.method,
                    "path": request.url.path,
                    "process_time": round(process_time, 4),
                    "status_code": response.status_code,
                    "event_type": "slow_request"
                }
            )
        
        # Add performance headers
        response.headers["X-Response-Time"] = str(round(process_time * 1000, 2))  # in milliseconds
        
        return response