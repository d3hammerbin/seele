from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey, Enum as SQLEnum, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any
import json

from .base import Base


class ResourceType(str, Enum):
    """Resource type enumeration"""
    CPU = "cpu"
    MEMORY = "memory"
    DISK = "disk"
    NETWORK = "network"
    PROCESS = "process"
    SERVICE = "service"
    CUSTOM = "custom"


class Resource(Base):
    """Resource model"""
    __tablename__ = "resources"
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Basic resource information
    name = Column(String(100), index=True, nullable=False)
    resource_type = Column(SQLEnum(ResourceType), nullable=False)
    description = Column(Text, nullable=True)
    
    # Resource configuration
    path = Column(String(500), nullable=True)
    command = Column(Text, nullable=True)
    config = Column(JSON, nullable=True)
    thresholds = Column(JSON, nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    is_public = Column(Boolean, default=False, nullable=False)
    
    # Foreign keys
    server_id = Column(Integer, ForeignKey("servers.id", ondelete="CASCADE"), nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    server = relationship("Server", back_populates="resources")
    creator = relationship("User", foreign_keys=[created_by], backref="created_resources")
    
    def __repr__(self) -> str:
        return f"<Resource(id={self.id}, name='{self.name}', type='{self.resource_type}')>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert resource to dictionary"""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "resource_type": self.resource_type.value if self.resource_type else None,
            "path": self.path,
            "command": self.command,
            "config": self.config,
            "thresholds": self.thresholds,
            "is_active": self.is_active,
            "is_public": self.is_public,
            "server_id": self.server_id,
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }