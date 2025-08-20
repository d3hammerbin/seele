from typing import Optional, Dict, Any, Tuple
from datetime import datetime, timezone
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.core.logging import get_logger
from app.models.user import User, UserRole, UserStatus
from app.auth.ldap_service import LDAPService, LDAPConnectionError, LDAPAuthenticationError
from app.auth.jwt_service import JWTService, JWTError, TokenExpiredError, InvalidTokenError
from app.database.session import get_db_session

logger = get_logger("app.auth.service")


class AuthenticationError(Exception):
    """Authentication related errors"""
    pass


class UserNotFoundError(AuthenticationError):
    """User not found error"""
    pass


class UserInactiveError(AuthenticationError):
    """User inactive error"""
    pass


class InvalidCredentialsError(AuthenticationError):
    """Invalid credentials error"""
    pass


class AuthService:
    """Authentication service that integrates LDAP and JWT"""
    
    def __init__(self):
        self.ldap_service = LDAPService()
        self.jwt_service = JWTService()
        
        logger.info("Authentication service initialized")
    
    async def authenticate_user(
        self,
        username: str,
        password: str,
        db: AsyncSession
    ) -> Tuple[User, Dict[str, str]]:
        """Authenticate user and return user object with tokens"""
        try:
            logger.info(f"Attempting to authenticate user: {username}")
            
            # First, try to authenticate with LDAP
            ldap_user_data = None
            if settings.LDAP_ENABLED:
                try:
                    ldap_user_data = await self._authenticate_with_ldap(username, password)
                    logger.info(f"LDAP authentication successful for user: {username}")
                except LDAPAuthenticationError as e:
                    logger.warning(f"LDAP authentication failed for user {username}: {e}")
                    # Continue to local authentication
                except LDAPConnectionError as e:
                    logger.error(f"LDAP connection error: {e}")
                    # Continue to local authentication
            
            # Get or create user in database
            user = await self._get_or_create_user(db, username, ldap_user_data)
            
            # If LDAP authentication failed, try local authentication
            if not ldap_user_data:
                if not await self._authenticate_local_user(user, password):
                    logger.warning(f"Local authentication failed for user: {username}")
                    raise InvalidCredentialsError("Invalid username or password")
                logger.info(f"Local authentication successful for user: {username}")
            
            # Check if user is active
            if not user.is_active():
                logger.warning(f"Inactive user attempted login: {username}")
                raise UserInactiveError("User account is inactive")
            
            # Update last login
            await self._update_last_login(db, user)
            
            # Generate tokens
            user_data = self._prepare_user_data_for_token(user)
            tokens = self.jwt_service.create_token_pair(str(user.id), user_data)
            
            logger.info(f"User authenticated successfully: {username}")
            return user, tokens
            
        except (AuthenticationError, JWTError):
            raise
        except Exception as e:
            logger.error(f"Unexpected error during authentication: {e}")
            raise AuthenticationError(f"Authentication failed: {e}")
    
    async def _authenticate_with_ldap(self, username: str, password: str) -> Dict[str, Any]:
        """Authenticate user with LDAP"""
        try:
            # Authenticate with LDAP
            if not self.ldap_service.authenticate_user(username, password):
                raise LDAPAuthenticationError("LDAP authentication failed")
            
            # Get user details from LDAP
            user_data = self.ldap_service.get_user_details(username)
            if not user_data:
                raise LDAPAuthenticationError("Could not retrieve user details from LDAP")
            
            return user_data
            
        except (LDAPConnectionError, LDAPAuthenticationError):
            raise
        except Exception as e:
            logger.error(f"Error during LDAP authentication: {e}")
            raise LDAPAuthenticationError(f"LDAP authentication error: {e}")
    
    async def _get_or_create_user(
        self,
        db: AsyncSession,
        username: str,
        ldap_data: Optional[Dict[str, Any]] = None
    ) -> User:
        """Get existing user or create new one"""
        try:
            # Try to find existing user
            result = await db.execute(
                select(User).where(User.username == username)
            )
            user = result.scalar_one_or_none()
            
            if user:
                # Update user with LDAP data if available
                if ldap_data:
                    await self._update_user_from_ldap(db, user, ldap_data)
                return user
            
            # Create new user
            if ldap_data:
                user = User.from_ldap_data(ldap_data)
            else:
                # Create basic user for local authentication
                user = User(
                    username=username,
                    email=f"{username}@{settings.APP_DOMAIN}",
                    full_name=username.title(),
                    role=UserRole.USER,
                    status=UserStatus.ACTIVE,
                    is_ldap_user=False
                )
            
            db.add(user)
            await db.commit()
            await db.refresh(user)
            
            logger.info(f"New user created: {username}")
            return user
            
        except Exception as e:
            await db.rollback()
            logger.error(f"Error getting or creating user: {e}")
            raise AuthenticationError(f"Error managing user: {e}")
    
    async def _update_user_from_ldap(
        self,
        db: AsyncSession,
        user: User,
        ldap_data: Dict[str, Any]
    ) -> None:
        """Update user with LDAP data"""
        try:
            # Update user fields from LDAP
            user.email = ldap_data.get('email', user.email)
            user.full_name = ldap_data.get('full_name', user.full_name)
            user.department = ldap_data.get('department', user.department)
            user.title = ldap_data.get('title', user.title)
            user.phone = ldap_data.get('phone', user.phone)
            user.manager = ldap_data.get('manager', user.manager)
            user.employee_id = ldap_data.get('employee_id', user.employee_id)
            user.ldap_dn = ldap_data.get('dn', user.ldap_dn)
            user.is_ldap_user = True
            user.updated_at = datetime.now(timezone.utc)
            
            await db.commit()
            logger.debug(f"User updated from LDAP: {user.username}")
            
        except Exception as e:
            await db.rollback()
            logger.error(f"Error updating user from LDAP: {e}")
            raise
    
    async def _authenticate_local_user(self, user: User, password: str) -> bool:
        """Authenticate user with local password"""
        if not user.password_hash:
            return False
        
        return self.jwt_service.verify_password(password, user.password_hash)
    
    async def _update_last_login(self, db: AsyncSession, user: User) -> None:
        """Update user's last login timestamp"""
        try:
            user.last_login_at = datetime.now(timezone.utc)
            user.login_count += 1
            await db.commit()
            
        except Exception as e:
            await db.rollback()
            logger.error(f"Error updating last login: {e}")
    
    def _prepare_user_data_for_token(self, user: User) -> Dict[str, Any]:
        """Prepare user data for JWT token"""
        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role.value,
            "is_active": user.is_active(),
            "permissions": self._get_user_permissions(user)
        }
    
    def _get_user_permissions(self, user: User) -> list[str]:
        """Get user permissions based on role"""
        permissions = []
        
        if user.role == UserRole.ADMIN:
            permissions.extend([
                "users:read", "users:write", "users:delete",
                "servers:read", "servers:write", "servers:delete",
                "resources:read", "resources:write", "resources:delete",
                "audit:read", "system:admin"
            ])
        elif user.role == UserRole.MANAGER:
            permissions.extend([
                "users:read", "users:write",
                "servers:read", "servers:write",
                "resources:read", "resources:write",
                "audit:read"
            ])
        elif user.role == UserRole.USER:
            permissions.extend([
                "servers:read", "resources:read"
            ])
        
        return permissions
    
    async def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify JWT token and return payload"""
        try:
            return self.jwt_service.verify_token(token)
        except (TokenExpiredError, InvalidTokenError, JWTError):
            raise
    
    async def refresh_token(self, refresh_token: str, db: AsyncSession) -> Dict[str, str]:
        """Refresh access token"""
        try:
            # Verify refresh token
            payload = self.jwt_service.verify_token(refresh_token, "refresh")
            user_id = payload.get("sub")
            
            if not user_id:
                raise InvalidTokenError("Invalid refresh token")
            
            # Get user from database
            result = await db.execute(
                select(User).where(User.id == int(user_id))
            )
            user = result.scalar_one_or_none()
            
            if not user:
                raise UserNotFoundError("User not found")
            
            if not user.is_active():
                raise UserInactiveError("User account is inactive")
            
            # Create new access token
            user_data = self._prepare_user_data_for_token(user)
            new_access_token = self.jwt_service.refresh_access_token(refresh_token, user_data)
            
            return {
                "access_token": new_access_token,
                "token_type": "bearer"
            }
            
        except (TokenExpiredError, InvalidTokenError, JWTError, AuthenticationError):
            raise
        except Exception as e:
            logger.error(f"Error refreshing token: {e}")
            raise AuthenticationError(f"Token refresh failed: {e}")
    
    async def get_current_user(self, token: str, db: AsyncSession) -> User:
        """Get current user from token"""
        try:
            # Verify token
            payload = await self.verify_token(token)
            user_id = payload.get("user_id")
            
            if not user_id:
                raise InvalidTokenError("Invalid token: missing user ID")
            
            # Get user from database
            result = await db.execute(
                select(User).where(User.id == user_id)
            )
            user = result.scalar_one_or_none()
            
            if not user:
                raise UserNotFoundError("User not found")
            
            if not user.is_active():
                raise UserInactiveError("User account is inactive")
            
            return user
            
        except (TokenExpiredError, InvalidTokenError, JWTError, AuthenticationError):
            raise
        except Exception as e:
            logger.error(f"Error getting current user: {e}")
            raise AuthenticationError(f"Error getting current user: {e}")
    
    async def logout_user(self, user_id: int, db: AsyncSession) -> None:
        """Logout user (update last logout time)"""
        try:
            result = await db.execute(
                select(User).where(User.id == user_id)
            )
            user = result.scalar_one_or_none()
            
            if user:
                user.last_logout_at = datetime.now(timezone.utc)
                await db.commit()
                logger.info(f"User logged out: {user.username}")
            
        except Exception as e:
            await db.rollback()
            logger.error(f"Error during logout: {e}")
    
    async def change_password(
        self,
        user_id: int,
        old_password: str,
        new_password: str,
        db: AsyncSession
    ) -> bool:
        """Change user password (for local users only)"""
        try:
            result = await db.execute(
                select(User).where(User.id == user_id)
            )
            user = result.scalar_one_or_none()
            
            if not user:
                raise UserNotFoundError("User not found")
            
            if user.is_ldap_user:
                raise AuthenticationError("Cannot change password for LDAP users")
            
            # Verify old password
            if not user.password_hash or not self.jwt_service.verify_password(old_password, user.password_hash):
                raise InvalidCredentialsError("Invalid current password")
            
            # Set new password
            user.password_hash = self.jwt_service.hash_password(new_password)
            user.password_changed_at = datetime.now(timezone.utc)
            user.updated_at = datetime.now(timezone.utc)
            
            await db.commit()
            
            logger.info(f"Password changed for user: {user.username}")
            return True
            
        except (AuthenticationError, UserNotFoundError, InvalidCredentialsError):
            raise
        except Exception as e:
            await db.rollback()
            logger.error(f"Error changing password: {e}")
            raise AuthenticationError(f"Error changing password: {e}")
    
    async def reset_password(self, token: str, new_password: str, db: AsyncSession) -> bool:
        """Reset password using reset token"""
        try:
            # Verify reset token
            user_id = self.jwt_service.verify_password_reset_token(token)
            if not user_id:
                raise InvalidTokenError("Invalid or expired reset token")
            
            # Get user
            result = await db.execute(
                select(User).where(User.id == user_id)
            )
            user = result.scalar_one_or_none()
            
            if not user:
                raise UserNotFoundError("User not found")
            
            if user.is_ldap_user:
                raise AuthenticationError("Cannot reset password for LDAP users")
            
            # Set new password
            user.password_hash = self.jwt_service.hash_password(new_password)
            user.password_changed_at = datetime.now(timezone.utc)
            user.updated_at = datetime.now(timezone.utc)
            
            await db.commit()
            
            logger.info(f"Password reset for user: {user.username}")
            return True
            
        except (AuthenticationError, UserNotFoundError, InvalidTokenError):
            raise
        except Exception as e:
            await db.rollback()
            logger.error(f"Error resetting password: {e}")
            raise AuthenticationError(f"Error resetting password: {e}")


# Global auth service instance
auth_service = AuthService()