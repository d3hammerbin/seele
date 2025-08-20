#!/usr/bin/env python3
"""
Authentication service for Seele Resource Management System.

This module provides authentication and authorization services including:
- User authentication (local and LDAP)
- Token management
- Permission checking
- Session management
"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import verify_token
# verify_password import removed - handled by LDAP
from app.models.user import User
from app.services.user import UserService
from app.core.logging import logger


class AuthService:
    """
    Service class for authentication and authorization operations.
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_service = UserService(db)
    
    async def authenticate_user(self, username: str, password: str) -> Optional[User]:
        """
        Authenticate user with username/email and password.
        
        Args:
            username: Username or email
            password: Plain text password
            
        Returns:
            User if authentication successful, None otherwise
        """
        # Try local authentication first
        user = await self.user_service.authenticate(username, password)
        
        if user:
            logger.info(f"Local authentication successful for: {username}")
            return user
        
        # Try LDAP authentication if enabled
        if settings.LDAP_ENABLED:
            user = await self._authenticate_ldap(username, password)
            if user:
                logger.info(f"LDAP authentication successful for: {username}")
                return user
        
        logger.warning(f"Authentication failed for: {username}")
        return None
    
    async def _authenticate_ldap(self, username: str, password: str) -> Optional[User]:
        """
        Authenticate user against LDAP server.
        
        Args:
            username: Username
            password: Plain text password
            
        Returns:
            User if authentication successful, None otherwise
        """
        try:
            # This is a mock implementation
            # In a real implementation, you would use python-ldap or ldap3
            # to connect to the LDAP server and authenticate the user
            
            # Simulate LDAP authentication delay
            await asyncio.sleep(0.1)
            
            # Mock LDAP response using test users from ldap.txt
            ldap_test_users = {
                "admin": {"password": "admin123", "email": "admin@company.com", "full_name": "Super Administrator", "role": "admin"},
                "manager": {"password": "manager123", "email": "manager@company.com", "full_name": "Administrator", "role": "manager"},
                "jdoe": {"password": "password123", "email": "jdoe@company.com", "full_name": "John Doe", "role": "user"},
                "asmith": {"password": "password123", "email": "asmith@company.com", "full_name": "Alice Smith", "role": "user"},
                "bwilson": {"password": "password123", "email": "bwilson@company.com", "full_name": "Bob Wilson", "role": "user"},
                "support": {"password": "support123", "email": "support@company.com", "full_name": "Support User", "role": "user"}
            }
            
            if username in ldap_test_users and password == ldap_test_users[username]["password"]:
                # Check if user exists locally
                user = await self.user_service.get_by_username(username)
                
                if not user:
                    # Create user from LDAP data
                    from app.schemas.user import UserCreate
                    user_info = ldap_test_users[username]
                    user_data = UserCreate(
                        username=username,
                        email=user_info["email"],
                        full_name=user_info["full_name"],
                        password="dummy_password",  # This will be hashed but not used
                        ldap_dn=f"cn={username},ou=users,dc=test,dc=com"
                    )
                    user = await self.user_service.create(user_data)
                    logger.info(f"Created user from LDAP: {username}")
                
                return user
            
            return None
            
        except Exception as e:
            logger.error(f"LDAP authentication error: {str(e)}")
            return None
    
    async def create_tokens(self, user: User) -> Dict[str, str]:
        """
        Create access and refresh tokens for user.
        
        Args:
            user: User to create tokens for
            
        Returns:
            Dictionary containing access_token and refresh_token
        """
        from app.core.security import create_access_token, create_refresh_token
        
        access_token = create_access_token(
            subject=str(user.id),
            expires_delta=timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        
        refresh_token = create_refresh_token(subject=str(user.id))
        
        logger.info(f"Tokens created for user: {user.username}")
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer"
        }
    
    async def refresh_access_token(self, refresh_token: str) -> Optional[Dict[str, str]]:
        """
        Refresh access token using refresh token.
        
        Args:
            refresh_token: Refresh token
            
        Returns:
            New token dictionary if successful, None otherwise
        """
        try:
            # Verify refresh token
            user_id = verify_token(refresh_token)
            if not user_id:
                return None
            
            # Get user
            user = await self.user_service.get(int(user_id))
            if not user or not user.is_active:
                return None
            
            # Create new tokens
            return await self.create_tokens(user)
            
        except Exception as e:
            logger.error(f"Token refresh error: {str(e)}")
            return None
    
    async def verify_user_permissions(self, user: User, required_permissions: List[str]) -> bool:
        """
        Verify if user has required permissions.
        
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
    
    async def check_resource_access(
        self,
        user: User,
        resource_id: int,
        action: str = "read"
    ) -> bool:
        """
        Check if user has access to a specific resource.
        
        Args:
            user: User to check
            resource_id: Resource ID
            action: Action to perform (read, write, delete)
            
        Returns:
            True if user has access, False otherwise
        """
        from app.services.resource import ResourceService
        
        resource_service = ResourceService(self.db)
        
        # Admin users have access to everything
        is_admin = user.role.value == "admin"
        
        return await resource_service.check_access(
            resource_id=resource_id,
            user_id=user.id,
            is_admin=is_admin
        )
    
    async def get_user_roles(self, user_id: int) -> List[str]:
        """
        Get user roles.
        
        Args:
            user_id: User ID
            
        Returns:
            List of role names
        """
        user = await self.user_service.get(user_id)
        if not user:
            return []
        
        return [user.role.value] if user.role else []
    
    async def get_user_permissions(self, user_id: int) -> List[str]:
        """
        Get user permissions.
        
        Args:
            user_id: User ID
            
        Returns:
            List of permissions
        """
        user = await self.user_service.get(user_id)
        if not user:
            return []
        
        # Return permissions based on user role
        if user.role.value == "admin":
            return ["*"]  # Admin has all permissions
        elif user.role.value == "manager":
            return ["resources.*", "servers.*", "users.read"]
        elif user.role.value == "user":
            return ["resources.read", "resources.create", "resources.update_own"]
        elif user.role.value == "readonly":
            return ["resources.read", "servers.read", "users.read"]
        else:
            return []
    
    # Password change method removed - handled by LDAP
    
    async def validate_session(self, token: str) -> Optional[User]:
        """
        Validate user session token.
        
        Args:
            token: Access token
            
        Returns:
            User if session is valid, None otherwise
        """
        try:
            user_id = verify_token(token)
            if not user_id:
                return None
            
            user = await self.user_service.get(UUID(user_id))
            if not user or not user.is_active:
                return None
            
            return user
            
        except Exception as e:
            logger.error(f"Session validation error: {str(e)}")
            return None
    
    async def logout_user(self, user_id: int) -> bool:
        """
        Logout user (invalidate session).
        
        Note: In a real implementation, you might want to maintain
        a blacklist of invalidated tokens or use a token store.
        
        Args:
            user_id: User ID
            
        Returns:
            True if logout successful
        """
        logger.info(f"User logged out: {user_id}")
        return True
    
    async def get_login_attempts(self, username: str) -> int:
        """
        Get number of failed login attempts for username.
        
        Note: In a real implementation, you would store this in Redis
        or a similar cache with expiration.
        
        Args:
            username: Username
            
        Returns:
            Number of failed attempts
        """
        # Mock implementation
        return 0
    
    async def record_login_attempt(self, username: str, success: bool) -> None:
        """
        Record login attempt.
        
        Args:
            username: Username
            success: Whether login was successful
        """
        if success:
            logger.info(f"Successful login: {username}")
        else:
            logger.warning(f"Failed login attempt: {username}")
    
    async def is_account_locked(self, username: str) -> bool:
        """
        Check if account is locked due to too many failed attempts.
        
        Args:
            username: Username
            
        Returns:
            True if account is locked, False otherwise
        """
        attempts = await self.get_login_attempts(username)
        return attempts >= settings.MAX_LOGIN_ATTEMPTS