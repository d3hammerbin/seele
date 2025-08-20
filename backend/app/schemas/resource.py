from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, validator
from enum import Enum

from app.models.resource import ResourceType


# Enums for API responses
class ResourceTypeEnum(str, Enum):
    """Resource type enum for API"""
    CPU = "cpu"
    MEMORY = "memory"
    DISK = "disk"
    NETWORK = "network"
    PROCESS = "process"
    SERVICE = "service"
    CUSTOM = "custom"


class ResourceStatusEnum(str, Enum):
    """Resource status enum for API"""
    AVAILABLE = "available"
    IN_USE = "in_use"
    RESERVED = "reserved"
    MAINTENANCE = "maintenance"
    FAILED = "failed"
    DECOMMISSIONED = "decommissioned"
    PROVISIONING = "provisioning"
    UNKNOWN = "unknown"


class ResourceCategoryEnum(str, Enum):
    """Resource category enum for API"""
    HARDWARE = "hardware"
    SOFTWARE = "software"
    NETWORK = "network"
    STORAGE = "storage"
    COMPUTE = "compute"
    SECURITY = "security"
    MONITORING = "monitoring"
    BACKUP = "backup"
    OTHER = "other"


# Base schemas
class ResourceBase(BaseModel):
    """Base resource schema"""
    name: str = Field(..., min_length=1, max_length=255, description="Resource name")
    description: Optional[str] = Field(None, max_length=1000, description="Resource description")
    resource_type: ResourceTypeEnum = Field(..., description="Resource type")
    path: Optional[str] = Field(None, max_length=500, description="Resource path")
    command: Optional[str] = Field(None, max_length=1000, description="Command to execute")
    config: Optional[Dict[str, Any]] = Field(None, description="Resource configuration")
    thresholds: Optional[Dict[str, Any]] = Field(None, description="Resource thresholds")


class ResourceCreate(ResourceBase):
    """Schema for creating a resource"""
    server_id: Optional[int] = Field(None, description="Associated server ID")
    is_public: Optional[bool] = Field(False, description="Whether resource is public")


class ResourceUpdate(BaseModel):
    """Schema for updating a resource"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    resource_type: Optional[ResourceTypeEnum] = None
    path: Optional[str] = Field(None, max_length=500)
    command: Optional[str] = Field(None, max_length=1000)
    config: Optional[Dict[str, Any]] = None
    thresholds: Optional[Dict[str, Any]] = None
    server_id: Optional[int] = None
    is_public: Optional[bool] = Field(None, description="Whether resource is public")


class ResourceStatusUpdate(BaseModel):
    """Schema for updating resource status"""
    status: ResourceStatusEnum = Field(..., description="New resource status")
    reason: Optional[str] = Field(None, max_length=500, description="Reason for status change")


class ResourceInfo(ResourceBase):
    """Schema for resource information response"""
    id: int = Field(..., description="Resource ID")
    is_active: bool = Field(..., description="Whether resource is active")
    is_public: bool = Field(..., description="Whether resource is public")
    
    # Relationships
    server_id: Optional[int] = Field(None, description="Associated server ID")
    created_by: Optional[int] = Field(None, description="Created by user ID")
    
    # Timestamps
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
    
    class Config:
        from_attributes = True


# Aliases for backward compatibility
ResourceResponse = ResourceInfo


class ResourceSummary(BaseModel):
    """Schema for resource summary (list view)"""
    id: int = Field(..., description="Resource ID")
    name: str = Field(..., description="Resource name")
    resource_type: ResourceTypeEnum = Field(..., description="Resource type")
    description: Optional[str] = Field(None, description="Resource description")
    is_active: bool = Field(..., description="Whether resource is active")
    is_public: bool = Field(..., description="Whether resource is public")
    
    # Relationships
    server_id: Optional[int] = Field(None, description="Associated server ID")
    created_by: Optional[int] = Field(None, description="Created by user ID")
    
    # Timestamps
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
    
    class Config:
        from_attributes = True


class ResourceMetrics(BaseModel):
    """Schema for resource performance metrics"""
    resource_id: int = Field(..., description="Resource ID")
    timestamp: datetime = Field(..., description="Metrics timestamp")
    
    # Usage metrics
    utilization_percent: Optional[float] = Field(None, ge=0, le=100)
    capacity_used: Optional[float] = Field(None, ge=0)
    capacity_available: Optional[float] = Field(None, ge=0)
    
    # Performance metrics
    throughput: Optional[float] = Field(None, ge=0, description="Throughput metric")
    latency_ms: Optional[float] = Field(None, ge=0, description="Latency in milliseconds")
    iops: Optional[float] = Field(None, ge=0, description="I/O operations per second")
    bandwidth_mbps: Optional[float] = Field(None, ge=0, description="Bandwidth in Mbps")
    
    # Error metrics
    error_rate: Optional[float] = Field(None, ge=0, le=100, description="Error rate percentage")
    error_count: Optional[int] = Field(None, ge=0, description="Error count")
    
    # Custom metrics
    custom_metrics: Optional[Dict[str, float]] = Field(None, description="Custom metrics")
    
    class Config:
        from_attributes = True


class ResourceHealthCheck(BaseModel):
    """Schema for resource health check response"""
    resource_id: int = Field(..., description="Resource ID")
    is_healthy: bool = Field(..., description="Overall health status")
    health_score: Optional[float] = Field(None, ge=0, le=100, description="Health score (0-100)")
    checks: Dict[str, Any] = Field(..., description="Individual health checks")
    issues: Optional[List[str]] = Field(None, description="List of issues found")
    recommendations: Optional[List[str]] = Field(None, description="Recommendations")
    last_check_at: datetime = Field(..., description="Last health check timestamp")
    
    class Config:
        from_attributes = True


class ResourceAllocation(BaseModel):
    """Schema for resource allocation"""
    resource_id: int = Field(..., description="Resource ID")
    allocated_to: str = Field(..., description="Allocated to (user, service, etc.)")
    allocation_type: str = Field(..., description="Type of allocation")
    allocated_capacity: float = Field(..., ge=0, description="Allocated capacity")
    start_time: datetime = Field(..., description="Allocation start time")
    end_time: Optional[datetime] = Field(None, description="Allocation end time")
    priority: Optional[int] = Field(None, ge=1, le=10, description="Allocation priority (1-10)")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Allocation metadata")
    
    class Config:
        from_attributes = True


# Response schemas
class ResourceListResponse(BaseModel):
    """Schema for resource list response"""
    resources: List[ResourceSummary] = Field(..., description="List of resources")
    total: int = Field(..., description="Total number of resources")
    page: int = Field(..., description="Current page number")
    per_page: int = Field(..., description="Items per page")
    pages: int = Field(..., description="Total number of pages")


class ResourceStatsResponse(BaseModel):
    """Schema for resource statistics response"""
    total_resources: int = Field(..., description="Total number of resources")
    by_status: Dict[str, int] = Field(..., description="Count by status")
    by_type: Dict[str, int] = Field(..., description="Count by type")
    by_category: Dict[str, int] = Field(..., description="Count by category")
    by_location: Dict[str, int] = Field(..., description="Count by location")
    
    # Capacity metrics
    total_capacity: Dict[str, float] = Field(..., description="Total capacity by type")
    used_capacity: Dict[str, float] = Field(..., description="Used capacity by type")
    available_capacity: Dict[str, float] = Field(..., description="Available capacity by type")
    
    # Utilization metrics
    avg_utilization: Optional[float] = Field(None, description="Average utilization percentage")
    high_utilization_resources: int = Field(0, description="Resources with >80% utilization")
    low_utilization_resources: int = Field(0, description="Resources with <20% utilization")
    
    # Health metrics
    healthy_resources: int = Field(0, description="Number of healthy resources")
    unhealthy_resources: int = Field(0, description="Number of unhealthy resources")
    
    # Cost metrics
    total_cost_per_hour: Optional[float] = Field(None, description="Total cost per hour")
    total_cost_per_month: Optional[float] = Field(None, description="Total cost per month")


class ResourceUsageReport(BaseModel):
    """Schema for resource usage report"""
    resource_id: int = Field(..., description="Resource ID")
    resource_name: str = Field(..., description="Resource name")
    report_period: str = Field(..., description="Report period (daily, weekly, monthly)")
    start_date: datetime = Field(..., description="Report start date")
    end_date: datetime = Field(..., description="Report end date")
    
    # Usage statistics
    avg_utilization: Optional[float] = Field(None, description="Average utilization")
    max_utilization: Optional[float] = Field(None, description="Maximum utilization")
    min_utilization: Optional[float] = Field(None, description="Minimum utilization")
    
    # Performance statistics
    avg_performance: Optional[Dict[str, float]] = Field(None, description="Average performance metrics")
    peak_performance: Optional[Dict[str, float]] = Field(None, description="Peak performance metrics")
    
    # Availability
    uptime_percent: Optional[float] = Field(None, description="Uptime percentage")
    downtime_minutes: Optional[float] = Field(None, description="Total downtime in minutes")
    
    # Cost
    total_cost: Optional[float] = Field(None, description="Total cost for the period")
    cost_per_unit: Optional[float] = Field(None, description="Cost per unit of usage")
    
    class Config:
        from_attributes = True