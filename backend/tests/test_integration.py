import pytest
import asyncio
from httpx import AsyncClient
from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession
from unittest.mock import patch, AsyncMock

from app.models.user import User
# Role model has been replaced with UserRole enum in User model
from app.models.resource import Resource
from app.services.user import UserService
from app.services.resource import ResourceService
from app.services.auth import AuthService


class TestUserManagementFlow:
    """Test complete user management workflow."""
    
    async def test_complete_user_lifecycle(self, client: AsyncClient, admin_headers: dict):
        """Test complete user lifecycle: login (auto-create), read, update, deactivate."""
        # 1. User logs in via LDAP (user created automatically)
        login_response = await client.post("/api/v1/auth/login", json={
            "username": "jdoe",  # LDAP user
            "password": "password123"
        })
        assert login_response.status_code == status.HTTP_200_OK
        
        # Get user info after automatic creation
        token = login_response.json()["access_token"]
        user_headers = {"Authorization": f"Bearer {token}"}
        me_response = await client.get("/api/v1/auth/me", headers=user_headers)
        assert me_response.status_code == status.HTTP_200_OK
        created_user = me_response.json()
        user_id = created_user["id"]
        
        # 2. Read user (admin can view user details)
        get_response = await client.get(
            f"/api/v1/users/{user_id}", 
            headers=admin_headers
        )
        assert get_response.status_code == status.HTTP_200_OK
        user_data_retrieved = get_response.json()
        assert user_data_retrieved["username"] == "jdoe"
        
        # 3. Update user
        update_data = {
            "full_name": "Updated Lifecycle User",
            "email": "updated_lifecycle@example.com"
        }
        update_response = await client.put(
            f"/api/v1/users/{user_id}", 
            json=update_data, 
            headers=admin_headers
        )
        assert update_response.status_code == status.HTTP_200_OK
        updated_user = update_response.json()
        assert updated_user["full_name"] == "Updated Lifecycle User"
        
        # 4. Deactivate user
        deactivate_response = await client.post(
            f"/api/v1/users/{user_id}/deactivate", 
            headers=admin_headers
        )
        assert deactivate_response.status_code == status.HTTP_200_OK
        
        # 5. Activate user
        activate_response = await client.post(
            f"/api/v1/users/{user_id}/activate", 
            headers=admin_headers
        )
        assert activate_response.status_code == status.HTTP_200_OK
        
        # 6. Delete user (soft delete - user remains in LDAP)
        delete_response = await client.delete(
            f"/api/v1/users/{user_id}", 
            headers=admin_headers
        )
        assert delete_response.status_code == status.HTTP_200_OK
        
        # 7. Verify user is deleted from application (still exists in LDAP)
        final_get_response = await client.get(
            f"/api/v1/users/{user_id}", 
            headers=admin_headers
        )
        assert final_get_response.status_code == status.HTTP_404_NOT_FOUND
    
    # User authentication flow test removed - password management handled by LDAP


class TestResourceManagementFlow:
    """Test complete resource management workflow."""
    
    async def test_complete_resource_lifecycle(self, client: AsyncClient, auth_headers: dict, sample_file):
        """Test complete resource lifecycle: upload, read, update, delete."""
        # 1. Upload file
        files = {"file": ("test_document.txt", sample_file, "text/plain")}
        upload_data = {
            "name": "Test Document",
            "description": "A test document for lifecycle testing",
            "resource_type": "document"
        }
        
        upload_response = await client.post(
            "/api/v1/upload/", 
            files=files, 
            data=upload_data, 
            headers=auth_headers
        )
        assert upload_response.status_code == status.HTTP_201_CREATED
        uploaded_resource = upload_response.json()
        resource_id = uploaded_resource["id"]
        
        # 2. Get resource details
        get_response = await client.get(
            f"/api/v1/resources/{resource_id}", 
            headers=auth_headers
        )
        assert get_response.status_code == status.HTTP_200_OK
        resource_details = get_response.json()
        assert resource_details["name"] == "Test Document"
        
        # 3. Update resource metadata
        update_data = {
            "name": "Updated Test Document",
            "description": "Updated description for test document",
            "is_public": True
        }
        
        update_response = await client.put(
            f"/api/v1/resources/{resource_id}", 
            json=update_data, 
            headers=auth_headers
        )
        assert update_response.status_code == status.HTTP_200_OK
        updated_resource = update_response.json()
        assert updated_resource["name"] == "Updated Test Document"
        assert updated_resource["is_public"] is True
        
        # 4. Download file
        download_response = await client.get(
            f"/api/v1/download/{resource_id}", 
            headers=auth_headers
        )
        assert download_response.status_code == status.HTTP_200_OK
        
        # 5. Verify resource appears in public list
        public_response = await client.get("/api/v1/resources/public")
        assert public_response.status_code == status.HTTP_200_OK
        public_resources = public_response.json()
        assert any(r["id"] == resource_id for r in public_resources["items"])
        
        # 6. Delete resource
        delete_response = await client.delete(
            f"/api/v1/resources/{resource_id}", 
            headers=auth_headers
        )
        assert delete_response.status_code == status.HTTP_200_OK
        
        # 7. Verify resource is deleted
        final_get_response = await client.get(
            f"/api/v1/resources/{resource_id}", 
            headers=auth_headers
        )
        assert final_get_response.status_code == status.HTTP_404_NOT_FOUND
    
    async def test_resource_search_and_filter_flow(self, client: AsyncClient, auth_headers: dict):
        """Test resource search and filtering workflow."""
        # 1. Create multiple resources with different types and names
        resources_data = [
            {"name": "Python Programming Guide", "resource_type": "document", "description": "Learn Python programming"},
            {"name": "JavaScript Tutorial", "resource_type": "document", "description": "Web development with JS"},
            {"name": "Database Design", "resource_type": "document", "description": "SQL and NoSQL databases"},
            {"name": "Python Logo", "resource_type": "image", "description": "Python programming language logo"},
            {"name": "Conference Video", "resource_type": "video", "description": "Tech conference presentation"}
        ]
        
        created_resources = []
        for resource_data in resources_data:
            response = await client.post(
                "/api/v1/resources/", 
                json=resource_data, 
                headers=auth_headers
            )
            assert response.status_code == status.HTTP_201_CREATED
            created_resources.append(response.json())
        
        # 2. Search for Python-related resources
        search_response = await client.get(
            "/api/v1/resources/search?q=python", 
            headers=auth_headers
        )
        assert search_response.status_code == status.HTTP_200_OK
        search_results = search_response.json()
        assert len(search_results["items"]) >= 2  # Should find both Python resources
        
        # 3. Filter by resource type
        filter_response = await client.get(
            "/api/v1/resources/?resource_type=document", 
            headers=auth_headers
        )
        assert filter_response.status_code == status.HTTP_200_OK
        filtered_results = filter_response.json()
        document_resources = [r for r in filtered_results["items"] if r["resource_type"] == "document"]
        assert len(document_resources) >= 3
        
        # 4. Get user's own resources
        my_resources_response = await client.get(
            "/api/v1/resources/my", 
            headers=auth_headers
        )
        assert my_resources_response.status_code == status.HTTP_200_OK
        my_resources = my_resources_response.json()
        assert len(my_resources["items"]) >= 5  # Should include all created resources
        
        # 5. Test pagination
        paginated_response = await client.get(
            "/api/v1/resources/?page=1&size=2", 
            headers=auth_headers
        )
        assert paginated_response.status_code == status.HTTP_200_OK
        paginated_results = paginated_response.json()
        assert len(paginated_results["items"]) <= 2
        assert paginated_results["page"] == 1
        assert paginated_results["size"] == 2


# TestRoleBasedAccessControl class removed - Role functionality now handled through UserRole enum in User model


class TestConcurrentOperations:
    """Test concurrent operations and race conditions."""
    
    async def test_concurrent_resource_creation(self, client: AsyncClient, auth_headers: dict):
        """Test concurrent resource creation."""
        async def create_resource(name: str):
            resource_data = {
                "name": f"Concurrent Resource {name}",
                "resource_type": "document"
            }
            response = await client.post(
                "/api/v1/resources/", 
                json=resource_data, 
                headers=auth_headers
            )
            return response
        
        # Create multiple resources concurrently
        tasks = [create_resource(f"Task_{i}") for i in range(10)]
        responses = await asyncio.gather(*tasks)
        
        # All requests should succeed
        for response in responses:
            assert response.status_code == status.HTTP_201_CREATED
        
        # All resources should have unique IDs
        resource_ids = [r.json()["id"] for r in responses]
        assert len(set(resource_ids)) == len(resource_ids)  # All unique
    
    async def test_concurrent_user_operations(self, client: AsyncClient, admin_headers: dict):
        """Test concurrent user operations on LDAP-created user."""
        # User logs in via LDAP (user created automatically)
        login_response = await client.post("/api/v1/auth/login", json={
            "username": "asmith",  # LDAP user for concurrent testing
            "password": "password123"
        })
        assert login_response.status_code == status.HTTP_200_OK
        
        # Get user info after automatic creation
        token = login_response.json()["access_token"]
        user_headers = {"Authorization": f"Bearer {token}"}
        me_response = await client.get("/api/v1/auth/me", headers=user_headers)
        assert me_response.status_code == status.HTTP_200_OK
        user = me_response.json()
        user_id = user["id"]
        
        async def update_user(field_value: str):
            update_data = {"full_name": f"Updated Name {field_value}"}
            response = await client.put(
                f"/api/v1/users/{user_id}", 
                json=update_data, 
                headers=admin_headers
            )
            return response
        
        # Perform concurrent updates
        tasks = [update_user(f"Update_{i}") for i in range(5)]
        responses = await asyncio.gather(*tasks)
        
        # All updates should succeed (last one wins)
        successful_responses = [r for r in responses if r.status_code == status.HTTP_200_OK]
        assert len(successful_responses) >= 1  # At least one should succeed


class TestErrorRecovery:
    """Test error recovery and resilience."""
    
    async def test_database_connection_recovery(self, client: AsyncClient, auth_headers: dict):
        """Test application recovery from database issues."""
        # This test would require mocking database failures
        # For now, we'll test that the application handles database errors gracefully
        
        with patch('app.database.get_db', side_effect=Exception("Database connection failed")):
            response = await client.get("/api/v1/resources/", headers=auth_headers)
            
            # Should return 500 error, not crash
            assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
            data = response.json()
            assert "detail" in data
    
    async def test_service_degradation(self, client: AsyncClient):
        """Test graceful service degradation."""
        # Health check should still work even if some services are down
        response = await client.get("/api/v1/health")
        assert response.status_code == status.HTTP_200_OK
        
        # Basic endpoints should be accessible
        response = await client.get("/api/v1/resources/public")
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_500_INTERNAL_SERVER_ERROR]


class TestPerformanceAndScaling:
    """Test performance and scaling scenarios."""
    
    async def test_large_resource_list_pagination(self, client: AsyncClient, auth_headers: dict):
        """Test pagination with large datasets."""
        # Create multiple resources
        for i in range(20):
            resource_data = {
                "name": f"Performance Test Resource {i:03d}",
                "resource_type": "document",
                "description": f"Resource for performance testing {i}"
            }
            response = await client.post(
                "/api/v1/resources/", 
                json=resource_data, 
                headers=auth_headers
            )
            assert response.status_code == status.HTTP_201_CREATED
        
        # Test pagination performance
        response = await client.get(
            "/api/v1/resources/?page=1&size=5", 
            headers=auth_headers
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["items"]) <= 5
        assert data["total"] >= 20
        
        # Test large page size
        response = await client.get(
            "/api/v1/resources/?page=1&size=100", 
            headers=auth_headers
        )
        assert response.status_code == status.HTTP_200_OK
    
    async def test_search_performance(self, client: AsyncClient, auth_headers: dict):
        """Test search performance with various queries."""
        # Test empty search
        response = await client.get(
            "/api/v1/resources/search?q=", 
            headers=auth_headers
        )
        assert response.status_code == status.HTTP_200_OK
        
        # Test single character search
        response = await client.get(
            "/api/v1/resources/search?q=a", 
            headers=auth_headers
        )
        assert response.status_code == status.HTTP_200_OK
        
        # Test long search query
        long_query = "a" * 100
        response = await client.get(
            f"/api/v1/resources/search?q={long_query}", 
            headers=auth_headers
        )
        assert response.status_code == status.HTTP_200_OK


class TestDataConsistency:
    """Test data consistency across operations."""
    
    async def test_user_resource_consistency(self, client: AsyncClient, admin_headers: dict):
        """Test consistency between user and resource data."""
        # User logs in via LDAP (user created automatically)
        login_response = await client.post("/api/v1/auth/login", json={
            "username": "bwilson",  # LDAP user for consistency testing
            "password": "password123"
        })
        assert login_response.status_code == status.HTTP_200_OK
        token = login_response.json()["access_token"]
        user_headers = {"Authorization": f"Bearer {token}"}
        
        # Get user info after automatic creation
        me_response = await client.get("/api/v1/auth/me", headers=user_headers)
        assert me_response.status_code == status.HTTP_200_OK
        user = me_response.json()
        
        # Create resources as the user
        for i in range(3):
            resource_data = {
                "name": f"Consistency Resource {i}",
                "resource_type": "document"
            }
            resource_response = await client.post(
                "/api/v1/resources/", 
                json=resource_data, 
                headers=user_headers
            )
            assert resource_response.status_code == status.HTTP_201_CREATED
        
        # Get user's resources
        my_resources_response = await client.get(
            "/api/v1/resources/my", 
            headers=user_headers
        )
        assert my_resources_response.status_code == status.HTTP_200_OK
        my_resources = my_resources_response.json()
        
        # Verify all resources belong to the user
        for resource in my_resources["items"]:
            assert resource["owner_id"] == user["id"]
        
        # Verify resource count matches
        assert len(my_resources["items"]) >= 3
    
    # test_role_permission_consistency removed - Role functionality now handled through UserRole enum in User model