from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from app.core.config import settings
from app.core.logging import get_logger
from app.database.session import get_db_session
from app.auth import (
    auth_service,
    AuthenticationError,
    UserNotFoundError,
    UserInactiveError,
    InvalidCredentialsError,
    TokenExpiredError,
    InvalidTokenError
)
from app.middleware.auth import get_current_user
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RefreshTokenRequest,
    AccessTokenResponse,
    VerifyEmailRequest,
    UserInfo,
    MessageResponse,
    ErrorResponse
)
from app.models.user import User

logger = get_logger("app.api.auth")

# Create router
router = APIRouter(prefix="/auth", tags=["Authentication"])
security = HTTPBearer()


@router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
    summary="User login",
    description="Authenticate user with username and password (LDAP or local)"
)
async def login(
    request: LoginRequest,
    db: AsyncSession = Depends(get_db_session)
) -> Any:
    """Login endpoint"""
    try:
        logger.info(f"Login attempt for user: {request.username}")
        
        # Authenticate user
        user, tokens = await auth_service.authenticate_user(
            username=request.username,
            password=request.password,
            db=db
        )
        
        # Prepare user info
        user_info = UserInfo(
            id=user.id,
            username=user.username,
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            status=user.status,
            is_ldap_user=user.is_ldap_user,
            department=user.department,
            title=user.title,
            phone=user.phone,
            manager=user.manager,
            employee_id=user.employee_id,
            last_login_at=user.last_login_at,
            created_at=user.created_at,
            permissions=auth_service._get_user_permissions(user)
        )
        
        logger.info(f"User logged in successfully: {user.username}")
        
        return LoginResponse(
            user=user_info,
            access_token=tokens["access_token"],
            refresh_token=tokens["refresh_token"],
            token_type=tokens["token_type"],
            expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
        
    except InvalidCredentialsError:
        logger.warning(f"Invalid credentials for user: {request.username}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )
    except UserInactiveError:
        logger.warning(f"Inactive user login attempt: {request.username}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive"
        )
    except UserNotFoundError:
        logger.warning(f"User not found: {request.username}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )
    except AuthenticationError as e:
        logger.error(f"Authentication error for user {request.username}: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication failed"
        )
    except Exception as e:
        logger.error(f"Unexpected error during login: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post(
    "/refresh",
    response_model=AccessTokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Refresh access token",
    description="Get new access token using refresh token"
)
async def refresh_token(
    request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db_session)
) -> Any:
    """Refresh token endpoint"""
    try:
        logger.debug("Token refresh attempt")
        
        # Refresh access token
        tokens = await auth_service.refresh_token(
            refresh_token=request.refresh_token,
            db=db
        )
        
        logger.info("Token refreshed successfully")
        
        return AccessTokenResponse(
            access_token=tokens["access_token"],
            token_type=tokens["token_type"],
            expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
        
    except TokenExpiredError:
        logger.warning("Expired refresh token used")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired"
        )
    except InvalidTokenError:
        logger.warning("Invalid refresh token used")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )
    except UserNotFoundError:
        logger.warning("User not found during token refresh")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    except UserInactiveError:
        logger.warning("Inactive user attempted token refresh")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive"
        )
    except AuthenticationError as e:
        logger.error(f"Authentication error during token refresh: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token refresh failed"
        )
    except Exception as e:
        logger.error(f"Unexpected error during token refresh: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post(
    "/logout",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="User logout",
    description="Logout current user"
)
async def logout(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
) -> Any:
    """Logout endpoint"""
    try:
        logger.info(f"Logout request for user: {current_user.username}")
        
        # Update logout timestamp
        await auth_service.logout_user(current_user.id, db)
        
        logger.info(f"User logged out successfully: {current_user.username}")
        
        return MessageResponse(
            message="Logged out successfully",
            success=True
        )
        
    except Exception as e:
        logger.error(f"Error during logout: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Logout failed"
        )


@router.get(
    "/me",
    response_model=UserInfo,
    status_code=status.HTTP_200_OK,
    summary="Get current user info",
    description="Get information about the currently authenticated user"
)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
) -> Any:
    """Get current user info endpoint"""
    try:
        logger.debug(f"User info request for: {current_user.username}")
        
        return UserInfo(
            id=current_user.id,
            username=current_user.username,
            email=current_user.email,
            full_name=current_user.full_name,
            role=current_user.role,
            status=current_user.status,
            is_ldap_user=current_user.is_ldap_user,
            department=current_user.department,
            title=current_user.title,
            phone=current_user.phone,
            manager=current_user.manager,
            employee_id=current_user.employee_id,
            last_login_at=current_user.last_login_at,
            created_at=current_user.created_at,
            permissions=auth_service._get_user_permissions(current_user)
        )
        
    except Exception as e:
        logger.error(f"Error getting user info: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user information"
        )


# Password change endpoint removed - handled by LDAP


# User registration removed - users are managed through LDAP


# Forgot password endpoint removed - handled by LDAP


# Reset password endpoint removed - handled by LDAP


@router.get(
    "/health",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Auth service health check",
    description="Check if authentication service is healthy"
)
async def auth_health_check() -> Any:
    """Auth service health check"""
    try:
        # Test LDAP connection if enabled
        ldap_status = "disabled"
        if settings.LDAP_ENABLED:
            try:
                auth_service.ldap_service.test_connection()
                ldap_status = "healthy"
            except Exception:
                ldap_status = "unhealthy"
        
        return MessageResponse(
            message=f"Authentication service is healthy (LDAP: {ldap_status})",
            success=True
        )
        
    except Exception as e:
        logger.error(f"Auth health check failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service is unhealthy"
        )