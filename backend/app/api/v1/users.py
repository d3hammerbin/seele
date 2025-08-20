from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, and_, func
from sqlalchemy.orm import selectinload
import logging

from app.core.config import settings
from app.core.logging import get_logger
from app.database.session import get_db_session
from app.middleware.auth import (
    get_current_user,
    require_permissions,
    require_roles,
    AdminRequired,
    ManagerRequired
)
from app.models.user import User, UserRole, UserStatus
from app.schemas.auth import UserInfo, MessageResponse
from app.schemas.user import UserListResponse, UserSummary
from app.auth import auth_service, AuthenticationError

logger = get_logger("app.api.users")

# Create router
router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "/",
    response_model=UserListResponse,
    status_code=status.HTTP_200_OK,
    summary="List users",
    description="Get list of users with pagination and filtering",
    dependencies=[Depends(ManagerRequired())]
)
async def list_users(
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(10, ge=1, le=100, description="Number of records per page"),
    search: Optional[str] = Query(None, description="Search in username, email, full_name"),
    role: Optional[UserRole] = Query(None, description="Filter by role"),
    status: Optional[UserStatus] = Query(None, description="Filter by status"),
    department: Optional[str] = Query(None, description="Filter by department"),
    is_ldap_user: Optional[bool] = Query(None, description="Filter by LDAP user status")
) -> Any:
    """List users with filtering and pagination"""
    try:
        logger.debug(f"User list request by {current_user.username}")
        
        # Calculate skip and limit from page and size
        skip = (page - 1) * size
        limit = size
        
        # Build base query for counting
        count_query = select(func.count(User.id)).where(User.deleted_at.is_(None))
        
        # Build query for data
        query = select(User).where(User.deleted_at.is_(None))
        
        # Apply filters to both queries
        filters = []
        
        if search:
            search_filter = or_(
                User.username.ilike(f"%{search}%"),
                User.email.ilike(f"%{search}%"),
                User.full_name.ilike(f"%{search}%")
            )
            filters.append(search_filter)
        
        if role:
            filters.append(User.role == role)
        
        if status:
            filters.append(User.status == status)
        
        if department:
            filters.append(User.department.ilike(f"%{department}%"))
        
        if is_ldap_user is not None:
            filters.append(User.is_ldap_user == is_ldap_user)
        
        # Apply filters
        if filters:
            count_query = count_query.where(and_(*filters))
            query = query.where(and_(*filters))
        
        # Get total count
        total_result = await db.execute(count_query)
        total = total_result.scalar()
        
        # Apply pagination and ordering
        query = query.offset(skip).limit(limit).order_by(User.created_at.desc())
        
        # Execute query
        result = await db.execute(query)
        users = result.scalars().all()
        
        # Convert to UserSummary
        user_list = []
        for user in users:
            user_summary = UserSummary(
                id=user.id,
                username=user.username,
                email=user.email,
                full_name=user.full_name,
                role=user.role,
                status=user.status,
                department=user.department,
                is_active=user.status == UserStatus.ACTIVE,
                last_login=user.last_login_at
            )
            user_list.append(user_summary)
        
        # Calculate pagination info
        total_pages = (total + size - 1) // size  # Ceiling division
        
        logger.debug(f"Returned {len(user_list)} users (page {page}/{total_pages})")
        
        return UserListResponse(
            users=user_list,
            total=total,
            page=page,
            per_page=size,
            pages=total_pages
        )
        
    except Exception as e:
        logger.error(f"Error listing users: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list users"
        )


@router.get(
    "/count",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="Get user count",
    description="Get total count of users with optional filtering",
    dependencies=[Depends(ManagerRequired())]
)
async def get_user_count(
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
    search: Optional[str] = Query(None, description="Search in username, email, full_name"),
    role: Optional[UserRole] = Query(None, description="Filter by role"),
    status: Optional[UserStatus] = Query(None, description="Filter by status"),
    department: Optional[str] = Query(None, description="Filter by department"),
    is_ldap_user: Optional[bool] = Query(None, description="Filter by LDAP user status")
) -> Any:
    """Get user count with filtering"""
    try:
        logger.debug(f"User count request by {current_user.username}")
        
        # Build query
        query = select(func.count(User.id)).where(User.deleted_at.is_(None))
        
        # Apply filters (same as list_users)
        if search:
            search_filter = or_(
                User.username.ilike(f"%{search}%"),
                User.email.ilike(f"%{search}%"),
                User.full_name.ilike(f"%{search}%")
            )
            query = query.where(search_filter)
        
        if role:
            query = query.where(User.role == role)
        
        if status:
            query = query.where(User.status == status)
        
        if department:
            query = query.where(User.department.ilike(f"%{department}%"))
        
        if is_ldap_user is not None:
            query = query.where(User.is_ldap_user == is_ldap_user)
        
        # Execute query
        result = await db.execute(query)
        total_count = result.scalar()
        
        # Get counts by status
        status_counts = {}
        for user_status in UserStatus:
            status_query = select(func.count(User.id)).where(
                and_(User.deleted_at.is_(None), User.status == user_status)
            )
            result = await db.execute(status_query)
            status_counts[user_status.value] = result.scalar()
        
        # Get counts by role
        role_counts = {}
        for user_role in UserRole:
            role_query = select(func.count(User.id)).where(
                and_(User.deleted_at.is_(None), User.role == user_role)
            )
            result = await db.execute(role_query)
            role_counts[user_role.value] = result.scalar()
        
        return {
            "total": total_count,
            "by_status": status_counts,
            "by_role": role_counts
        }
        
    except Exception as e:
        logger.error(f"Error getting user count: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user count"
        )


@router.get(
    "/{user_id}",
    response_model=UserInfo,
    status_code=status.HTTP_200_OK,
    summary="Get user by ID",
    description="Get detailed information about a specific user"
)
async def get_user(
    user_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user)
) -> Any:
    """Get user by ID"""
    try:
        # Check permissions - users can view their own profile, managers can view all
        if current_user.id != user_id and current_user.role not in [UserRole.ADMIN, UserRole.MANAGER]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions to view this user"
            )
        
        logger.debug(f"User detail request for ID {user_id} by {current_user.username}")
        
        # Get user
        result = await db.execute(
            select(User).where(
                and_(User.id == user_id, User.deleted_at.is_(None))
            )
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Convert to UserInfo
        user_info = UserInfo(
            id=user.id,
            username=user.username,
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            status=user.status,
            is_ldap_user=user.is_ldap_user,
            department=user.department,
            title=user.title,
            phone=user.phone,
            manager=user.manager,
            employee_id=user.employee_id,
            last_login_at=user.last_login_at,
            created_at=user.created_at,
            permissions=auth_service._get_user_permissions(user)
        )
        
        return user_info
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user"
        )


@router.put(
    "/{user_id}/status",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Update user status",
    description="Update user status (activate/deactivate/suspend)",
    dependencies=[Depends(AdminRequired())]
)
async def update_user_status(
    user_id: int,
    new_status: UserStatus,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user)
) -> Any:
    """Update user status"""
    try:
        logger.info(f"Status update request for user {user_id} to {new_status.value} by {current_user.username}")
        
        # Get user
        result = await db.execute(
            select(User).where(
                and_(User.id == user_id, User.deleted_at.is_(None))
            )
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Prevent self-deactivation
        if user.id == current_user.id and new_status != UserStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot deactivate your own account"
            )
        
        # Update status
        old_status = user.status
        user.status = new_status
        user.updated_at = func.now()
        
        await db.commit()
        
        logger.info(f"User {user.username} status updated from {old_status.value} to {new_status.value}")
        
        return MessageResponse(
            message=f"User status updated to {new_status.value}",
            success=True
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Error updating user status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update user status"
        )


@router.put(
    "/{user_id}/role",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Update user role",
    description="Update user role (admin/manager/user)",
    dependencies=[Depends(AdminRequired())]
)
async def update_user_role(
    user_id: int,
    new_role: UserRole,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user)
) -> Any:
    """Update user role"""
    try:
        logger.info(f"Role update request for user {user_id} to {new_role.value} by {current_user.username}")
        
        # Get user
        result = await db.execute(
            select(User).where(
                and_(User.id == user_id, User.deleted_at.is_(None))
            )
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Prevent self-demotion from admin
        if user.id == current_user.id and current_user.role == UserRole.ADMIN and new_role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot remove admin role from your own account"
            )
        
        # Update role
        old_role = user.role
        user.role = new_role
        user.updated_at = func.now()
        
        await db.commit()
        
        logger.info(f"User {user.username} role updated from {old_role.value} to {new_role.value}")
        
        return MessageResponse(
            message=f"User role updated to {new_role.value}",
            success=True
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Error updating user role: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update user role"
        )


@router.delete(
    "/{user_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete user",
    description="Soft delete a user (only for non-LDAP users)",
    dependencies=[Depends(AdminRequired())]
)
async def delete_user(
    user_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user)
) -> Any:
    """Soft delete user"""
    try:
        logger.info(f"Delete request for user {user_id} by {current_user.username}")
        
        # Get user
        result = await db.execute(
            select(User).where(
                and_(User.id == user_id, User.deleted_at.is_(None))
            )
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Prevent self-deletion
        if user.id == current_user.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete your own account"
            )
        
        # Prevent deletion of LDAP users
        if user.is_ldap_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete LDAP users"
            )
        
        # Soft delete
        user.soft_delete()
        await db.commit()
        
        logger.info(f"User {user.username} soft deleted")
        
        return MessageResponse(
            message="User deleted successfully",
            success=True
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Error deleting user: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete user"
        )


@router.post(
    "/sync-ldap",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Sync LDAP users",
    description="Synchronize users from LDAP directory",
    dependencies=[Depends(AdminRequired())]
)
async def sync_ldap_users(
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user)
) -> Any:
    """Sync users from LDAP"""
    try:
        if not settings.LDAP_ENABLED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="LDAP is not enabled"
            )
        
        logger.info(f"LDAP sync initiated by {current_user.username}")
        
        # TODO: Implement LDAP user synchronization
        # This would involve:
        # 1. Connect to LDAP
        # 2. Search for users
        # 3. Create/update users in database
        # 4. Handle group memberships
        # 5. Deactivate users not found in LDAP
        
        # For now, return a placeholder response
        return MessageResponse(
            message="LDAP synchronization completed (placeholder implementation)",
            success=True
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during LDAP sync: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="LDAP synchronization failed"
        )


@router.get(
    "/search",
    response_model=List[UserInfo],
    status_code=status.HTTP_200_OK,
    summary="Search users",
    description="Search users by various criteria",
    dependencies=[Depends(ManagerRequired())]
)
async def search_users(
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
    q: str = Query(..., min_length=2, description="Search query"),
    limit: int = Query(20, ge=1, le=100, description="Maximum results to return")
) -> Any:
    """Search users"""
    try:
        logger.debug(f"User search request: '{q}' by {current_user.username}")
        
        # Build search query
        search_filter = or_(
            User.username.ilike(f"%{q}%"),
            User.email.ilike(f"%{q}%"),
            User.full_name.ilike(f"%{q}%"),
            User.department.ilike(f"%{q}%"),
            User.title.ilike(f"%{q}%"),
            User.employee_id.ilike(f"%{q}%")
        )
        
        query = select(User).where(
            and_(User.deleted_at.is_(None), search_filter)
        ).limit(limit).order_by(User.full_name)
        
        # Execute query
        result = await db.execute(query)
        users = result.scalars().all()
        
        # Convert to UserInfo
        user_list = []
        for user in users:
            user_info = UserInfo(
                id=user.id,
                username=user.username,
                email=user.email,
                full_name=user.full_name,
                role=user.role,
                status=user.status,
                is_ldap_user=user.is_ldap_user,
                department=user.department,
                title=user.title,
                phone=user.phone,
                manager=user.manager,
                employee_id=user.employee_id,
                last_login_at=user.last_login_at,
                created_at=user.created_at,
                permissions=auth_service._get_user_permissions(user)
            )
            user_list.append(user_info)
        
        logger.debug(f"Search returned {len(user_list)} users")
        return user_list
        
    except Exception as e:
        logger.error(f"Error searching users: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to search users"
        )