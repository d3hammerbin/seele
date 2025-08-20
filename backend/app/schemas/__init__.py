# Schemas package
# This package contains Pydantic schemas for request/response validation

from .auth import *
from .server import *
from .resource import *
from .user import *

__all__ = [
    # Auth schemas
    "UserRole",
    "UserStatus", 
    "LoginRequest",
    "LoginResponse",
    "RefreshTokenRequest",
    "AccessTokenResponse",
    # Password-related schemas removed - handled by LDAP
    "VerifyEmailRequest",
    "UserInfo",
    "MessageResponse",
    "ErrorResponse",
    
    # User schemas
    "UserCreate",
    "UserUpdate",
    "UserSummary",
    "UserListResponse",
    "UserStatsResponse",
    "UserResponse",
    "UserList",
    
    # Server schemas
    "ServerStatusEnum",
    "ServerTypeEnum",
    "OperatingSystemEnum",
    "ServerBase",
    "ServerCreate",
    "ServerUpdate",
    "ServerStatusUpdate",
    "ServerInfo",
    "ServerSummary",
    "ServerMetrics",
    "ServerHealthCheck",
    "ServerListResponse",
    "ServerStatsResponse",
    
    # Resource schemas
    "ResourceTypeEnum",
    "ResourceStatusEnum",
    "ResourceCategoryEnum",
    "ResourceBase",
    "ResourceCreate",
    "ResourceUpdate",
    "ResourceStatusUpdate",
    "ResourceInfo",
    "ResourceSummary",
    "ResourceMetrics",
    "ResourceHealthCheck",
    "ResourceAllocation",
    "ResourceListResponse",
    "ResourceStatsResponse",
    "ResourceUsageReport",
    "ResourceResponse",
]