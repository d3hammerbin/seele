from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
import time
from typing import Callable

from app.core.metrics import metrics, system_metrics
from app.core.logging import get_logger

logger = get_logger("app.middleware.metrics")


class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware to collect HTTP request metrics"""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        self.system_metrics = system_metrics
        
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip metrics collection for metrics endpoints to avoid recursion
        if request.url.path.startswith("/metrics") or request.url.path.startswith("/health"):
            return await call_next(request)
            
        start_time = time.time()
        
        # Increment request counter
        metrics.counter(
            "http_requests_total",
            labels={
                "method": request.method,
                "endpoint": request.url.path,
                "client_ip": request.client.host if request.client else "unknown"
            }
        )
        
        # Track concurrent requests
        metrics.gauge("http_requests_active", 1.0)
        
        try:
            # Process request
            response = await call_next(request)
            
            # Calculate request duration
            duration = time.time() - start_time
            
            # Record response metrics
            metrics.counter(
                "http_responses_total",
                labels={
                    "method": request.method,
                    "endpoint": request.url.path,
                    "status_code": str(response.status_code),
                    "status_class": f"{response.status_code // 100}xx"
                }
            )
            
            # Record request duration
            metrics.histogram(
                "http_request_duration_seconds",
                duration,
                labels={
                    "method": request.method,
                    "endpoint": request.url.path,
                    "status_code": str(response.status_code)
                }
            )
            
            # Record response size if available
            if hasattr(response, 'headers') and 'content-length' in response.headers:
                try:
                    size = int(response.headers['content-length'])
                    metrics.histogram(
                        "http_response_size_bytes",
                        size,
                        labels={
                            "method": request.method,
                            "endpoint": request.url.path
                        }
                    )
                except (ValueError, TypeError):
                    pass
            
            # Log slow requests
            if duration > 1.0:  # Log requests taking more than 1 second
                logger.warning(
                    f"Slow request detected",
                    extra={
                        "method": request.method,
                        "path": request.url.path,
                        "duration": duration,
                        "status_code": response.status_code
                    }
                )
            
            return response
            
        except Exception as e:
            # Record error metrics
            duration = time.time() - start_time
            
            metrics.counter(
                "http_requests_errors_total",
                labels={
                    "method": request.method,
                    "endpoint": request.url.path,
                    "error_type": type(e).__name__
                }
            )
            
            logger.error(
                f"Request error: {str(e)}",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "duration": duration,
                    "error": str(e)
                }
            )
            
            raise
            
        finally:
            # Decrement active requests counter
            metrics.gauge("http_requests_active", -1.0)
            
            # System metrics are collected automatically by the SystemMetricsCollector
            # No manual update needed here


class DatabaseMetricsMiddleware(BaseHTTPMiddleware):
    """Middleware to collect database operation metrics"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # This middleware would hook into SQLAlchemy events
        # For now, we'll just pass through
        return await call_next(request)


class CustomMetricsMiddleware(BaseHTTPMiddleware):
    """Middleware for custom business metrics"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        
        # Example: Track API usage by user
        if hasattr(request.state, 'user') and request.state.user:
            metrics.counter(
                "api_calls_by_user",
                labels={
                    "user_id": str(request.state.user.id),
                    "endpoint": request.url.path,
                    "method": request.method
                }
            )
        
        # Example: Track authentication attempts
        if request.url.path == "/auth/login":
            if response.status_code == 200:
                metrics.counter("auth_login_success_total")
            else:
                metrics.counter("auth_login_failure_total")
        
        # Example: Track file uploads
        if request.method == "POST" and "upload" in request.url.path:
            if response.status_code in [200, 201]:
                metrics.counter("file_uploads_success_total")
            else:
                metrics.counter("file_uploads_failure_total")
        
        return response