from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, Float, ForeignKey, Enum as SQLEnum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any
import json

from .base import Base


class ServerStatus(str, Enum):
    """Server status enumeration"""
    ONLINE = "online"
    OFFLINE = "offline"
    MAINTENANCE = "maintenance"
    ERROR = "error"
    UNKNOWN = "unknown"


class ServerType(str, Enum):
    """Server type enumeration"""
    PHYSICAL = "physical"
    VIRTUAL = "virtual"
    CONTAINER = "container"
    CLOUD = "cloud"


class OperatingSystem(str, Enum):
    """Operating system enumeration"""
    LINUX = "linux"
    WINDOWS = "windows"
    UNIX = "unix"
    OTHER = "other"


class Server(Base):
    """Server model"""
    __tablename__ = "servers"
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Basic server information
    name = Column(String(100), unique=True, index=True, nullable=False)
    hostname = Column(String(255), unique=True, index=True, nullable=False)
    ip_address = Column(String(45), index=True, nullable=False)  # Supports IPv6
    
    # Server classification
    server_type = Column(SQLEnum(ServerType), default=ServerType.PHYSICAL, nullable=False)
    operating_system = Column(SQLEnum(OperatingSystem), default=OperatingSystem.LINUX, nullable=False)
    os_version = Column(String(100), nullable=True)
    
    # Status and monitoring
    status = Column(SQLEnum(ServerStatus), default=ServerStatus.UNKNOWN, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_monitored = Column(Boolean, default=True, nullable=False)
    
    # Hardware specifications
    cpu_cores = Column(Integer, nullable=True)
    cpu_model = Column(String(255), nullable=True)
    memory_gb = Column(Float, nullable=True)
    storage_gb = Column(Float, nullable=True)
    
    # Network information
    mac_address = Column(String(17), nullable=True)  # Format: XX:XX:XX:XX:XX:XX
    subnet = Column(String(18), nullable=True)  # Format: XXX.XXX.XXX.XXX/XX
    gateway = Column(String(45), nullable=True)
    dns_servers = Column(Text, nullable=True)  # JSON array of DNS servers
    
    # Location and environment
    datacenter = Column(String(100), nullable=True)
    rack = Column(String(50), nullable=True)
    rack_position = Column(String(10), nullable=True)
    environment = Column(String(50), default="production", nullable=False)  # production, staging, development, test
    
    # Service information
    services = Column(Text, nullable=True)  # JSON array of running services
    ports = Column(Text, nullable=True)  # JSON array of open ports
    applications = Column(Text, nullable=True)  # JSON array of installed applications
    
    # Monitoring and performance
    last_ping = Column(DateTime(timezone=True), nullable=True)
    last_update = Column(DateTime(timezone=True), nullable=True)
    uptime_seconds = Column(Integer, nullable=True)
    load_average = Column(Float, nullable=True)
    cpu_usage_percent = Column(Float, nullable=True)
    memory_usage_percent = Column(Float, nullable=True)
    disk_usage_percent = Column(Float, nullable=True)
    
    # Maintenance and support
    maintenance_window = Column(String(100), nullable=True)  # e.g., "Sunday 02:00-04:00"
    support_contact = Column(String(255), nullable=True)
    warranty_expiry = Column(DateTime(timezone=True), nullable=True)
    
    # Security
    ssh_port = Column(Integer, default=22, nullable=True)
    ssh_key_fingerprint = Column(String(255), nullable=True)
    security_patches_last_update = Column(DateTime(timezone=True), nullable=True)
    
    # Metadata
    tags = Column(Text, nullable=True)  # JSON array of tags
    notes = Column(Text, nullable=True)
    
    # Foreign keys
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    updated_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    creator = relationship("User", foreign_keys=[created_by], backref="created_servers")
    updater = relationship("User", foreign_keys=[updated_by], backref="updated_servers")
    resources = relationship("Resource", back_populates="server", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<Server(id={self.id}, name='{self.name}', hostname='{self.hostname}', status='{self.status}')>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert server to dictionary"""
        return {
            "id": self.id,
            "name": self.name,
            "hostname": self.hostname,
            "ip_address": self.ip_address,
            "server_type": self.server_type.value if self.server_type else None,
            "operating_system": self.operating_system.value if self.operating_system else None,
            "os_version": self.os_version,
            "status": self.status.value if self.status else None,
            "is_active": self.is_active,
            "is_monitored": self.is_monitored,
            "cpu_cores": self.cpu_cores,
            "cpu_model": self.cpu_model,
            "memory_gb": self.memory_gb,
            "storage_gb": self.storage_gb,
            "mac_address": self.mac_address,
            "subnet": self.subnet,
            "gateway": self.gateway,
            "dns_servers": self.get_dns_servers(),
            "datacenter": self.datacenter,
            "rack": self.rack,
            "rack_position": self.rack_position,
            "environment": self.environment,
            "services": self.get_services(),
            "ports": self.get_ports(),
            "applications": self.get_applications(),
            "last_ping": self.last_ping.isoformat() if self.last_ping else None,
            "last_update": self.last_update.isoformat() if self.last_update else None,
            "uptime_seconds": self.uptime_seconds,
            "load_average": self.load_average,
            "cpu_usage_percent": self.cpu_usage_percent,
            "memory_usage_percent": self.memory_usage_percent,
            "disk_usage_percent": self.disk_usage_percent,
            "maintenance_window": self.maintenance_window,
            "support_contact": self.support_contact,
            "warranty_expiry": self.warranty_expiry.isoformat() if self.warranty_expiry else None,
            "ssh_port": self.ssh_port,
            "ssh_key_fingerprint": self.ssh_key_fingerprint,
            "security_patches_last_update": self.security_patches_last_update.isoformat() if self.security_patches_last_update else None,
            "tags": self.get_tags(),
            "notes": self.notes,
            "created_by": self.created_by,
            "updated_by": self.updated_by,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
    
    def get_dns_servers(self) -> list:
        """Get DNS servers as list"""
        if not self.dns_servers:
            return []
        try:
            return json.loads(self.dns_servers)
        except (json.JSONDecodeError, TypeError):
            return []
    
    def set_dns_servers(self, dns_servers: list) -> None:
        """Set DNS servers from list"""
        self.dns_servers = json.dumps(dns_servers) if dns_servers else None
    
    def get_services(self) -> list:
        """Get services as list"""
        if not self.services:
            return []
        try:
            return json.loads(self.services)
        except (json.JSONDecodeError, TypeError):
            return []
    
    def set_services(self, services: list) -> None:
        """Set services from list"""
        self.services = json.dumps(services) if services else None
    
    def get_ports(self) -> list:
        """Get ports as list"""
        if not self.ports:
            return []
        try:
            return json.loads(self.ports)
        except (json.JSONDecodeError, TypeError):
            return []
    
    def set_ports(self, ports: list) -> None:
        """Set ports from list"""
        self.ports = json.dumps(ports) if ports else None
    
    def get_applications(self) -> list:
        """Get applications as list"""
        if not self.applications:
            return []
        try:
            return json.loads(self.applications)
        except (json.JSONDecodeError, TypeError):
            return []
    
    def set_applications(self, applications: list) -> None:
        """Set applications from list"""
        self.applications = json.dumps(applications) if applications else None
    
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
    
    def is_online(self) -> bool:
        """Check if server is online"""
        return self.status == ServerStatus.ONLINE
    
    def is_in_maintenance(self) -> bool:
        """Check if server is in maintenance"""
        return self.status == ServerStatus.MAINTENANCE
    
    def has_high_cpu_usage(self, threshold: float = 80.0) -> bool:
        """Check if server has high CPU usage"""
        return self.cpu_usage_percent is not None and self.cpu_usage_percent > threshold
    
    def has_high_memory_usage(self, threshold: float = 80.0) -> bool:
        """Check if server has high memory usage"""
        return self.memory_usage_percent is not None and self.memory_usage_percent > threshold
    
    def has_high_disk_usage(self, threshold: float = 80.0) -> bool:
        """Check if server has high disk usage"""
        return self.disk_usage_percent is not None and self.disk_usage_percent > threshold
    
    def needs_attention(self) -> bool:
        """Check if server needs attention"""
        return (
            not self.is_online() or
            self.has_high_cpu_usage() or
            self.has_high_memory_usage() or
            self.has_high_disk_usage()
        )
    
    def update_ping(self) -> None:
        """Update last ping timestamp"""
        self.last_ping = datetime.utcnow()
    
    def update_metrics(self, metrics: Dict[str, Any]) -> None:
        """Update server metrics"""
        self.last_update = datetime.utcnow()
        
        if "uptime" in metrics:
            self.uptime_seconds = metrics["uptime"]
        if "load_average" in metrics:
            self.load_average = metrics["load_average"]
        if "cpu_usage" in metrics:
            self.cpu_usage_percent = metrics["cpu_usage"]
        if "memory_usage" in metrics:
            self.memory_usage_percent = metrics["memory_usage"]
        if "disk_usage" in metrics:
            self.disk_usage_percent = metrics["disk_usage"]
    
    def soft_delete(self) -> None:
        """Soft delete server"""
        self.deleted_at = datetime.utcnow()
        self.is_active = False
        self.status = ServerStatus.OFFLINE
    
    def restore(self) -> None:
        """Restore soft deleted server"""
        self.deleted_at = None
        self.is_active = True
        self.status = ServerStatus.UNKNOWN