#!/usr/bin/env python3
"""
User service for Seele Resource Management System.

This module provides business logic for user management including:
- User CRUD operations
- User authentication and authorization
- Role management
- User activation/deactivation
"""

from typing import List, Optional
from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

# Password functions removed - handled by LDAP
from app.models.user import User, UserRole
from app.schemas.user import UserCreate, UserUpdate
from app.core.logging import logger


class UserService:
    """
    Service class for user management operations.
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, user_data: UserCreate) -> User:
        """
        Create a new user.
        
        Args:
            user_data: User creation data
            
        Returns:
            Created user
            
        Raises:
            ValueError: If user already exists
        """
        # Check if user already exists
        existing_user = await self.get_by_email(user_data.email)
        if existing_user:
            raise ValueError("User with this email already exists")
        
        existing_user = await self.get_by_username(user_data.username)
        if existing_user:
            raise ValueError("User with this username already exists")
        
        # Create user (no password hashing for LDAP users)
        db_user = User(
            username=user_data.username,
            email=user_data.email,
            full_name=user_data.full_name,
            is_active=user_data.is_active if user_data.is_active is not None else True,
            ldap_dn=user_data.ldap_dn
        )
        
        self.db.add(db_user)
        await self.db.commit()
        await self.db.refresh(db_user)
        
        logger.info(f"User created: {db_user.username} ({db_user.email})")
        return db_user
    
    async def get(self, user_id: UUID) -> Optional[User]:
        """
        Get user by ID.
        
        Args:
            user_id: User ID
            
        Returns:
            User if found, None otherwise
        """
        result = await self.db.execute(
            select(User)
            .where(User.id == user_id)
        )
        return result.scalar_one_or_none()
    
    async def get_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email.
        
        Args:
            email: User email
            
        Returns:
            User if found, None otherwise
        """
        result = await self.db.execute(
            select(User)
            .where(User.email == email)
        )
        return result.scalar_one_or_none()
    
    async def get_by_username(self, username: str) -> Optional[User]:
        """
        Get user by username.
        
        Args:
            username: Username
            
        Returns:
            User if found, None otherwise
        """
        result = await self.db.execute(
            select(User)
            .where(User.username == username)
        )
        return result.scalar_one_or_none()
    
    async def authenticate(self, username: str, password: str) -> Optional[User]:
        """
        Authenticate user with username/email and password.
        Note: Local password authentication is disabled - handled by LDAP.
        This method now only returns None to force LDAP authentication.
        
        Args:
            username: Username or email
            password: Plain text password
            
        Returns:
            None (forces LDAP authentication)
        """
        # Local authentication disabled - all authentication handled by LDAP
        logger.info(f"Local authentication skipped for {username} - using LDAP")
        return None
    
    async def update(self, user_id: UUID, user_data: UserUpdate) -> Optional[User]:
        """
        Update user.
        
        Args:
            user_id: User ID
            user_data: User update data
            
        Returns:
            Updated user if found, None otherwise
        """
        user = await self.get(user_id)
        if not user:
            return None
        
        # Update fields
        update_data = user_data.model_dump(exclude_unset=True)
        
        if "password" in update_data:
            update_data["hashed_password"] = create_password_hash(update_data.pop("password"))
        
        for field, value in update_data.items():
            setattr(user, field, value)
        
        await self.db.commit()
        await self.db.refresh(user)
        
        logger.info(f"User updated: {user.username}")
        return user
    
    async def delete(self, user_id: UUID) -> bool:
        """
        Delete user.
        
        Args:
            user_id: User ID
            
        Returns:
            True if deleted, False if not found
        """
        user = await self.get(user_id)
        if not user:
            return False
        
        await self.db.delete(user)
        await self.db.commit()
        
        logger.info(f"User deleted: {user.username}")
        return True
    
    async def list_users(
        self,
        skip: int = 0,
        limit: int = 100,
        search: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> List[User]:
        """
        List users with optional filtering.
        
        Args:
            skip: Number of users to skip
            limit: Maximum number of users to return
            search: Search term for username, email, or full name
            is_active: Filter by active status
            
        Returns:
            List of users
        """
        query = select(User)
        
        # Apply filters
        conditions = []
        
        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    User.username.ilike(search_term),
                    User.email.ilike(search_term),
                    User.full_name.ilike(search_term)
                )
            )
        
        if is_active is not None:
            conditions.append(User.is_active == is_active)
        
        if conditions:
            query = query.where(and_(*conditions))
        
        query = query.offset(skip).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def activate(self, user_id: UUID) -> Optional[User]:
        """
        Activate user.
        
        Args:
            user_id: User ID
            
        Returns:
            Updated user if found, None otherwise
        """
        user = await self.get(user_id)
        if not user:
            return None
        
        user.is_active = True
        await self.db.commit()
        await self.db.refresh(user)
        
        logger.info(f"User activated: {user.username}")
        return user
    
    async def deactivate(self, user_id: UUID) -> Optional[User]:
        """
        Deactivate user.
        
        Args:
            user_id: User ID
            
        Returns:
            Updated user if found, None otherwise
        """
        user = await self.get(user_id)
        if not user:
            return None
        
        user.is_active = False
        await self.db.commit()
        await self.db.refresh(user)
        
        logger.info(f"User deactivated: {user.username}")
        return user
    
    async def assign_role(self, user_id: UUID, role_name: str) -> Optional[User]:
        """
        Assign role to user.
        
        Args:
            user_id: User ID
            role_name: Role name
            
        Returns:
            Updated user if found, None otherwise
        """
        user = await self.get(user_id)
        if not user:
            return None
        
        # Validate role name
        try:
            new_role = UserRole(role_name)
        except ValueError:
            raise ValueError(f"Invalid role '{role_name}'. Valid roles: {[r.value for r in UserRole]}")
        
        # Update user role
        user.role = new_role
        await self.db.commit()
        await self.db.refresh(user)
        
        logger.info(f"Role '{role_name}' assigned to user: {user.username}")
        
        return user
    
    async def remove_role(self, user_id: UUID, role_name: str) -> Optional[User]:
        """
        Remove role from user (sets to default USER role).
        
        Args:
            user_id: User ID
            role_name: Role name to remove
            
        Returns:
            Updated user if found, None otherwise
        """
        user = await self.get(user_id)
        if not user:
            return None
        
        # Check if user currently has the specified role
        if user.role.value == role_name:
            # Set to default USER role
            user.role = UserRole.USER
            await self.db.commit()
            await self.db.refresh(user)
            
            logger.info(f"Role '{role_name}' removed from user: {user.username}, set to USER role")
        
        return user
    
    # Password change method removed - handled by LDAP
    
    async def count_users(
        self,
        search: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> int:
        """
        Count users with optional filtering.
        
        Args:
            search: Search term for username, email, or full name
            is_active: Filter by active status
            
        Returns:
            Number of users
        """
        from sqlalchemy import func
        
        query = select(func.count(User.id))
        
        # Apply filters (same as list_users)
        conditions = []
        
        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    User.username.ilike(search_term),
                    User.email.ilike(search_term),
                    User.full_name.ilike(search_term)
                )
            )
        
        if is_active is not None:
            conditions.append(User.is_active == is_active)
        
        if conditions:
            query = query.where(and_(*conditions))
        
        result = await self.db.execute(query)
        return result.scalar()