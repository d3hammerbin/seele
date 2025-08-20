#!/usr/bin/env python3
"""
Routes module for Seele Resource Management System.

This module aggregates all API routes and provides the main API router.
"""

from fastapi import APIRouter

from .auth import router as auth_router
from .users import router as users_router
from .resources import router as resources_router
from .files import router as files_router
from .monitoring import router as monitoring_router

# Create main API router
api_router = APIRouter()

# Include all route modules
api_router.include_router(
    auth_router,
    prefix="/auth",
    tags=["authentication"]
)

api_router.include_router(
    users_router,
    prefix="/users",
    tags=["users"]
)

api_router.include_router(
    resources_router,
    prefix="/resources",
    tags=["resources"]
)

api_router.include_router(
    files_router,
    prefix="/files",
    tags=["files"]
)

api_router.include_router(
    monitoring_router,
    prefix="/monitoring",
    tags=["monitoring"]
)

__all__ = ["api_router"]