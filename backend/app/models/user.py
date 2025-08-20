from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, Enum as SQLEnum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from datetime import datetime
from enum import Enum
from typing import Optional

from .base import Base


class UserRole(str, Enum):
    """User roles enumeration"""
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


class User(Base):
    """User model"""
    __tablename__ = "users"
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Basic user information
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    
    # Password management is handled by LDAP - no local passwords
    
    # LDAP information
    ldap_dn = Column(String(500), unique=True, index=True, nullable=True)
    ldap_groups = Column(Text, nullable=True)  # JSON string of LDAP groups
    
    # User status and role
    role = Column(SQLEnum(UserRole), default=UserRole.USER, nullable=False)
    status = Column(SQLEnum(UserStatus), default=UserStatus.ACTIVE, nullable=False)
    
    # Additional information
    department = Column(String(100), nullable=True)
    position = Column(String(100), nullable=True)
    phone = Column(String(20), nullable=True)
    
    # Authentication and session management
    last_login = Column(DateTime(timezone=True), nullable=True)
    login_count = Column(Integer, default=0, nullable=False)
    failed_login_attempts = Column(Integer, default=0, nullable=False)
    last_failed_login = Column(DateTime(timezone=True), nullable=True)
    
    # Account management
    is_ldap_user = Column(Boolean, default=True, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<User(id={self.id}, username='{self.username}', email='{self.email}')>"
    
    def to_dict(self) -> dict:
        """Convert user to dictionary"""
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "full_name": self.full_name,
            "role": self.role.value if self.role else None,
            "status": self.status.value if self.status else None,
            "department": self.department,
            "position": self.position,
            "phone": self.phone,
            "is_active": self.is_active,
            "is_verified": self.is_verified,
            "is_ldap_user": self.is_ldap_user,
            "last_login": self.last_login.isoformat() if self.last_login else None,
            "login_count": self.login_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
    
    def is_admin(self) -> bool:
        """Check if user is admin"""
        return self.role == UserRole.ADMIN
    
    def is_manager(self) -> bool:
        """Check if user is manager or admin"""
        return self.role in [UserRole.ADMIN, UserRole.MANAGER]
    
    def can_manage_users(self) -> bool:
        """Check if user can manage other users"""
        return self.role in [UserRole.ADMIN, UserRole.MANAGER]
    
    def can_manage_servers(self) -> bool:
        """Check if user can manage servers"""
        return self.role in [UserRole.ADMIN, UserRole.MANAGER]
    
    def is_readonly(self) -> bool:
        """Check if user has readonly access"""
        return self.role == UserRole.READONLY
    
    def is_account_locked(self) -> bool:
        """Check if account is locked due to failed login attempts"""
        return self.failed_login_attempts >= 5
    
    def is_account_active(self) -> bool:
        """Check if account is active and not suspended"""
        return (
            self.is_active and 
            self.status == UserStatus.ACTIVE and 
            not self.is_account_locked() and
            self.deleted_at is None
        )
    
    def reset_failed_login_attempts(self) -> None:
        """Reset failed login attempts counter"""
        self.failed_login_attempts = 0
        self.last_failed_login = None
    
    def increment_failed_login_attempts(self) -> None:
        """Increment failed login attempts counter"""
        self.failed_login_attempts += 1
        self.last_failed_login = datetime.utcnow()
    
    def update_last_login(self) -> None:
        """Update last login timestamp and increment login count"""
        self.last_login = datetime.utcnow()
        self.login_count += 1
        self.reset_failed_login_attempts()
    
    def soft_delete(self) -> None:
        """Soft delete user by setting deleted_at timestamp"""
        self.deleted_at = datetime.utcnow()
        self.is_active = False
        self.status = UserStatus.INACTIVE
    
    def restore(self) -> None:
        """Restore soft deleted user"""
        self.deleted_at = None
        self.is_active = True
        self.status = UserStatus.ACTIVE
    
    @classmethod
    def create_from_ldap(cls, ldap_data: dict) -> "User":
        """Create user from LDAP data"""
        return cls(
            username=ldap_data.get("username"),
            email=ldap_data.get("email"),
            full_name=ldap_data.get("full_name", ""),
            ldap_dn=ldap_data.get("dn"),
            ldap_groups=ldap_data.get("groups"),
            department=ldap_data.get("department"),
            position=ldap_data.get("position"),
            phone=ldap_data.get("phone"),
            is_ldap_user=True,
            is_verified=True,
            role=UserRole.USER,
            status=UserStatus.ACTIVE
        )