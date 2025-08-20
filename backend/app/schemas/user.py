from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, validator
from enum import Enum


class UserRole(str, Enum):
    """User role enumeration"""
    ADMIN = "admin"
    MANAGER = "manager"
    USER = "user"
    READONLY = "readonly"


class UserStatus(str, Enum):
    """User status enumeration"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    PENDING = "pending"


# Request schemas
class UserCreate(BaseModel):
    """User creation schema"""
    username: str = Field(..., min_length=3, max_length=50, description="Username")
    email: EmailStr = Field(..., description="Email address")
    full_name: str = Field(..., min_length=1, max_length=255, description="Full name")
    role: UserRole = Field(default=UserRole.USER, description="User role")
    department: Optional[str] = Field(None, max_length=100, description="Department")
    position: Optional[str] = Field(None, max_length=100, description="Position")
    phone: Optional[str] = Field(None, max_length=20, description="Phone number")
    is_ldap_user: bool = Field(default=True, description="Whether user is from LDAP")
    ldap_dn: Optional[str] = Field(None, max_length=500, description="LDAP DN")
    ldap_groups: Optional[str] = Field(None, description="LDAP groups (JSON string)")
    password: Optional[str] = Field(None, min_length=8, description="Password for local users")
    is_active: bool = Field(default=True, description="Whether user is active")
    
    @validator('username')
    def validate_username(cls, v):
        if not v.replace('_', '').replace('.', '').replace('-', '').isalnum():
            raise ValueError('Username can only contain letters, numbers, dots, hyphens, and underscores')
        return v.lower()
    
    class Config:
        schema_extra = {
            "example": {
                "username": "john.doe",
                "email": "john.doe@example.com",
                "full_name": "John Doe",
                "role": "user",
                "department": "IT",
                "position": "Software Engineer",
                "phone": "+1-555-0123",
                "is_ldap_user": True,
                "ldap_dn": "cn=john.doe,ou=users,dc=example,dc=com"
            }
        }


class UserUpdate(BaseModel):
    """User update schema"""
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, min_length=1, max_length=255)
    role: Optional[UserRole] = None
    status: Optional[UserStatus] = None
    department: Optional[str] = Field(None, max_length=100)
    position: Optional[str] = Field(None, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    is_active: Optional[bool] = None
    is_verified: Optional[bool] = None
    ldap_dn: Optional[str] = Field(None, max_length=500)
    ldap_groups: Optional[str] = None
    
    @validator('username')
    def validate_username(cls, v):
        if v is not None:
            if not v.replace('_', '').replace('.', '').replace('-', '').isalnum():
                raise ValueError('Username can only contain letters, numbers, dots, hyphens, and underscores')
            return v.lower()
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "full_name": "John Doe Updated",
                "department": "Engineering",
                "position": "Senior Software Engineer",
                "phone": "+1-555-0124"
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
    department: Optional[str] = Field(None, description="Department")
    position: Optional[str] = Field(None, description="Position")
    phone: Optional[str] = Field(None, description="Phone number")
    is_ldap_user: bool = Field(..., description="Whether user is from LDAP")
    is_active: bool = Field(..., description="Whether user is active")
    is_verified: bool = Field(..., description="Whether user is verified")
    last_login: Optional[datetime] = Field(None, description="Last login timestamp")
    login_count: int = Field(..., description="Login count")
    created_at: datetime = Field(..., description="Account creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
    
    class Config:
        from_attributes = True
        schema_extra = {
            "example": {
                "id": 1,
                "username": "john.doe",
                "email": "john.doe@example.com",
                "full_name": "John Doe",
                "role": "user",
                "status": "active",
                "department": "IT",
                "position": "Software Engineer",
                "phone": "+1-555-0123",
                "is_ldap_user": True,
                "is_active": True,
                "is_verified": True,
                "last_login": "2024-01-15T10:30:00Z",
                "login_count": 42,
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-15T10:30:00Z"
            }
        }


class UserSummary(BaseModel):
    """User summary schema"""
    id: int = Field(..., description="User ID")
    username: str = Field(..., description="Username")
    full_name: str = Field(..., description="Full name")
    email: str = Field(..., description="Email address")
    role: UserRole = Field(..., description="User role")
    status: UserStatus = Field(..., description="User status")
    department: Optional[str] = Field(None, description="Department")
    is_active: bool = Field(..., description="Whether user is active")
    last_login: Optional[datetime] = Field(None, description="Last login timestamp")
    
    class Config:
        from_attributes = True


class UserListResponse(BaseModel):
    """User list response schema"""
    users: List[UserSummary] = Field(..., description="List of users")
    total: int = Field(..., description="Total number of users")
    page: int = Field(..., description="Current page number")
    per_page: int = Field(..., description="Items per page")
    pages: int = Field(..., description="Total number of pages")


class UserStatsResponse(BaseModel):
    """User statistics response schema"""
    total_users: int = Field(..., description="Total number of users")
    active_users: int = Field(..., description="Number of active users")
    inactive_users: int = Field(..., description="Number of inactive users")
    ldap_users: int = Field(..., description="Number of LDAP users")
    local_users: int = Field(..., description="Number of local users")
    by_role: dict = Field(..., description="Count by role")
    by_department: dict = Field(..., description="Count by department")
    recent_logins: int = Field(..., description="Users with recent logins (last 30 days)")


# Aliases for backward compatibility
UserResponse = UserInfo
UserList = UserListResponse