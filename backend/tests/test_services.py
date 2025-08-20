import pytest
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.user import UserService
from app.services.resource import ResourceService
from app.services.auth import AuthService
from app.models.user import User
# Role model has been replaced with UserRole enum in User model
from app.models.resource import Resource
from app.schemas.user import UserCreate, UserUpdate
from app.schemas.resource import ResourceCreate, ResourceUpdate
# Password function removed - handled by LDAP
from app.core.exceptions import NotFoundException, ValidationException


class TestUserService:
    """Test UserService functionality."""
    
    @pytest.fixture
    def user_service(self, db_session: AsyncSession):
        return UserService(db_session)
    
    async def test_create_user(self, user_service: UserService):
        """Test user creation."""
        user_data = UserCreate(
            username="newuser",
            email="newuser@example.com",
            full_name="New User",
            # password removed - handled by LDAP
        )
        
        user = await user_service.create(user_data)
        
        assert user.username == "newuser"
        assert user.email == "newuser@example.com"
        assert user.full_name == "New User"
        assert user.is_active is True
        # Password assertions removed - handled by LDAP
    
    async def test_get_user_by_id(self, user_service: UserService, test_user: User):
        """Test getting user by ID."""
        user = await user_service.get(test_user.id)
        
        assert user is not None
        assert user.id == test_user.id
        assert user.username == test_user.username
    
    async def test_get_user_by_id_not_found(self, user_service: UserService):
        """Test getting non-existent user by ID."""
        user = await user_service.get(999)
        assert user is None
    
    async def test_get_user_by_username(self, user_service: UserService, test_user: User):
        """Test getting user by username."""
        user = await user_service.get_by_username(test_user.username)
        
        assert user is not None
        assert user.username == test_user.username
        assert user.id == test_user.id
    
    async def test_get_user_by_email(self, user_service: UserService, test_user: User):
        """Test getting user by email."""
        user = await user_service.get_by_email(test_user.email)
        
        assert user is not None
        assert user.email == test_user.email
        assert user.id == test_user.id
    
    async def test_update_user(self, user_service: UserService, test_user: User):
        """Test user update."""
        update_data = UserUpdate(
            full_name="Updated Name",
            email="updated@example.com"
        )
        
        updated_user = await user_service.update(test_user.id, update_data)
        
        assert updated_user.full_name == "Updated Name"
        assert updated_user.email == "updated@example.com"
        assert updated_user.username == test_user.username  # Unchanged
    
    async def test_delete_user(self, user_service: UserService, test_user: User):
        """Test user deletion."""
        result = await user_service.delete(test_user.id)
        
        assert result is True
        
        # Verify user is deleted
        deleted_user = await user_service.get(test_user.id)
        assert deleted_user is None
    
    async def test_list_users(self, user_service: UserService, test_user: User):
        """Test listing users."""
        users = await user_service.list_users(skip=0, limit=10)
        
        assert len(users) >= 1
        assert any(user.id == test_user.id for user in users)
    
    async def test_activate_deactivate_user(self, user_service: UserService, test_user: User):
        """Test user activation and deactivation."""
        # Deactivate user
        deactivated_user = await user_service.deactivate(test_user.id)
        assert deactivated_user.is_active is False
        
        # Activate user
        activated_user = await user_service.activate(test_user.id)
        assert activated_user.is_active is True
    
    # test_assign_role_to_user removed - Role functionality now handled through UserRole enum in User model


class TestResourceService:
    """Test ResourceService functionality."""
    
    @pytest.fixture
    def resource_service(self, db_session: AsyncSession):
        return ResourceService(db_session)
    
    async def test_create_resource(self, resource_service: ResourceService, test_user: User):
        """Test resource creation."""
        resource_data = ResourceCreate(
            name="Test Document",
            description="A test document",
            resource_type="document",
            file_path="/uploads/test.pdf",
            file_size=1024,
            mime_type="application/pdf"
        )
        
        resource = await resource_service.create_resource(resource_data, test_user.id)
        
        assert resource.name == "Test Document"
        assert resource.description == "A test document"
        assert resource.resource_type == "document"
        assert resource.created_by == test_user.id
        assert resource.is_public is False
    
    async def test_get_resource_by_id(self, resource_service: ResourceService, test_user: User):
        """Test getting resource by ID."""
        # Create a resource first
        resource_data = ResourceCreate(
            name="Test Resource",
            resource_type="document",
            owner_id=test_user.id
        )
        created_resource = await resource_service.create_resource(resource_data, test_user.id)
        
        # Get the resource
        resource = await resource_service.get_resource_by_id(created_resource.id)
        
        assert resource is not None
        assert resource.id == created_resource.id
        assert resource.name == "Test Resource"
    
    async def test_get_resource_by_id_not_found(self, resource_service: ResourceService):
        """Test getting non-existent resource by ID."""
        with pytest.raises(NotFoundException):
            await resource_service.get_resource_by_id(99999)
    
    async def test_update_resource(self, resource_service: ResourceService, test_user: User):
        """Test resource update."""
        # Create a resource first
        resource_data = ResourceCreate(
            name="Original Name",
            resource_type="document",
            owner_id=test_user.id
        )
        resource = await resource_service.create_resource(resource_data, test_user.id)
        
        # Update the resource
        update_data = ResourceUpdate(
            name="Updated Name",
            description="Updated description"
        )
        
        updated_resource = await resource_service.update_resource(resource.id, update_data)
        
        assert updated_resource.name == "Updated Name"
        assert updated_resource.description == "Updated description"
        assert updated_resource.resource_type == "document"  # Unchanged
    
    async def test_delete_resource(self, resource_service: ResourceService, test_user: User):
        """Test resource deletion."""
        # Create a resource first
        resource_data = ResourceCreate(
            name="To Delete",
            resource_type="document",
            owner_id=test_user.id
        )
        resource = await resource_service.create_resource(resource_data, test_user.id)
        
        # Delete the resource
        result = await resource_service.delete_resource(resource.id)
        
        assert result is True
        
        # Verify resource is deleted
        with pytest.raises(NotFoundException):
            await resource_service.get_resource_by_id(resource.id)
    
    async def test_list_resources_by_owner(self, resource_service: ResourceService, test_user: User):
        """Test listing resources by owner."""
        # Create multiple resources
        for i in range(3):
            resource_data = ResourceCreate(
                name=f"Resource {i+1}",
                resource_type="document",
                owner_id=test_user.id
            )
            await resource_service.create_resource(resource_data, test_user.id)
        
        # List resources
        resources, total = await resource_service.list_resources_by_owner(
            test_user.id, skip=0, limit=10
        )
        
        assert len(resources) >= 3
        assert total >= 3
        assert all(r.owner_id == test_user.id for r in resources)
    
    async def test_list_public_resources(self, resource_service: ResourceService, test_user: User):
        """Test listing public resources."""
        # Create public resource
        resource_data = ResourceCreate(
            name="Public Resource",
            resource_type="document",
            is_public=True,
            owner_id=test_user.id
        )
        public_resource = await resource_service.create_resource(resource_data, test_user.id)
        
        # Create private resource
        private_data = ResourceCreate(
            name="Private Resource",
            resource_type="document",
            is_public=False,
            owner_id=test_user.id
        )
        await resource_service.create_resource(private_data, test_user.id)
        
        # List public resources
        resources, total = await resource_service.list_public_resources(skip=0, limit=10)
        
        assert len(resources) >= 1
        assert all(r.is_public is True for r in resources)
        assert any(r.id == public_resource.id for r in resources)
    
    async def test_search_resources(self, resource_service: ResourceService, test_user: User):
        """Test resource search functionality."""
        # Create searchable resources
        search_terms = ["python", "javascript", "database"]
        for term in search_terms:
            resource_data = ResourceCreate(
                name=f"Guide to {term}",
                description=f"A comprehensive guide about {term}",
                resource_type="document",
                owner_id=test_user.id
            )
            await resource_service.create_resource(resource_data, test_user.id)
        
        # Search for resources
        results, total = await resource_service.search_resources(
            query="python", skip=0, limit=10
        )
        
        assert len(results) >= 1
        assert any("python" in r.name.lower() or "python" in (r.description or "").lower() 
                  for r in results)


class TestAuthService:
    """Test AuthService functionality."""
    
    @pytest.fixture
    def auth_service(self, db_session: AsyncSession):
        return AuthService(db_session)
    
    # Authentication tests removed - handled by LDAP
    
    @patch('app.services.auth_service.create_access_token')
    async def test_create_access_token_for_user(self, mock_create_token, auth_service: AuthService, test_user: User):
        """Test access token creation."""
        mock_create_token.return_value = "fake_token_123"
        
        token = await auth_service.create_access_token_for_user(test_user)
        
        assert token == "fake_token_123"
        mock_create_token.assert_called_once_with(
            data={"sub": test_user.username, "user_id": test_user.id}
        )
    
    # test_get_current_user_permissions and test_check_user_permission removed - Role functionality now handled through UserRole enum in User model
    
    # Password change tests removed - handled by LDAP


class TestServiceIntegration:
    """Test service integration scenarios."""
    
    async def test_user_resource_ownership(self, db_session: AsyncSession, test_user: User):
        """Test user-resource ownership integration."""
        user_service = UserService(db_session)
        resource_service = ResourceService(db_session)
        
        # Create resource for user
        resource_data = ResourceCreate(
            name="User's Document",
            resource_type="document",
            owner_id=test_user.id
        )
        resource = await resource_service.create_resource(resource_data, test_user.id)
        
        # Get user's resources
        resources, total = await resource_service.list_resources_by_owner(
            test_user.id, skip=0, limit=10
        )
        
        assert len(resources) >= 1
        assert any(r.id == resource.id for r in resources)
        assert all(r.owner_id == test_user.id for r in resources)
    
    # test_role_based_access_control removed - Role functionality now handled through UserRole enum in User model
    
    async def test_cascade_operations(self, db_session: AsyncSession, test_user: User):
        """Test cascade operations between services."""
        user_service = UserService(db_session)
        resource_service = ResourceService(db_session)
        
        # Create resources for user
        for i in range(3):
            resource_data = ResourceCreate(
                name=f"Document {i+1}",
                resource_type="document",
                owner_id=test_user.id
            )
            await resource_service.create_resource(resource_data, test_user.id)
        
        # Verify resources exist
        resources, total = await resource_service.list_resources_by_owner(
            test_user.id, skip=0, limit=10
        )
        assert len(resources) >= 3
        
        # Delete user (should handle cascade appropriately)
        # Note: This depends on your cascade configuration
        # You might want to implement soft delete or handle orphaned resources
        result = await user_service.delete(test_user.id)
        assert result is True