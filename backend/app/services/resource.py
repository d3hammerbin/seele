#!/usr/bin/env python3
"""
Resource service for Seele Resource Management System.

This module provides business logic for resource management including:
- Resource CRUD operations
- Resource search and filtering
- Access control and permissions
- File management integration
"""

from typing import List, Optional

from sqlalchemy import and_, or_, select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.resource import Resource
from app.models.user import User
from app.schemas.resource import ResourceCreate, ResourceUpdate
from app.core.logging import logger


class ResourceService:
    """
    Service class for resource management operations.
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, resource_data: ResourceCreate, owner_id: int) -> Resource:
        """
        Create a new resource.
        
        Args:
            resource_data: Resource creation data
            owner_id: ID of the resource owner
            
        Returns:
            Created resource
        """
        db_resource = Resource(
            name=resource_data.name,
            description=resource_data.description,
            resource_type=resource_data.resource_type,
            server_id=resource_data.server_id,
            created_by=owner_id
        )
        
        self.db.add(db_resource)
        await self.db.commit()
        await self.db.refresh(db_resource)
        
        logger.info(f"Resource created: {db_resource.name} by {owner_id}")
        return db_resource
    
    async def get(self, resource_id: int) -> Optional[Resource]:
        """
        Get resource by ID.
        
        Args:
            resource_id: Resource ID
            
        Returns:
            Resource if found, None otherwise
        """
        result = await self.db.execute(
            select(Resource)
            .options(selectinload(Resource.creator))
            .where(Resource.id == resource_id)
        )
        return result.scalar_one_or_none()
    
    async def update(self, resource_id: int, resource_data: ResourceUpdate) -> Optional[Resource]:
        """
        Update resource.
        
        Args:
            resource_id: Resource ID
            resource_data: Resource update data
            
        Returns:
            Updated resource if found, None otherwise
        """
        resource = await self.get(resource_id)
        if not resource:
            return None
        
        # Update fields
        update_data = resource_data.model_dump(exclude_unset=True)
        
        for field, value in update_data.items():
            if field == "metadata" and value:
                # Merge metadata instead of replacing
                current_metadata = resource.metadata or {}
                current_metadata.update(value)
                setattr(resource, field, current_metadata)
            else:
                setattr(resource, field, value)
        
        await self.db.commit()
        await self.db.refresh(resource)
        
        logger.info(f"Resource updated: {resource.name}")
        return resource
    
    async def delete(self, resource_id: int) -> bool:
        """
        Delete resource.
        
        Args:
            resource_id: Resource ID
            
        Returns:
            True if deleted, False if not found
        """
        resource = await self.get(resource_id)
        if not resource:
            return False
        
        await self.db.delete(resource)
        await self.db.commit()
        
        logger.info(f"Resource deleted: {resource.name}")
        return True
    
    async def list_resources(
        self,
        skip: int = 0,
        limit: int = 100,
        search: Optional[str] = None,
        resource_type: Optional[str] = None,
        is_public: Optional[bool] = None,
        owner_id: Optional[int] = None
    ) -> List[Resource]:
        """
        List resources with optional filtering.
        
        Args:
            skip: Number of resources to skip
            limit: Maximum number of resources to return
            search: Search term for name or description
            resource_type: Filter by resource type
            is_public: Filter by public status
            owner_id: Filter by owner ID
            
        Returns:
            List of resources
        """
        query = select(Resource).options(selectinload(Resource.creator))
        
        # Apply filters
        conditions = []
        
        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    Resource.name.ilike(search_term),
                    Resource.description.ilike(search_term)
                )
            )
        
        if resource_type:
            conditions.append(Resource.resource_type == resource_type)
        
        if is_public is not None:
            conditions.append(Resource.is_public == is_public)
        
        if owner_id:
            conditions.append(Resource.created_by == owner_id)
        
        if conditions:
            query = query.where(and_(*conditions))
        
        query = query.order_by(Resource.created_at.desc()).offset(skip).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def list_public_resources(
        self,
        skip: int = 0,
        limit: int = 100,
        search: Optional[str] = None,
        resource_type: Optional[str] = None
    ) -> List[Resource]:
        """
        List public resources.
        
        Args:
            skip: Number of resources to skip
            limit: Maximum number of resources to return
            search: Search term for name or description
            resource_type: Filter by resource type
            
        Returns:
            List of public resources
        """
        return await self.list_resources(
            skip=skip,
            limit=limit,
            search=search,
            resource_type=resource_type,
            is_public=True
        )
    
    async def list_user_resources(
        self,
        user_id: int,
        skip: int = 0,
        limit: int = 100,
        search: Optional[str] = None,
        resource_type: Optional[str] = None
    ) -> List[Resource]:
        """
        List resources owned by a specific user.
        
        Args:
            user_id: User ID
            skip: Number of resources to skip
            limit: Maximum number of resources to return
            search: Search term for name or description
            resource_type: Filter by resource type
            
        Returns:
            List of user's resources
        """
        return await self.list_resources(
            skip=skip,
            limit=limit,
            search=search,
            resource_type=resource_type,
            owner_id=user_id
        )
    
    async def search_resources(
        self,
        query: str,
        skip: int = 0,
        limit: int = 100,
        resource_type: Optional[str] = None,
        user_id: Optional[int] = None,
        include_private: bool = False
    ) -> List[Resource]:
        """
        Search resources by query string.
        
        Args:
            query: Search query
            skip: Number of resources to skip
            limit: Maximum number of resources to return
            resource_type: Filter by resource type
            user_id: Current user ID (for access control)
            include_private: Whether to include private resources
            
        Returns:
            List of matching resources
        """
        search_query = select(Resource).options(selectinload(Resource.creator))
        
        # Search conditions
        search_term = f"%{query}%"
        search_conditions = or_(
            Resource.name.ilike(search_term),
            Resource.description.ilike(search_term)
        )
        
        conditions = [search_conditions]
        
        # Access control
        if not include_private:
            if user_id:
                # Include public resources and user's own resources
                access_conditions = or_(
                    Resource.is_public == True,
                    Resource.created_by == user_id
                )
                conditions.append(access_conditions)
            else:
                # Only public resources for anonymous users
                conditions.append(Resource.is_public == True)
        
        # Resource type filter
        if resource_type:
            conditions.append(Resource.resource_type == resource_type)
        
        search_query = search_query.where(and_(*conditions))
        search_query = search_query.order_by(Resource.created_at.desc()).offset(skip).limit(limit)
        
        result = await self.db.execute(search_query)
        return result.scalars().all()
    
    async def count_resources(
        self,
        resource_type: Optional[str] = None,
        is_public: Optional[bool] = None,
        owner_id: Optional[int] = None
    ) -> int:
        """
        Count resources with optional filtering.
        
        Args:
            resource_type: Filter by resource type
            is_public: Filter by public status
            owner_id: Filter by owner ID
            
        Returns:
            Number of resources
        """
        query = select(func.count(Resource.id))
        
        conditions = []
        
        if resource_type:
            conditions.append(Resource.resource_type == resource_type)
        
        if is_public is not None:
            conditions.append(Resource.is_public == is_public)
        
        if owner_id:
            conditions.append(Resource.created_by == owner_id)
        
        if conditions:
            query = query.where(and_(*conditions))
        
        result = await self.db.execute(query)
        return result.scalar()
    
    async def get_resource_types(self) -> List[str]:
        """
        Get all distinct resource types.
        
        Returns:
            List of resource types
        """
        result = await self.db.execute(
            select(Resource.resource_type).distinct()
        )
        return [row[0] for row in result.fetchall()]
    
    async def check_access(self, resource_id: int, user_id: int, is_admin: bool = False) -> bool:
        """
        Check if user has access to a resource.
        
        Args:
            resource_id: Resource ID
            user_id: User ID
            is_admin: Whether user is admin
            
        Returns:
            True if user has access, False otherwise
        """
        resource = await self.get(resource_id)
        if not resource:
            return False
        
        # Admin has access to everything
        if is_admin:
            return True
        
        # Owner has access to their resources
        if resource.created_by == user_id:
            return True
        
        # Public resources are accessible to everyone
        if resource.is_public:
            return True
        
        return False
    
    async def get_recent_resources(
        self,
        user_id: Optional[int] = None,
        limit: int = 10,
        include_private: bool = False
    ) -> List[Resource]:
        """
        Get recently created resources.
        
        Args:
            user_id: Current user ID (for access control)
            limit: Maximum number of resources to return
            include_private: Whether to include private resources
            
        Returns:
            List of recent resources
        """
        query = select(Resource).options(selectinload(Resource.creator))
        
        conditions = []
        
        # Access control
        if not include_private:
            if user_id:
                # Include public resources and user's own resources
                access_conditions = or_(
                    Resource.is_public == True,
                    Resource.created_by == user_id
                )
                conditions.append(access_conditions)
            else:
                # Only public resources for anonymous users
                conditions.append(Resource.is_public == True)
        
        if conditions:
            query = query.where(and_(*conditions))
        
        query = query.order_by(Resource.created_at.desc()).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()