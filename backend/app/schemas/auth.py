from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, validator
from enum import Enum


class UserRole(str, Enum):
    """User role enumeration"""
    ADMIN = "admin"
    MANAGER = "manager"
    USER = "user"


class UserStatus(str, Enum):
    """User status enumeration"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    PENDING = "pending"


# Request schemas
class LoginRequest(BaseModel):
    """Login request schema"""
    username: str = Field(..., min_length=3, max_length=50, description="Username")
    password: str = Field(..., min_length=1, description="Password")
    remember_me: bool = Field(default=False, description="Remember login")
    
    class Config:
        schema_extra = {
            "example": {
                "username": "john.doe",
                "password": "password123",
                "remember_me": False
            }
        }


class RefreshTokenRequest(BaseModel):
    """Refresh token request schema"""
    refresh_token: str = Field(..., description="Refresh token")
    
    class Config:
        schema_extra = {
            "example": {
                "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
            }
        }


# Password change functionality removed - handled by LDAP


# Password reset functionality removed - handled by LDAP


# Password reset functionality removed - handled by LDAP


# User registration removed - users are managed through LDAP


class VerifyEmailRequest(BaseModel):
    """Email verification request schema"""
    token: str = Field(..., description="Email verification token")
    
    class Config:
        schema_extra = {
            "example": {
                "token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
            }
        }


# Response schemas
class Token(BaseModel):
    """Token schema"""
    access_token: str = Field(..., description="Access token")
    token_type: str = Field(default="bearer", description="Token type")
    
    class Config:
        schema_extra = {
            "example": {
                "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
                "token_type": "bearer"
            }
        }


class UserResponse(BaseModel):
    """User response schema"""
    id: int = Field(..., description="User ID")
    username: str = Field(..., description="Username")
    email: str = Field(..., description="Email address")
    full_name: str = Field(..., description="Full name")
    role: UserRole = Field(..., description="User role")
    status: UserStatus = Field(..., description="User status")
    is_ldap_user: bool = Field(..., description="Whether user is from LDAP")
    department: Optional[str] = Field(None, description="Department")
    title: Optional[str] = Field(None, description="Job title")
    phone: Optional[str] = Field(None, description="Phone number")
    last_login_at: Optional[datetime] = Field(None, description="Last login timestamp")
    created_at: datetime = Field(..., description="Account creation timestamp")
    
    class Config:
        from_attributes = True


# Password change schema removed - handled by LDAP


class TokenResponse(BaseModel):
    """Token response schema"""
    access_token: str = Field(..., description="Access token")
    refresh_token: str = Field(..., description="Refresh token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: Optional[int] = Field(None, description="Token expiration time in seconds")
    
    class Config:
        schema_extra = {
            "example": {
                "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
                "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
                "token_type": "bearer",
                "expires_in": 3600
            }
        }


class AccessTokenResponse(BaseModel):
    """Access token response schema"""
    access_token: str = Field(..., description="Access token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: Optional[int] = Field(None, description="Token expiration time in seconds")
    
    class Config:
        schema_extra = {
            "example": {
                "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
                "token_type": "bearer",
                "expires_in": 3600
            }
        }


class UserInfo(BaseModel):
    """User information schema"""
    id: int = Field(..., description="User ID")
    username: str = Field(..., description="Username")
    email: str = Field(..., description="Email address")
    full_name: str = Field(..., description="Full name")
    role: UserRole = Field(..., description="User role")
    status: UserStatus = Field(..., description="User status")
    is_ldap_user: bool = Field(..., description="Whether user is from LDAP")
    department: Optional[str] = Field(None, description="Department")
    title: Optional[str] = Field(None, description="Job title")
    phone: Optional[str] = Field(None, description="Phone number")
    manager: Optional[str] = Field(None, description="Manager")
    employee_id: Optional[str] = Field(None, description="Employee ID")
    last_login_at: Optional[datetime] = Field(None, description="Last login timestamp")
    created_at: datetime = Field(..., description="Account creation timestamp")
    permissions: List[str] = Field(default_factory=list, description="User permissions")
    
    class Config:
        orm_mode = True
        schema_extra = {
            "example": {
                "id": 1,
                "username": "john.doe",
                "email": "john.doe@example.com",
                "full_name": "John Doe",
                "role": "user",
                "status": "active",
                "is_ldap_user": True,
                "department": "IT",
                "title": "Software Engineer",
                "phone": "+1-555-0123",
                "manager": "Jane Smith",
                "employee_id": "EMP001",
                "last_login_at": "2024-01-15T10:30:00Z",
                "created_at": "2024-01-01T00:00:00Z",
                "permissions": ["servers:read", "resources:read"]
            }
        }


class LoginResponse(BaseModel):
    """Login response schema"""
    user: UserInfo = Field(..., description="User information")
    access_token: str = Field(..., description="Access token")
    refresh_token: str = Field(..., description="Refresh token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: Optional[int] = Field(None, description="Token expiration time in seconds")
    
    class Config:
        schema_extra = {
            "example": {
                "user": {
                    "id": 1,
                    "username": "john.doe",
                    "email": "john.doe@example.com",
                    "full_name": "John Doe",
                    "role": "user",
                    "status": "active",
                    "is_ldap_user": True,
                    "department": "IT",
                    "title": "Software Engineer",
                    "phone": "+1-555-0123",
                    "manager": "Jane Smith",
                    "employee_id": "EMP001",
                    "last_login_at": "2024-01-15T10:30:00Z",
                    "created_at": "2024-01-01T00:00:00Z",
                    "permissions": ["servers:read", "resources:read"]
                },
                "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
                "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
                "token_type": "bearer",
                "expires_in": 3600
            }
        }


class MessageResponse(BaseModel):
    """Generic message response schema"""
    message: str = Field(..., description="Response message")
    success: bool = Field(default=True, description="Operation success status")
    
    class Config:
        schema_extra = {
            "example": {
                "message": "Operation completed successfully",
                "success": True
            }
        }


class ErrorResponse(BaseModel):
    """Error response schema"""
    detail: str = Field(..., description="Error detail")
    error_code: Optional[str] = Field(None, description="Error code")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Error timestamp")
    
    class Config:
        schema_extra = {
            "example": {
                "detail": "Invalid credentials",
                "error_code": "AUTH_001",
                "timestamp": "2024-01-15T10:30:00Z"
            }
        }


class ValidationErrorResponse(BaseModel):
    """Validation error response schema"""
    detail: List[dict] = Field(..., description="Validation error details")
    
    class Config:
        schema_extra = {
            "example": {
                "detail": [
                    {
                        "loc": ["body", "password"],
                        "msg": "Password must be at least 8 characters long",
                        "type": "value_error"
                    }
                ]
            }
        }