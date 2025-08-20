#!/usr/bin/env python3
"""
User management routes for Seele Resource Management System.

This module provides endpoints for user management including:
- User creation, retrieval, update, deletion
- User activation/deactivation
- Role assignment
- User listing and filtering
"""

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user, require_permission
from app.database.session import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate, UserResponse, UserList, UserListResponse, UserSummary
from app.services.user import UserService
from app.core.logging import logger

router = APIRouter()


# User creation endpoint removed - users are created automatically during LDAP login
# @router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
# async def create_user(...):
#     """Users are now created automatically during successful LDAP authentication"""
#     pass


@router.get("/", response_model=UserListResponse)
async def list_users(
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Items per page"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    search: Optional[str] = Query(None, description="Search in username, email, or full name"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("users", "read"))
) -> UserListResponse:
    """
    List users with pagination and optional filtering.
    
    Args:
        page: Page number (1-based)
        size: Items per page
        is_active: Filter by active status
        search: Search term
        db: Database session
        current_user: Current authenticated user with read permission
        
    Returns:
        UserListResponse with paginated users
    """
    try:
        # Calculate skip and limit from page and size
        skip = (page - 1) * size
        limit = size
        
        user_service = UserService(db)
        
        # Get total count
        total_count = await user_service.count_users(
            is_active=is_active,
            search=search
        )
        
        # Get paginated users
        users = await user_service.list_users(
            skip=skip,
            limit=limit,
            is_active=is_active,
            search=search
        )
        
        # Convert to UserSummary objects
        user_summaries = [UserSummary.from_orm(user) for user in users]
        
        # Calculate total pages
        total_pages = (total_count + size - 1) // size
        
        return UserListResponse(
            users=user_summaries,
            total=total_count,
            page=page,
            per_page=size,
            pages=total_pages
        )
        
    except Exception as e:
        logger.error(f"User listing error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during user listing"
        )


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("users", "read"))
) -> UserResponse:
    """
    Get user by ID.
    
    Args:
        user_id: User ID
        db: Database session
        current_user: Current authenticated user with read permission
        
    Returns:
        User information
        
    Raises:
        HTTPException: If user not found
    """
    try:
        user_service = UserService(db)
        user = await user_service.get(user_id)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        return UserResponse.from_orm(user)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"User retrieval error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during user retrieval"
        )


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    user_data: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("users", "update"))
) -> UserResponse:
    """
    Update user information.
    
    Args:
        user_id: User ID
        user_data: User update data
        db: Database session
        current_user: Current authenticated user with update permission
        
    Returns:
        Updated user information
        
    Raises:
        HTTPException: If user not found or update fails
    """
    try:
        user_service = UserService(db)
        
        # Check if user exists
        existing_user = await user_service.get(user_id)
        if not existing_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Check for email conflicts if email is being updated
        if user_data.email and user_data.email != existing_user.email:
            email_conflict = await user_service.get_by_email(user_data.email)
            if email_conflict and email_conflict.id != user_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email already exists"
                )
        
        user = await user_service.update(user_id, user_data)
        logger.info(f"User updated: {user.username} by {current_user.username}")
        
        return UserResponse.from_orm(user)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"User update error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during user update"
        )


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("users", "delete"))
) -> None:
    """
    Delete user.
    
    Args:
        user_id: User ID
        db: Database session
        current_user: Current authenticated user with delete permission
        
    Raises:
        HTTPException: If user not found or deletion fails
    """
    try:
        user_service = UserService(db)
        
        # Check if user exists
        existing_user = await user_service.get(user_id)
        if not existing_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Prevent self-deletion
        if existing_user.id == current_user.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete your own account"
            )
        
        await user_service.delete(user_id)
        logger.info(f"User deleted: {existing_user.username} by {current_user.username}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"User deletion error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during user deletion"
        )


@router.post("/{user_id}/activate", response_model=UserResponse)
async def activate_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("users", "update"))
) -> UserResponse:
    """
    Activate user account.
    
    Args:
        user_id: User ID
        db: Database session
        current_user: Current authenticated user with update permission
        
    Returns:
        Updated user information
        
    Raises:
        HTTPException: If user not found
    """
    try:
        user_service = UserService(db)
        
        user = await user_service.get(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        user = await user_service.activate(user_id)
        logger.info(f"User activated: {user.username} by {current_user.username}")
        
        return UserResponse.from_orm(user)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"User activation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during user activation"
        )


@router.post("/{user_id}/deactivate", response_model=UserResponse)
async def deactivate_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("users", "update"))
) -> UserResponse:
    """
    Deactivate user account.
    
    Args:
        user_id: User ID
        db: Database session
        current_user: Current authenticated user with update permission
        
    Returns:
        Updated user information
        
    Raises:
        HTTPException: If user not found or trying to deactivate self
    """
    try:
        user_service = UserService(db)
        
        user = await user_service.get(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Prevent self-deactivation
        if user.id == current_user.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot deactivate your own account"
            )
        
        user = await user_service.deactivate(user_id)
        logger.info(f"User deactivated: {user.username} by {current_user.username}")
        
        return UserResponse.from_orm(user)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"User deactivation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during user deactivation"
        )


@router.post("/{user_id}/roles/{role_id}", response_model=UserResponse)
async def assign_role(
    user_id: UUID,
    role_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("users", "update"))
) -> UserResponse:
    """
    Assign role to user.
    
    Args:
        user_id: User ID
        role_id: Role ID
        db: Database session
        current_user: Current authenticated user with update permission
        
    Returns:
        Updated user information
        
    Raises:
        HTTPException: If user or role not found
    """
    try:
        user_service = UserService(db)
        
        user = await user_service.assign_role(user_id, role_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User or role not found"
            )
        
        logger.info(f"Role assigned to user: {user.username} by {current_user.username}")
        
        return UserResponse.from_orm(user)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Role assignment error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during role assignment"
        )


@router.delete("/{user_id}/roles/{role_id}", response_model=UserResponse)
async def remove_role(
    user_id: UUID,
    role_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("users", "update"))
) -> UserResponse:
    """
    Remove role from user.
    
    Args:
        user_id: User ID
        role_id: Role ID
        db: Database session
        current_user: Current authenticated user with update permission
        
    Returns:
        Updated user information
        
    Raises:
        HTTPException: If user or role not found
    """
    try:
        user_service = UserService(db)
        
        user = await user_service.remove_role(user_id, role_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User or role not found"
            )
        
        logger.info(f"Role removed from user: {user.username} by {current_user.username}")
        
        return UserResponse.from_orm(user)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Role removal error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during role removal"
        )