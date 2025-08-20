import jwt
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any, Union
# Password context removed - handled by LDAP
import secrets
import logging

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger("app.auth.jwt")

# Password hashing context removed - handled by LDAP


class JWTError(Exception):
    """JWT related errors"""
    pass


class TokenExpiredError(JWTError):
    """Token expired error"""
    pass


class InvalidTokenError(JWTError):
    """Invalid token error"""
    pass


class JWTService:
    """JWT token management service"""
    
    def __init__(self):
        self.secret_key = settings.JWT_SECRET_KEY
        self.algorithm = settings.JWT_ALGORITHM
        self.access_token_expire_minutes = settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
        self.refresh_token_expire_days = settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS
        
        logger.info("JWT service initialized")
    
    def create_access_token(
        self,
        subject: Union[str, int],
        user_data: Optional[Dict[str, Any]] = None,
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """Create access token"""
        try:
            if expires_delta:
                expire = datetime.now(timezone.utc) + expires_delta
            else:
                expire = datetime.now(timezone.utc) + timedelta(minutes=self.access_token_expire_minutes)
            
            # Base payload
            payload = {
                "sub": str(subject),
                "exp": expire,
                "iat": datetime.now(timezone.utc),
                "type": "access",
                "jti": secrets.token_urlsafe(32)  # JWT ID for token revocation
            }
            
            # Add user data if provided
            if user_data:
                payload.update({
                    "user_id": user_data.get("id"),
                    "username": user_data.get("username"),
                    "email": user_data.get("email"),
                    "role": user_data.get("role"),
                    "is_active": user_data.get("is_active", True),
                    "permissions": user_data.get("permissions", [])
                })
            
            token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
            
            logger.debug(f"Access token created for subject: {subject}")
            return token
            
        except Exception as e:
            logger.error(f"Error creating access token: {e}")
            raise JWTError(f"Error creating access token: {e}")
    
    def create_refresh_token(
        self,
        subject: Union[str, int],
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """Create refresh token"""
        try:
            if expires_delta:
                expire = datetime.now(timezone.utc) + expires_delta
            else:
                expire = datetime.now(timezone.utc) + timedelta(days=self.refresh_token_expire_days)
            
            payload = {
                "sub": str(subject),
                "exp": expire,
                "iat": datetime.now(timezone.utc),
                "type": "refresh",
                "jti": secrets.token_urlsafe(32)
            }
            
            token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
            
            logger.debug(f"Refresh token created for subject: {subject}")
            return token
            
        except Exception as e:
            logger.error(f"Error creating refresh token: {e}")
            raise JWTError(f"Error creating refresh token: {e}")
    
    def verify_token(self, token: str, token_type: str = "access") -> Dict[str, Any]:
        """Verify and decode token"""
        try:
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm],
                options={"verify_exp": True}
            )
            
            # Check token type
            if payload.get("type") != token_type:
                raise InvalidTokenError(f"Invalid token type. Expected: {token_type}")
            
            # Check if token is expired
            exp = payload.get("exp")
            if exp and datetime.fromtimestamp(exp, tz=timezone.utc) < datetime.now(timezone.utc):
                raise TokenExpiredError("Token has expired")
            
            logger.debug(f"Token verified successfully for subject: {payload.get('sub')}")
            return payload
            
        except jwt.ExpiredSignatureError:
            logger.warning("Token has expired")
            raise TokenExpiredError("Token has expired")
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid token: {e}")
            raise InvalidTokenError(f"Invalid token: {e}")
        except Exception as e:
            logger.error(f"Error verifying token: {e}")
            raise JWTError(f"Error verifying token: {e}")
    
    def decode_token_without_verification(self, token: str) -> Dict[str, Any]:
        """Decode token without verification (for debugging)"""
        try:
            payload = jwt.decode(
                token,
                options={"verify_signature": False, "verify_exp": False}
            )
            return payload
        except Exception as e:
            logger.error(f"Error decoding token: {e}")
            raise JWTError(f"Error decoding token: {e}")
    
    def get_token_expiry(self, token: str) -> Optional[datetime]:
        """Get token expiry datetime"""
        try:
            payload = self.decode_token_without_verification(token)
            exp = payload.get("exp")
            if exp:
                return datetime.fromtimestamp(exp, tz=timezone.utc)
            return None
        except Exception:
            return None
    
    def is_token_expired(self, token: str) -> bool:
        """Check if token is expired"""
        try:
            expiry = self.get_token_expiry(token)
            if expiry:
                return datetime.now(timezone.utc) > expiry
            return True
        except Exception:
            return True
    
    def get_token_subject(self, token: str) -> Optional[str]:
        """Get token subject without full verification"""
        try:
            payload = self.decode_token_without_verification(token)
            return payload.get("sub")
        except Exception:
            return None
    
    def get_token_jti(self, token: str) -> Optional[str]:
        """Get token JTI (JWT ID)"""
        try:
            payload = self.decode_token_without_verification(token)
            return payload.get("jti")
        except Exception:
            return None
    
    def create_token_pair(
        self,
        subject: Union[str, int],
        user_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, str]:
        """Create both access and refresh tokens"""
        access_token = self.create_access_token(subject, user_data)
        refresh_token = self.create_refresh_token(subject)
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer"
        }
    
    def refresh_access_token(self, refresh_token: str, user_data: Optional[Dict[str, Any]] = None) -> str:
        """Create new access token from refresh token"""
        try:
            # Verify refresh token
            payload = self.verify_token(refresh_token, "refresh")
            subject = payload.get("sub")
            
            if not subject:
                raise InvalidTokenError("Invalid refresh token: missing subject")
            
            # Create new access token
            new_access_token = self.create_access_token(subject, user_data)
            
            logger.info(f"Access token refreshed for subject: {subject}")
            return new_access_token
            
        except (TokenExpiredError, InvalidTokenError):
            raise
        except Exception as e:
            logger.error(f"Error refreshing access token: {e}")
            raise JWTError(f"Error refreshing access token: {e}")
    
    # Password-related methods removed - handled by LDAP
            
        except (TokenExpiredError, InvalidTokenError, ValueError):
            return None
    
    def generate_email_verification_token(self, user_id: int, email: str) -> str:
        """Generate email verification token"""
        try:
            expire = datetime.now(timezone.utc) + timedelta(days=1)  # 24 hours expiry
            
            payload = {
                "sub": str(user_id),
                "email": email,
                "exp": expire,
                "iat": datetime.now(timezone.utc),
                "type": "email_verification",
                "jti": secrets.token_urlsafe(32)
            }
            
            token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
            
            logger.info(f"Email verification token generated for user: {user_id}")
            return token
            
        except Exception as e:
            logger.error(f"Error generating email verification token: {e}")
            raise JWTError(f"Error generating email verification token: {e}")
    
    def verify_email_verification_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Verify email verification token"""
        try:
            payload = self.verify_token(token, "email_verification")
            
            return {
                "user_id": int(payload.get("sub")),
                "email": payload.get("email")
            }
            
        except (TokenExpiredError, InvalidTokenError, ValueError):
            return None


# Global JWT service instance
jwt_service = JWTService()