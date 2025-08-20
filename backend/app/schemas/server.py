from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, validator
from enum import Enum

from app.models.server import ServerStatus, ServerType, OperatingSystem


# Enums for API responses
class ServerStatusEnum(str, Enum):
    """Server status enum for API"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    MAINTENANCE = "maintenance"
    DECOMMISSIONED = "decommissioned"
    PROVISIONING = "provisioning"
    ERROR = "error"


class ServerTypeEnum(str, Enum):
    """Server type enum for API"""
    PHYSICAL = "physical"
    VIRTUAL = "virtual"
    CONTAINER = "container"
    CLOUD = "cloud"


class OperatingSystemEnum(str, Enum):
    """Operating system enum for API"""
    WINDOWS = "windows"
    LINUX = "linux"
    UNIX = "unix"
    MACOS = "macos"
    OTHER = "other"


# Base schemas
class ServerBase(BaseModel):
    """Base server schema"""
    name: str = Field(..., min_length=1, max_length=255, description="Server name")
    hostname: Optional[str] = Field(None, max_length=255, description="Server hostname")
    description: Optional[str] = Field(None, max_length=1000, description="Server description")
    server_type: ServerTypeEnum = Field(..., description="Server type")
    operating_system: OperatingSystemEnum = Field(..., description="Operating system")
    os_version: Optional[str] = Field(None, max_length=100, description="OS version")
    
    # Hardware specifications
    cpu_cores: Optional[int] = Field(None, ge=1, description="Number of CPU cores")
    cpu_model: Optional[str] = Field(None, max_length=255, description="CPU model")
    memory_gb: Optional[float] = Field(None, ge=0, description="Memory in GB")
    storage_gb: Optional[float] = Field(None, ge=0, description="Storage in GB")
    
    # Network information
    ip_address: Optional[str] = Field(None, max_length=45, description="Primary IP address")
    mac_address: Optional[str] = Field(None, max_length=17, description="MAC address")
    network_interfaces: Optional[Dict[str, Any]] = Field(None, description="Network interfaces")
    
    # Location and environment
    datacenter: Optional[str] = Field(None, max_length=255, description="Datacenter location")
    rack: Optional[str] = Field(None, max_length=100, description="Rack location")
    rack_position: Optional[str] = Field(None, max_length=50, description="Position in rack")
    environment: Optional[str] = Field(None, max_length=50, description="Environment (prod, dev, test)")
    
    # Services and applications
    services: Optional[List[str]] = Field(None, description="Running services")
    applications: Optional[List[str]] = Field(None, description="Installed applications")
    
    # Monitoring and performance
    monitoring_enabled: bool = Field(True, description="Whether monitoring is enabled")
    backup_enabled: bool = Field(True, description="Whether backup is enabled")
    
    # Maintenance
    maintenance_window: Optional[str] = Field(None, max_length=255, description="Maintenance window")
    
    # Security
    security_group: Optional[str] = Field(None, max_length=255, description="Security group")
    compliance_tags: Optional[List[str]] = Field(None, description="Compliance tags")
    
    # Custom metadata
    tags: Optional[Dict[str, str]] = Field(None, description="Custom tags")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")
    
    @validator('ip_address')
    def validate_ip_address(cls, v):
        if v is not None:
            import ipaddress
            try:
                ipaddress.ip_address(v)
            except ValueError:
                raise ValueError('Invalid IP address format')
        return v
    
    @validator('mac_address')
    def validate_mac_address(cls, v):
        if v is not None:
            import re
            if not re.match(r'^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$', v):
                raise ValueError('Invalid MAC address format')
        return v


class ServerCreate(ServerBase):
    """Schema for creating a server"""
    pass


class ServerUpdate(BaseModel):
    """Schema for updating a server"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    hostname: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    server_type: Optional[ServerTypeEnum] = None
    operating_system: Optional[OperatingSystemEnum] = None
    os_version: Optional[str] = Field(None, max_length=100)
    
    # Hardware specifications
    cpu_cores: Optional[int] = Field(None, ge=1)
    cpu_model: Optional[str] = Field(None, max_length=255)
    memory_gb: Optional[float] = Field(None, ge=0)
    storage_gb: Optional[float] = Field(None, ge=0)
    
    # Network information
    ip_address: Optional[str] = Field(None, max_length=45)
    mac_address: Optional[str] = Field(None, max_length=17)
    network_interfaces: Optional[Dict[str, Any]] = None
    
    # Location and environment
    datacenter: Optional[str] = Field(None, max_length=255)
    rack: Optional[str] = Field(None, max_length=100)
    rack_position: Optional[str] = Field(None, max_length=50)
    environment: Optional[str] = Field(None, max_length=50)
    
    # Services and applications
    services: Optional[List[str]] = None
    applications: Optional[List[str]] = None
    
    # Monitoring and performance
    monitoring_enabled: Optional[bool] = None
    backup_enabled: Optional[bool] = None
    
    # Maintenance
    maintenance_window: Optional[str] = Field(None, max_length=255)
    
    # Security
    security_group: Optional[str] = Field(None, max_length=255)
    compliance_tags: Optional[List[str]] = None
    
    # Custom metadata
    tags: Optional[Dict[str, str]] = None
    metadata: Optional[Dict[str, Any]] = None
    
    @validator('ip_address')
    def validate_ip_address(cls, v):
        if v is not None:
            import ipaddress
            try:
                ipaddress.ip_address(v)
            except ValueError:
                raise ValueError('Invalid IP address format')
        return v
    
    @validator('mac_address')
    def validate_mac_address(cls, v):
        if v is not None:
            import re
            if not re.match(r'^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$', v):
                raise ValueError('Invalid MAC address format')
        return v


class ServerStatusUpdate(BaseModel):
    """Schema for updating server status"""
    status: ServerStatusEnum = Field(..., description="New server status")
    reason: Optional[str] = Field(None, max_length=500, description="Reason for status change")


class ServerInfo(ServerBase):
    """Schema for server information response"""
    id: int = Field(..., description="Server ID")
    status: ServerStatusEnum = Field(..., description="Server status")
    
    # Relationships
    owner_id: Optional[int] = Field(None, description="Owner user ID")
    owner_username: Optional[str] = Field(None, description="Owner username")
    
    # Performance metrics
    cpu_usage_percent: Optional[float] = Field(None, ge=0, le=100, description="CPU usage percentage")
    memory_usage_percent: Optional[float] = Field(None, ge=0, le=100, description="Memory usage percentage")
    disk_usage_percent: Optional[float] = Field(None, ge=0, le=100, description="Disk usage percentage")
    network_in_mbps: Optional[float] = Field(None, ge=0, description="Network input in Mbps")
    network_out_mbps: Optional[float] = Field(None, ge=0, description="Network output in Mbps")
    
    # Availability
    uptime_seconds: Optional[int] = Field(None, ge=0, description="Uptime in seconds")
    last_seen_at: Optional[datetime] = Field(None, description="Last seen timestamp")
    
    # Timestamps
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
    
    class Config:
        from_attributes = True


class ServerSummary(BaseModel):
    """Schema for server summary (list view)"""
    id: int = Field(..., description="Server ID")
    name: str = Field(..., description="Server name")
    hostname: Optional[str] = Field(None, description="Server hostname")
    status: ServerStatusEnum = Field(..., description="Server status")
    server_type: ServerTypeEnum = Field(..., description="Server type")
    operating_system: OperatingSystemEnum = Field(..., description="Operating system")
    ip_address: Optional[str] = Field(None, description="Primary IP address")
    environment: Optional[str] = Field(None, description="Environment")
    datacenter: Optional[str] = Field(None, description="Datacenter location")
    
    # Basic specs
    cpu_cores: Optional[int] = Field(None, description="Number of CPU cores")
    memory_gb: Optional[float] = Field(None, description="Memory in GB")
    storage_gb: Optional[float] = Field(None, description="Storage in GB")
    
    # Performance indicators
    cpu_usage_percent: Optional[float] = Field(None, ge=0, le=100, description="CPU usage percentage")
    memory_usage_percent: Optional[float] = Field(None, ge=0, le=100, description="Memory usage percentage")
    
    # Owner
    owner_username: Optional[str] = Field(None, description="Owner username")
    
    # Timestamps
    created_at: datetime = Field(..., description="Creation timestamp")
    last_seen_at: Optional[datetime] = Field(None, description="Last seen timestamp")
    
    class Config:
        from_attributes = True


class ServerMetrics(BaseModel):
    """Schema for server performance metrics"""
    server_id: int = Field(..., description="Server ID")
    timestamp: datetime = Field(..., description="Metrics timestamp")
    
    # CPU metrics
    cpu_usage_percent: Optional[float] = Field(None, ge=0, le=100)
    cpu_load_1min: Optional[float] = Field(None, ge=0)
    cpu_load_5min: Optional[float] = Field(None, ge=0)
    cpu_load_15min: Optional[float] = Field(None, ge=0)
    
    # Memory metrics
    memory_usage_percent: Optional[float] = Field(None, ge=0, le=100)
    memory_used_gb: Optional[float] = Field(None, ge=0)
    memory_available_gb: Optional[float] = Field(None, ge=0)
    
    # Disk metrics
    disk_usage_percent: Optional[float] = Field(None, ge=0, le=100)
    disk_used_gb: Optional[float] = Field(None, ge=0)
    disk_available_gb: Optional[float] = Field(None, ge=0)
    disk_read_iops: Optional[float] = Field(None, ge=0)
    disk_write_iops: Optional[float] = Field(None, ge=0)
    
    # Network metrics
    network_in_mbps: Optional[float] = Field(None, ge=0)
    network_out_mbps: Optional[float] = Field(None, ge=0)
    network_packets_in: Optional[int] = Field(None, ge=0)
    network_packets_out: Optional[int] = Field(None, ge=0)
    
    # System metrics
    uptime_seconds: Optional[int] = Field(None, ge=0)
    process_count: Optional[int] = Field(None, ge=0)
    connection_count: Optional[int] = Field(None, ge=0)
    
    class Config:
        from_attributes = True


class ServerHealthCheck(BaseModel):
    """Schema for server health check response"""
    server_id: int = Field(..., description="Server ID")
    is_healthy: bool = Field(..., description="Overall health status")
    checks: Dict[str, Any] = Field(..., description="Individual health checks")
    last_check_at: datetime = Field(..., description="Last health check timestamp")
    
    class Config:
        from_attributes = True


# Response schemas
class ServerListResponse(BaseModel):
    """Schema for server list response"""
    servers: List[ServerSummary] = Field(..., description="List of servers")
    total: int = Field(..., description="Total number of servers")
    page: int = Field(..., description="Current page number")
    per_page: int = Field(..., description="Items per page")
    pages: int = Field(..., description="Total number of pages")


class ServerStatsResponse(BaseModel):
    """Schema for server statistics response"""
    total_servers: int = Field(..., description="Total number of servers")
    by_status: Dict[str, int] = Field(..., description="Count by status")
    by_type: Dict[str, int] = Field(..., description="Count by type")
    by_os: Dict[str, int] = Field(..., description="Count by operating system")
    by_environment: Dict[str, int] = Field(..., description="Count by environment")
    by_datacenter: Dict[str, int] = Field(..., description="Count by datacenter")
    
    # Resource utilization
    total_cpu_cores: int = Field(0, description="Total CPU cores")
    total_memory_gb: float = Field(0, description="Total memory in GB")
    total_storage_gb: float = Field(0, description="Total storage in GB")
    
    # Health metrics
    healthy_servers: int = Field(0, description="Number of healthy servers")
    unhealthy_servers: int = Field(0, description="Number of unhealthy servers")
    avg_cpu_usage: Optional[float] = Field(None, description="Average CPU usage")
    avg_memory_usage: Optional[float] = Field(None, description="Average memory usage")