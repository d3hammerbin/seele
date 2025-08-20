from typing import Optional, List, Callable
from fastapi import Request, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import logging

from app.core.config import settings
from app.core.logging import get_logger
from app.auth import auth_service, TokenExpiredError, InvalidTokenError, AuthenticationError
from app.database.session import get_db_session

logger = get_logger("app.middleware.auth")

# Security scheme for FastAPI docs
security = HTTPBearer(auto_error=False)


class AuthMiddleware(BaseHTTPMiddleware):
    """Authentication middleware for FastAPI"""
    
    def __init__(self, app, exclude_paths: Optional[List[str]] = None):
        super().__init__(app)
        self.exclude_paths = exclude_paths or [
            "/",
            "/health",
            "/docs",
            "/redoc",
            "/openapi.json",
            "/api/v1/auth/login",
            "/api/v1/auth/refresh",
            "/api/v1/auth/register",
            "/api/v1/auth/forgot-password",
            "/api/v1/auth/reset-password",
            "/api/v1/auth/verify-email",
        ]
        
        logger.info(f"Auth middleware initialized with {len(self.exclude_paths)} excluded paths")
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request through authentication middleware"""
        
        # Skip authentication for excluded paths
        if self._should_exclude_path(request.url.path):
            return await call_next(request)
        
        # Skip authentication for OPTIONS requests (CORS preflight)
        if request.method == "OPTIONS":
            return await call_next(request)
        
        try:
            # Extract and verify token
            user = await self._authenticate_request(request)
            
            # Add user to request state
            request.state.current_user = user
            
            # Continue with request
            response = await call_next(request)
            
            return response
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Unexpected error in auth middleware: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Internal server error"
            )
    
    def _should_exclude_path(self, path: str) -> bool:
        """Check if path should be excluded from authentication"""
        for exclude_path in self.exclude_paths:
            if path.startswith(exclude_path):
                return True
        return False
    
    async def _authenticate_request(self, request: Request):
        """Authenticate request and return user"""
        # Get authorization header
        authorization = request.headers.get("Authorization")
        
        if not authorization:
            logger.warning(f"Missing authorization header for {request.url.path}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing authorization header",
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        # Extract token
        try:
            scheme, token = authorization.split(" ", 1)
            if scheme.lower() != "bearer":
                raise ValueError("Invalid scheme")
        except ValueError:
            logger.warning(f"Invalid authorization header format for {request.url.path}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authorization header format",
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        # Verify token and get user
        try:
            async with get_db_session() as db:
                user = await auth_service.get_current_user(token, db)
                return user
                
        except TokenExpiredError:
            logger.warning(f"Expired token used for {request.url.path}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired",
                headers={"WWW-Authenticate": "Bearer"}
            )
        except InvalidTokenError:
            logger.warning(f"Invalid token used for {request.url.path}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token",
                headers={"WWW-Authenticate": "Bearer"}
            )
        except AuthenticationError as e:
            logger.warning(f"Authentication error for {request.url.path}: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=str(e),
                headers={"WWW-Authenticate": "Bearer"}
            )
        except Exception as e:
            logger.error(f"Unexpected error during authentication: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Authentication service error"
            )


def get_current_user_dependency():
    """FastAPI dependency to get current user from request state"""
    def _get_current_user(request: Request):
        user = getattr(request.state, 'current_user', None)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not authenticated"
            )
        return user
    
    return _get_current_user


def require_permissions(required_permissions: List[str]):
    """Decorator to require specific permissions"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # Get request from args (assuming it's the first argument)
            request = None
            for arg in args:
                if isinstance(arg, Request):
                    request = arg
                    break
            
            if not request:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Request object not found"
                )
            
            user = getattr(request.state, 'current_user', None)
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User not authenticated"
                )
            
            # Check permissions
            user_permissions = auth_service._get_user_permissions(user)
            
            for permission in required_permissions:
                if permission not in user_permissions:
                    logger.warning(
                        f"User {user.username} lacks permission {permission} for {request.url.path}"
                    )
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=f"Insufficient permissions. Required: {permission}"
                    )
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator


def require_roles(required_roles: List[str]):
    """Decorator to require specific roles"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # Get request from args
            request = None
            for arg in args:
                if isinstance(arg, Request):
                    request = arg
                    break
            
            if not request:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Request object not found"
                )
            
            user = getattr(request.state, 'current_user', None)
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User not authenticated"
                )
            
            # Check roles
            if user.role.value not in required_roles:
                logger.warning(
                    f"User {user.username} with role {user.role.value} lacks required roles {required_roles} for {request.url.path}"
                )
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Insufficient role. Required one of: {required_roles}"
                )
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator


class AdminRequired:
    """Dependency class to require admin role"""
    
    def __call__(self, request: Request):
        user = getattr(request.state, 'current_user', None)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not authenticated"
            )
        
        if user.role.value != "admin":
            logger.warning(
                f"Non-admin user {user.username} attempted to access admin endpoint: {request.url.path}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin access required"
            )
        
        return user


class ManagerRequired:
    """Dependency class to require manager or admin role"""
    
    def __call__(self, request: Request):
        user = getattr(request.state, 'current_user', None)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not authenticated"
            )
        
        if user.role.value not in ["admin", "manager"]:
            logger.warning(
                f"User {user.username} with role {user.role.value} attempted to access manager endpoint: {request.url.path}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Manager or admin access required"
            )
        
        return user


# Dependency instances
get_current_user = get_current_user_dependency()
admin_required = AdminRequired()
manager_required = ManagerRequired()