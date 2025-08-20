from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Enum as SQLEnum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any
import json

from .base import Base


class ActionType(str, Enum):
    """Action type enumeration"""
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    LOGIN_FAILED = "login_failed"
    PASSWORD_CHANGE = "password_change"
    PERMISSION_CHANGE = "permission_change"
    EXPORT = "export"
    IMPORT = "import"
    BACKUP = "backup"
    RESTORE = "restore"
    MAINTENANCE = "maintenance"
    CONFIGURATION_CHANGE = "configuration_change"
    SYSTEM_START = "system_start"
    SYSTEM_STOP = "system_stop"
    ERROR = "error"
    WARNING = "warning"
    OTHER = "other"


class ResourceType(str, Enum):
    """Resource type enumeration for audit logs"""
    USER = "user"
    SERVER = "server"
    RESOURCE = "resource"
    SYSTEM = "system"
    AUTHENTICATION = "authentication"
    CONFIGURATION = "configuration"
    DATABASE = "database"
    FILE = "file"
    API = "api"
    OTHER = "other"


class Severity(str, Enum):
    """Severity level enumeration"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class AuditLog(Base):
    """Audit log model for tracking all system activities"""
    __tablename__ = "audit_logs"
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Action information
    action_type = Column(SQLEnum(ActionType), nullable=False, index=True)
    resource_type = Column(SQLEnum(ResourceType), nullable=False, index=True)
    resource_id = Column(String(100), nullable=True, index=True)  # ID of the affected resource
    resource_name = Column(String(255), nullable=True)  # Name of the affected resource
    
    # User information
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    username = Column(String(50), nullable=True, index=True)  # Denormalized for performance
    user_ip = Column(String(45), nullable=True)  # IPv4/IPv6 address
    user_agent = Column(String(500), nullable=True)  # Browser/client information
    
    # Request information
    request_id = Column(String(36), nullable=True, index=True)  # UUID for request tracking
    session_id = Column(String(100), nullable=True, index=True)
    method = Column(String(10), nullable=True)  # HTTP method
    endpoint = Column(String(255), nullable=True)  # API endpoint
    
    # Action details
    description = Column(Text, nullable=False)  # Human-readable description
    details = Column(Text, nullable=True)  # JSON details of the action
    old_values = Column(Text, nullable=True)  # JSON of old values (for updates)
    new_values = Column(Text, nullable=True)  # JSON of new values (for updates)
    
    # Status and result
    success = Column(String(10), default="success", nullable=False)  # success, failure, partial
    status_code = Column(Integer, nullable=True)  # HTTP status code
    error_message = Column(Text, nullable=True)  # Error message if failed
    
    # Severity and classification
    severity = Column(SQLEnum(Severity), default=Severity.INFO, nullable=False)
    tags = Column(Text, nullable=True)  # JSON array of tags for categorization
    
    # Performance metrics
    duration_ms = Column(Integer, nullable=True)  # Action duration in milliseconds
    
    # Compliance and security
    compliance_flags = Column(Text, nullable=True)  # JSON array of compliance flags
    security_level = Column(String(20), nullable=True)  # public, internal, confidential, restricted
    
    # Additional metadata
    extra_metadata = Column(Text, nullable=True)  # JSON additional metadata
    
    # Timestamp
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    
    # Relationships
    user = relationship("User", back_populates="audit_logs")
    
    def __repr__(self) -> str:
        return f"<AuditLog(id={self.id}, action='{self.action_type}', resource='{self.resource_type}', user='{self.username}')>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert audit log to dictionary"""
        return {
            "id": self.id,
            "action_type": self.action_type.value if self.action_type else None,
            "resource_type": self.resource_type.value if self.resource_type else None,
            "resource_id": self.resource_id,
            "resource_name": self.resource_name,
            "user_id": self.user_id,
            "username": self.username,
            "user_ip": self.user_ip,
            "user_agent": self.user_agent,
            "request_id": self.request_id,
            "session_id": self.session_id,
            "method": self.method,
            "endpoint": self.endpoint,
            "description": self.description,
            "details": self.get_details(),
            "old_values": self.get_old_values(),
            "new_values": self.get_new_values(),
            "success": self.success,
            "status_code": self.status_code,
            "error_message": self.error_message,
            "severity": self.severity.value if self.severity else None,
            "tags": self.get_tags(),
            "duration_ms": self.duration_ms,
            "compliance_flags": self.get_compliance_flags(),
            "security_level": self.security_level,
            "extra_metadata": self.get_metadata(),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
    
    def get_details(self) -> dict:
        """Get details as dictionary"""
        if not self.details:
            return {}
        try:
            return json.loads(self.details)
        except (json.JSONDecodeError, TypeError):
            return {}
    
    def set_details(self, details: dict) -> None:
        """Set details from dictionary"""
        self.details = json.dumps(details, ensure_ascii=False) if details else None
    
    def get_old_values(self) -> dict:
        """Get old values as dictionary"""
        if not self.old_values:
            return {}
        try:
            return json.loads(self.old_values)
        except (json.JSONDecodeError, TypeError):
            return {}
    
    def set_old_values(self, values: dict) -> None:
        """Set old values from dictionary"""
        self.old_values = json.dumps(values, ensure_ascii=False) if values else None
    
    def get_new_values(self) -> dict:
        """Get new values as dictionary"""
        if not self.new_values:
            return {}
        try:
            return json.loads(self.new_values)
        except (json.JSONDecodeError, TypeError):
            return {}
    
    def set_new_values(self, values: dict) -> None:
        """Set new values from dictionary"""
        self.new_values = json.dumps(values, ensure_ascii=False) if values else None
    
    def get_tags(self) -> list:
        """Get tags as list"""
        if not self.tags:
            return []
        try:
            return json.loads(self.tags)
        except (json.JSONDecodeError, TypeError):
            return []
    
    def set_tags(self, tags: list) -> None:
        """Set tags from list"""
        self.tags = json.dumps(tags) if tags else None
    
    def get_compliance_flags(self) -> list:
        """Get compliance flags as list"""
        if not self.compliance_flags:
            return []
        try:
            return json.loads(self.compliance_flags)
        except (json.JSONDecodeError, TypeError):
            return []
    
    def set_compliance_flags(self, flags: list) -> None:
        """Set compliance flags from list"""
        self.compliance_flags = json.dumps(flags) if flags else None
    
    def get_metadata(self) -> dict:
        """Get metadata as dictionary"""
        if not self.extra_metadata:
            return {}
        try:
            return json.loads(self.extra_metadata)
        except (json.JSONDecodeError, TypeError):
            return {}
    
    def set_metadata(self, metadata: dict) -> None:
        """Set metadata from dictionary"""
        self.extra_metadata = json.dumps(metadata, ensure_ascii=False) if metadata else None
    
    def is_security_event(self) -> bool:
        """Check if this is a security-related event"""
        security_actions = {
            ActionType.LOGIN_FAILED,
            ActionType.PERMISSION_CHANGE,
            ActionType.PASSWORD_CHANGE,
            ActionType.LOGIN,
            ActionType.LOGOUT
        }
        return self.action_type in security_actions or self.severity in [Severity.CRITICAL, Severity.HIGH]
    
    def is_compliance_event(self) -> bool:
        """Check if this is a compliance-related event"""
        return bool(self.get_compliance_flags())
    
    def is_error(self) -> bool:
        """Check if this represents an error"""
        return self.success == "failure" or self.action_type == ActionType.ERROR
    
    def is_critical(self) -> bool:
        """Check if this is a critical event"""
        return self.severity == Severity.CRITICAL
    
    @classmethod
    def create_log(
        cls,
        action_type: ActionType,
        resource_type: ResourceType,
        description: str,
        user_id: Optional[int] = None,
        username: Optional[str] = None,
        resource_id: Optional[str] = None,
        resource_name: Optional[str] = None,
        details: Optional[dict] = None,
        old_values: Optional[dict] = None,
        new_values: Optional[dict] = None,
        success: str = "success",
        severity: Severity = Severity.INFO,
        user_ip: Optional[str] = None,
        user_agent: Optional[str] = None,
        request_id: Optional[str] = None,
        session_id: Optional[str] = None,
        method: Optional[str] = None,
        endpoint: Optional[str] = None,
        status_code: Optional[int] = None,
        error_message: Optional[str] = None,
        duration_ms: Optional[int] = None,
        tags: Optional[list] = None,
        compliance_flags: Optional[list] = None,
        security_level: Optional[str] = None,
        metadata: Optional[dict] = None
    ) -> "AuditLog":
        """Create a new audit log entry"""
        log = cls(
            action_type=action_type,
            resource_type=resource_type,
            description=description,
            user_id=user_id,
            username=username,
            resource_id=resource_id,
            resource_name=resource_name,
            success=success,
            severity=severity,
            user_ip=user_ip,
            user_agent=user_agent,
            request_id=request_id,
            session_id=session_id,
            method=method,
            endpoint=endpoint,
            status_code=status_code,
            error_message=error_message,
            duration_ms=duration_ms,
            security_level=security_level
        )
        
        if details:
            log.set_details(details)
        if old_values:
            log.set_old_values(old_values)
        if new_values:
            log.set_new_values(new_values)
        if tags:
            log.set_tags(tags)
        if compliance_flags:
            log.set_compliance_flags(compliance_flags)
        if metadata:
            log.set_metadata(metadata)
        
        return log