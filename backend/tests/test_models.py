import pytest
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
# Role model has been replaced with UserRole enum in User model
from app.models.resource import Resource
# Password functions removed - handled by LDAP


class TestUserModel:
    """Test User model functionality."""
    
    async def test_create_user(self, db_session: AsyncSession):
        """Test user creation."""
        user_data = {
            "username": "testuser",
            "email": "test@example.com",
            "full_name": "Test User",
            # hashed_password removed - handled by LDAP
            "is_active": True,

        }
        
        user = User(**user_data)
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)
        
        assert user.id is not None
        assert user.username == "testuser"
        assert user.email == "test@example.com"
        assert user.full_name == "Test User"
        assert user.is_active is True
        assert user.is_active is True  # Check is_active instead
        assert user.created_at is not None
        assert isinstance(user.created_at, datetime)
    
    # Password hashing test removed - handled by LDAP
    
    async def test_user_unique_constraints(self, db_session: AsyncSession):
        """Test unique constraints on username and email."""
        # Create first user
        user1 = User(
            username="testuser",
            email="test@example.com",
            # hashed_password removed - handled by LDAP
        )
        db_session.add(user1)
        await db_session.commit()
        
        # Try to create user with same username
        user2 = User(
            username="testuser",  # Same username
            email="different@example.com",
            # hashed_password removed - handled by LDAP
        )
        db_session.add(user2)
        
        with pytest.raises(Exception):  # Should raise integrity error
            await db_session.commit()
    
    async def test_user_str_representation(self, db_session: AsyncSession):
        """Test user string representation."""
        user = User(
            username="testuser",
            email="test@example.com",
            # hashed_password removed - handled by LDAP
        )
        
        assert str(user) == "testuser"
    
    async def test_user_default_values(self, db_session: AsyncSession):
        """Test user default values."""
        user = User(
            username="testuser",
            email="test@example.com",
            # hashed_password removed - handled by LDAP
        )
        
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)
        
        assert user.is_active is True  # Default value
        assert user.is_active is True  # Default value
        assert user.created_at is not None
        assert user.updated_at is not None


# TestRoleModel removed - Role functionality now handled through UserRole enum in User model


class TestResourceModel:
    """Test Resource model functionality."""
    
    async def test_create_resource(self, db_session: AsyncSession, test_user: User):
        """Test resource creation."""
        resource_data = {
            "name": "Test Resource",
            "description": "A test resource",
            "resource_type": "document",
            "file_path": "/uploads/test.pdf",
            "file_size": 1024,
            "mime_type": "application/pdf",
            "owner_id": test_user.id,
            "is_public": False
        }
        
        resource = Resource(**resource_data)
        db_session.add(resource)
        await db_session.commit()
        await db_session.refresh(resource)
        
        assert resource.id is not None
        assert resource.name == "Test Resource"
        assert resource.description == "A test resource"
        assert resource.resource_type == "document"
        assert resource.file_path == "/uploads/test.pdf"
        assert resource.file_size == 1024
        assert resource.mime_type == "application/pdf"
        assert resource.created_by == test_user.id
        assert resource.is_public is False
        assert resource.created_at is not None
    
    async def test_resource_owner_relationship(self, db_session: AsyncSession, test_user: User):
        """Test resource-owner relationship."""
        resource = Resource(
            name="Test Resource",
            resource_type="document",
            owner_id=test_user.id
        )
        
        db_session.add(resource)
        await db_session.commit()
        await db_session.refresh(resource)
        
        # Test relationship loading
        await db_session.refresh(resource, ['owner'])
        assert resource.owner is not None
        assert resource.owner.id == test_user.id
        assert resource.owner.username == test_user.username
    
    async def test_resource_default_values(self, db_session: AsyncSession, test_user: User):
        """Test resource default values."""
        resource = Resource(
            name="Test Resource",
            resource_type="document",
            owner_id=test_user.id
        )
        
        db_session.add(resource)
        await db_session.commit()
        await db_session.refresh(resource)
        
        assert resource.is_public is False  # Default value
        assert resource.created_at is not None
        assert resource.updated_at is not None
    
    async def test_resource_str_representation(self, db_session: AsyncSession, test_user: User):
        """Test resource string representation."""
        resource = Resource(
            name="Test Resource",
            resource_type="document",
            owner_id=test_user.id
        )
        
        assert str(resource) == "Test Resource"
    
    async def test_resource_file_info(self, db_session: AsyncSession, test_user: User):
        """Test resource file information fields."""
        resource = Resource(
            name="Large Document",
            resource_type="document",
            file_path="/uploads/large_doc.pdf",
            file_size=5242880,  # 5MB
            mime_type="application/pdf",
            checksum="abc123def456",
            owner_id=test_user.id
        )
        
        db_session.add(resource)
        await db_session.commit()
        await db_session.refresh(resource)
        
        assert resource.file_size == 5242880
        assert resource.mime_type == "application/pdf"
        assert resource.checksum == "abc123def456"
        
        # Test file size formatting (if implemented)
        size_mb = resource.file_size / (1024 * 1024)
        assert size_mb == 5.0


class TestModelRelationships:
    """Test model relationships."""
    
    async def test_user_resources_relationship(self, db_session: AsyncSession, test_user: User):
        """Test user-resources relationship."""
        # Create multiple resources for the user
        resources = []
        for i in range(3):
            resource = Resource(
                name=f"Resource {i+1}",
                resource_type="document",
                owner_id=test_user.id
            )
            resources.append(resource)
            db_session.add(resource)
        
        await db_session.commit()
        
        # Refresh user with resources
        await db_session.refresh(test_user, ['resources'])
        
        assert len(test_user.resources) == 3
        assert all(r.owner_id == test_user.id for r in test_user.resources)
    
    # test_user_roles_relationship removed - Role functionality now handled through UserRole enum


class TestModelValidation:
    """Test model validation and constraints."""
    
    async def test_user_email_validation(self, db_session: AsyncSession):
        """Test user email format validation."""
        # This would require custom validation in the model
        # For now, we test that email field accepts valid emails
        valid_emails = [
            "test@example.com",
            "user.name@domain.co.uk",
            "user+tag@example.org"
        ]
        
        for email in valid_emails:
            user = User(
                username=f"user_{email.split('@')[0]}",
                email=email
                # hashed_password removed - handled by LDAP
            )
            db_session.add(user)
        
        await db_session.commit()
        # If we reach here, all emails were accepted
        assert True
    
    async def test_resource_type_validation(self, db_session: AsyncSession, test_user: User):
        """Test resource type validation."""
        valid_types = ["document", "image", "video", "audio", "other"]
        
        for resource_type in valid_types:
            resource = Resource(
                name=f"Test {resource_type}",
                resource_type=resource_type,
                owner_id=test_user.id
            )
            db_session.add(resource)
        
        await db_session.commit()
        # If we reach here, all resource types were accepted
        assert True