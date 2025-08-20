#!/usr/bin/env python3
"""
Security utilities for Seele Resource Management System.

This module provides authentication and authorization utilities including:
- JWT token creation and validation
- Password hashing and verification
- User authentication dependencies
- Permission checking utilities
"""

import secrets
from datetime import datetime, timedelta
from typing import Any, Dict, Optional, Union

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
# Password hashing removed - handled by LDAP
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.database.session import get_db
from app.models.user import User

# Password hashing removed - handled by LDAP

# HTTP Bearer token scheme
security = HTTPBearer()


# Password management is handled by LDAP - no local password functions needed


def create_access_token(
    subject: Union[str, Any], expires_delta: Optional[timedelta] = None
) -> str:
    """
    Create a JWT access token.
    
    Args:
        subject: Token subject (usually user ID)
        expires_delta: Token expiration time
        
    Returns:
        JWT token string
    """
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
        )
    
    to_encode = {"exp": expire, "sub": str(subject)}
    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )
    return encoded_jwt


def create_refresh_token(subject: Union[str, Any]) -> str:
    """
    Create a JWT refresh token.
    
    Args:
        subject: Token subject (usually user ID)
        
    Returns:
        JWT refresh token string
    """
    expire = datetime.utcnow() + timedelta(
        days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS
    )
    
    to_encode = {"exp": expire, "sub": str(subject), "type": "refresh"}
    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )
    return encoded_jwt


def verify_token(token: str) -> Optional[str]:
    """
    Verify and decode a JWT token.
    
    Args:
        token: JWT token string
        
    Returns:
        Token subject if valid, None otherwise
    """
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
        )
        token_data = payload.get("sub")
        if token_data is None:
            return None
        return str(token_data)
    except JWTError:
        return None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Get current authenticated user from JWT token.
    
    Args:
        credentials: HTTP authorization credentials
        db: Database session
        
    Returns:
        Current authenticated user
        
    Raises:
        HTTPException: If authentication fails
    """
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload
    from uuid import UUID
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(
            credentials.credentials, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
        )
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    # Get user directly from database by ID
    try:
        user_id_int = int(user_id)
    except ValueError:
        raise credentials_exception
    
    result = await db.execute(
        select(User)
        .where(User.id == user_id_int)
    )
    user = result.scalar_one_or_none()
    
    if user is None:
        raise credentials_exception
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Inactive user"
        )
    
    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Get current active user.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        Current active user
        
    Raises:
        HTTPException: If user is inactive
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    return current_user


async def get_current_admin_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Get current admin user.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        Current admin user
        
    Raises:
        HTTPException: If user is not admin
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    return current_user


def check_user_permissions(user: User, required_permissions: list[str]) -> bool:
    """
    Check if user has required permissions.
    
    Args:
        user: User to check
        required_permissions: List of required permissions
        
    Returns:
        True if user has all required permissions, False otherwise
    """
    if not user.is_active:
        return False
    
    # Admin users have all permissions
    if user.role.value == "admin":
        return True
    
    # For now, simplified permission system based on role
    # Manager role has most permissions except user management
    if user.role.value == "manager":
        # Managers can do most things except manage users
        restricted_perms = ["users.create", "users.delete", "users.update"]
        return not any(perm in restricted_perms for perm in required_permissions)
    
    # Regular users have limited permissions
    if user.role.value == "user":
        allowed_perms = ["resources.read", "resources.create", "resources.update_own"]
        return all(perm in allowed_perms for perm in required_permissions)
    
    # Readonly users can only read
    if user.role.value == "readonly":
        return all(perm.endswith(".read") for perm in required_permissions)
    
    return False


def generate_password_reset_token() -> str:
    """
    Generate a secure password reset token.
    
    Returns:
        Random token string
    """
    return secrets.token_urlsafe(32)


def generate_api_key() -> str:
    """
    Generate a secure API key.
    
    Returns:
        Random API key string
    """
    return secrets.token_urlsafe(32)


class PermissionChecker:
    """
    Permission checker dependency class.
    """
    
    def __init__(self, required_permissions: list[str]):
        self.required_permissions = required_permissions
    
    def __call__(self, current_user: User = Depends(get_current_user)) -> User:
        if not check_user_permissions(current_user, self.required_permissions):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        return current_user


# Common permission dependencies
require_admin = Depends(get_current_admin_user)
require_active_user = Depends(get_current_active_user)


def require_permission(resource: str, action: str):
    """
    Create a permission checker dependency.
    
    Args:
        resource: Resource name (e.g., 'users', 'resources')
        action: Action name (e.g., 'read', 'write', 'create', 'delete')
        
    Returns:
        PermissionChecker instance
    """
    permission = f"{resource}:{action}"
    return PermissionChecker([permission])


# Permission checkers for common operations
require_user_read = PermissionChecker(["user:read"])
require_user_write = PermissionChecker(["user:write"])
require_resource_read = PermissionChecker(["resource:read"])
require_resource_write = PermissionChecker(["resource:write"])
require_file_upload = PermissionChecker(["file:upload"])
require_file_download = PermissionChecker(["file:download"])