#!/usr/bin/env python3
"""
Resource management routes for Seele Resource Management System.

This module provides endpoints for resource management including:
- Resource creation, retrieval, update, deletion
- Resource search and filtering
- Public and private resource access
- File upload and download
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.resource import ResourceCreate, ResourceUpdate, ResourceResponse
from app.services.resource import ResourceService
from app.core.logging import logger

router = APIRouter()


@router.post("/", response_model=ResourceResponse, status_code=status.HTTP_201_CREATED)
async def create_resource(
    resource_data: ResourceCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> ResourceResponse:
    """
    Create a new resource.
    
    Args:
        resource_data: Resource creation data
        db: Database session
        current_user: Current authenticated user
        
    Returns:
        Created resource information
        
    Raises:
        HTTPException: If resource creation fails
    """
    try:
        resource_service = ResourceService(db)
        resource = await resource_service.create(resource_data, current_user.id)
        
        logger.info(f"Resource created: {resource.name} by {current_user.username}")
        
        return ResourceResponse.from_orm(resource)
        
    except Exception as e:
        logger.error(f"Resource creation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during resource creation"
        )


@router.get("/", response_model=List[ResourceResponse])
async def list_resources(
    skip: int = Query(0, ge=0, description="Number of resources to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of resources to return"),
    resource_type: Optional[str] = Query(None, description="Filter by resource type"),
    is_public: Optional[bool] = Query(None, description="Filter by public status"),
    owner_id: Optional[int] = Query(None, description="Filter by owner ID"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> List[ResourceResponse]:
    """
    List resources with optional filtering.
    
    Args:
        skip: Number of resources to skip
        limit: Number of resources to return
        resource_type: Filter by resource type
        is_public: Filter by public status
        owner_id: Filter by owner ID
        db: Database session
        current_user: Current authenticated user
        
    Returns:
        List of resources
    """
    try:
        resource_service = ResourceService(db)
        resources = await resource_service.list_resources(
            skip=skip,
            limit=limit,
            resource_type=resource_type,
            is_public=is_public,
            owner_id=owner_id
        )
        
        return [ResourceResponse.from_orm(resource) for resource in resources]
        
    except Exception as e:
        logger.error(f"Resource listing error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during resource listing"
        )


@router.get("/my", response_model=List[ResourceResponse])
async def list_my_resources(
    skip: int = Query(0, ge=0, description="Number of resources to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of resources to return"),
    resource_type: Optional[str] = Query(None, description="Filter by resource type"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> List[ResourceResponse]:
    """
    List current user's resources.
    
    Args:
        skip: Number of resources to skip
        limit: Number of resources to return
        resource_type: Filter by resource type
        db: Database session
        current_user: Current authenticated user
        
    Returns:
        List of user's resources
    """
    try:
        resource_service = ResourceService(db)
        resources = await resource_service.list_user_resources(
            user_id=current_user.id,
            skip=skip,
            limit=limit,
            resource_type=resource_type
        )
        
        return [ResourceResponse.from_orm(resource) for resource in resources]
        
    except Exception as e:
        logger.error(f"My resources listing error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during my resources listing"
        )


@router.get("/public", response_model=List[ResourceResponse])
async def list_public_resources(
    skip: int = Query(0, ge=0, description="Number of resources to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of resources to return"),
    resource_type: Optional[str] = Query(None, description="Filter by resource type"),
    db: AsyncSession = Depends(get_db)
) -> List[ResourceResponse]:
    """
    List public resources (no authentication required).
    
    Args:
        skip: Number of resources to skip
        limit: Number of resources to return
        resource_type: Filter by resource type
        db: Database session
        
    Returns:
        List of public resources
    """
    try:
        resource_service = ResourceService(db)
        resources = await resource_service.list_public_resources(
            skip=skip,
            limit=limit,
            resource_type=resource_type
        )
        
        return [ResourceResponse.from_orm(resource) for resource in resources]
        
    except Exception as e:
        logger.error(f"Public resources listing error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during public resources listing"
        )


@router.get("/search", response_model=List[ResourceResponse])
async def search_resources(
    q: str = Query(..., min_length=1, description="Search query"),
    skip: int = Query(0, ge=0, description="Number of resources to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of resources to return"),
    resource_type: Optional[str] = Query(None, description="Filter by resource type"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> List[ResourceResponse]:
    """
    Search resources by name, description, or metadata.
    
    Args:
        q: Search query
        skip: Number of resources to skip
        limit: Number of resources to return
        resource_type: Filter by resource type
        db: Database session
        current_user: Current authenticated user
        
    Returns:
        List of matching resources
    """
    try:
        resource_service = ResourceService(db)
        resources = await resource_service.search_resources(
            query=q,
            skip=skip,
            limit=limit,
            resource_type=resource_type,
            user_id=current_user.id
        )
        
        return [ResourceResponse.from_orm(resource) for resource in resources]
        
    except Exception as e:
        logger.error(f"Resource search error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during resource search"
        )


@router.get("/{resource_id}", response_model=ResourceResponse)
async def get_resource(
    resource_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> ResourceResponse:
    """
    Get resource by ID.
    
    Args:
        resource_id: Resource ID
        db: Database session
        current_user: Current authenticated user
        
    Returns:
        Resource information
        
    Raises:
        HTTPException: If resource not found or access denied
    """
    try:
        resource_service = ResourceService(db)
        resource = await resource_service.get(resource_id)
        
        if not resource:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resource not found"
            )
        
        # Check access permissions
        if not resource.is_public and resource.created_by != current_user.id:
            # Check if user has admin permissions
            if current_user.role != "admin":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this resource"
                )
        
        return ResourceResponse.from_orm(resource)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Resource retrieval error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during resource retrieval"
        )


@router.put("/{resource_id}", response_model=ResourceResponse)
async def update_resource(
    resource_id: int,
    resource_data: ResourceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> ResourceResponse:
    """
    Update resource information.
    
    Args:
        resource_id: Resource ID
        resource_data: Resource update data
        db: Database session
        current_user: Current authenticated user
        
    Returns:
        Updated resource information
        
    Raises:
        HTTPException: If resource not found or access denied
    """
    try:
        resource_service = ResourceService(db)
        
        # Check if resource exists and user has permission
        existing_resource = await resource_service.get(resource_id)
        if not existing_resource:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resource not found"
            )
        
        # Check ownership or admin permissions
        if existing_resource.created_by != current_user.id:
            if current_user.role != "admin":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to update this resource"
                )
        
        resource = await resource_service.update(resource_id, resource_data)
        logger.info(f"Resource updated: {resource.name} by {current_user.username}")
        
        return ResourceResponse.from_orm(resource)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Resource update error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during resource update"
        )


@router.delete("/{resource_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_resource(
    resource_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> None:
    """
    Delete resource.
    
    Args:
        resource_id: Resource ID
        db: Database session
        current_user: Current authenticated user
        
    Raises:
        HTTPException: If resource not found or access denied
    """
    try:
        resource_service = ResourceService(db)
        
        # Check if resource exists and user has permission
        existing_resource = await resource_service.get(resource_id)
        if not existing_resource:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resource not found"
            )
        
        # Check ownership or admin permissions
        if existing_resource.created_by != current_user.id:
            if current_user.role != "admin":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to delete this resource"
                )
        
        await resource_service.delete(resource_id)
        logger.info(f"Resource deleted: {existing_resource.name} by {current_user.username}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Resource deletion error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during resource deletion"
        )