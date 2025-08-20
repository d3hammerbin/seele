#!/usr/bin/env python3
"""
End-to-end tests for Seele Resource Management System.

These tests simulate real user workflows and test the complete system
integration including authentication, resource management, file operations,
and system monitoring.
"""

import asyncio
import json
import tempfile
from pathlib import Path
from typing import Dict, Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import app
from app.models.user import User
from app.models.resource import Resource
from app.models.server import Server, ServerType, ServerStatus, OperatingSystem
# Role model has been replaced with UserRole enum in User model
from tests.conftest import TestUtils


@pytest.mark.e2e
class TestCompleteUserWorkflow:
    """Test complete user workflows from registration to resource management."""
    
    async def test_complete_user_lifecycle(self):
        """Test complete user lifecycle: login (user created automatically), manage resources, logout."""
        # Setup test database
        from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
        from sqlalchemy.pool import StaticPool
        from app.models.base import Base
        from app.database.session import get_db
        
        test_engine = create_async_engine(
            "sqlite+aiosqlite:///:memory:",
            poolclass=StaticPool,
            connect_args={"check_same_thread": False},
        )
        TestSessionLocal = async_sessionmaker(
            bind=test_engine,
            expire_on_commit=False,
        )
        
        async def get_test_db():
            async with TestSessionLocal() as session:
                yield session
        
        app.dependency_overrides[get_db] = get_test_db
        
        # Create tables
        async with test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        try:
            async with AsyncClient(app=app, base_url="http://test") as client:
                # Create test server
                async with TestSessionLocal() as db:
                    test_server = Server(
                        name="Test Server",
                        hostname="test.example.com",
                        ip_address="192.168.1.100",
                        server_type=ServerType.VIRTUAL,
                        status=ServerStatus.ONLINE,
                        operating_system=OperatingSystem.LINUX,
                        notes="Test server for e2e test"
                    )
                    db.add(test_server)
                    await db.commit()
                    await db.refresh(test_server)
                
                # Step 1: Login as user - user will be created automatically from LDAP
                # Using LDAP test user from ldap.txt
                login_response = await client.post("/api/v1/auth/login", data={
                    "username": "jdoe",  # Common user from LDAP
                    "password": "password123"
                })
                if login_response.status_code != 200:
                    print(f"Login failed with status {login_response.status_code}")
                    print(f"Response: {login_response.text}")
                assert login_response.status_code == 200
                
                login_data = login_response.json()
                access_token = login_data["access_token"]
                headers = {"Authorization": f"Bearer {access_token}"}
                
                # Step 2: Get current user info
                me_response = await client.get("/api/v1/auth/me", headers=headers)
                assert me_response.status_code == 200
                user_info = me_response.json()
                assert user_info["username"] == "jdoe"
                
                # Step 3: Create resources
                resources_created = []
                for i in range(3):
                    resource_data = {
                        "name": f"Test Resource {i+1}",
                        "description": f"Description for test resource {i+1}",
                        "resource_type": "service",
                        "server_id": test_server.id
                    }
                    
                    create_resource_response = await client.post(
                        "/api/v1/resources/",
                        json=resource_data,
                        headers=headers
                    )
                    assert create_resource_response.status_code == 201
                    resource = create_resource_response.json()
                    resources_created.append(resource)
                
                # Step 4: List user's resources
                my_resources_response = await client.get("/api/v1/resources/my", headers=headers)
                assert my_resources_response.status_code == 200
                my_resources = my_resources_response.json()
                assert len(my_resources) == 3
                
                # Step 5: Update a resource
                resource_to_update = resources_created[0]
                update_data = {
                    "name": "Updated Test Resource",
                    "description": "Updated description"
                }
                
                update_response = await client.put(
                    f"/api/v1/resources/{resource_to_update['id']}",
                    json=update_data,
                    headers=headers
                )
                assert update_response.status_code == 200
                updated_resource = update_response.json()
                assert updated_resource["name"] == update_data["name"]
                
                # Step 6: Search resources
                search_response = await client.get(
                    "/api/v1/resources/search",
                    params={"q": "Updated"},
                    headers=headers
                )
                assert search_response.status_code == 200
                search_results = search_response.json()
                assert len(search_results) >= 1
                
                # Step 7: Delete a resource
                resource_to_delete = resources_created[1]
                delete_response = await client.delete(
                    f"/api/v1/resources/{resource_to_delete['id']}",
                    headers=headers
                )
                assert delete_response.status_code == 204
                
                # Verify resource is deleted
                get_deleted_response = await client.get(
                    f"/api/v1/resources/{resource_to_delete['id']}",
                    headers=headers
                )
                assert get_deleted_response.status_code == 404
                
                # Test completed - user was created automatically via LDAP login
                # Password management is handled by LDAP, not by the application
        
        finally:
            # Clean up dependency overrides
            app.dependency_overrides.clear()


@pytest.mark.e2e
class TestFileUploadWorkflow:
    """Test complete file upload and management workflow."""
    
    async def test_file_upload_download_workflow(self, client: AsyncClient, test_user_headers: Dict[str, str], sample_file: Path):
        """Test complete file upload, download, and management workflow."""
        # Step 1: Upload a file
        with open(sample_file, "rb") as f:
            upload_response = await client.post(
                "/api/v1/files/upload",
                files={"file": ("test_file.txt", f, "text/plain")},
                data={"description": "Test file upload"},
                headers=test_user_headers
            )
        
        assert upload_response.status_code == 201
        upload_data = upload_response.json()
        file_id = upload_data["id"]
        
        # Step 2: Get file info
        file_info_response = await client.get(
            f"/api/v1/resources/{file_id}",
            headers=test_user_headers
        )
        assert file_info_response.status_code == 200
        file_info = file_info_response.json()
        assert file_info["resource_type"] == "file"
        
        # Step 3: Download the file
        download_response = await client.get(
            f"/api/v1/files/{file_id}/download",
            headers=test_user_headers
        )
        assert download_response.status_code == 200
        assert download_response.headers["content-type"] == "text/plain"
        
        # Step 4: Update file metadata
        update_response = await client.put(
            f"/api/v1/resources/{file_id}",
            json={
                "name": "Updated File Name",
                "description": "Updated file description"
            },
            headers=test_user_headers
        )
        assert update_response.status_code == 200
        
        # Step 5: List files
        files_response = await client.get(
            "/api/v1/resources/",
            params={"resource_type": "file"},
            headers=test_user_headers
        )
        assert files_response.status_code == 200
        files = files_response.json()
        assert len(files) >= 1
        
        # Step 6: Delete the file
        delete_response = await client.delete(
            f"/api/v1/resources/{file_id}",
            headers=test_user_headers
        )
        assert delete_response.status_code == 204
        
        # Verify file is deleted
        get_deleted_response = await client.get(
            f"/api/v1/resources/{file_id}",
            headers=test_user_headers
        )
        assert get_deleted_response.status_code == 404


@pytest.mark.e2e
class TestAdminWorkflow:
    """Test complete admin workflow for user and system management."""
    
    async def test_admin_user_management_workflow(self, client: AsyncClient, admin_headers: Dict[str, str]):
        """Test complete admin workflow for managing users that were created via LDAP login."""
        # Step 1: Simulate users logging in via LDAP (users created automatically)
        # In a real scenario, these users would have logged in previously
        # For testing, we'll create some test users to simulate this
        users_created = []
        test_ldap_users = [
            {"username": "jdoe", "email": "john.doe@company.com", "full_name": "John Doe"},
            {"username": "asmith", "email": "alice.smith@company.com", "full_name": "Alice Smith"},
            {"username": "bwilson", "email": "bob.wilson@company.com", "full_name": "Bob Wilson"}
        ]
        
        # Simulate LDAP login for each user (this would create them automatically)
        for user_data in test_ldap_users:
            login_response = await client.post("/api/v1/auth/login", json={
                "username": user_data["username"],
                "password": "password123"  # LDAP password
            })
            # User creation happens automatically during successful LDAP login
            if login_response.status_code == 200:
                # Get user info after automatic creation
                token = login_response.json()["access_token"]
                user_headers = {"Authorization": f"Bearer {token}"}
                me_response = await client.get("/api/v1/auth/me", headers=user_headers)
                if me_response.status_code == 200:
                    users_created.append(me_response.json())
        
        # Step 2: List all users
        users_response = await client.get("/api/v1/users/", headers=admin_headers)
        assert users_response.status_code == 200
        all_users = users_response.json()
        assert len(all_users) >= 3
        
        # Step 3: Update a user
        user_to_update = users_created[0]
        update_data = {
            "full_name": "Updated User Name",
            "email": "updated.user@example.com"
        }
        
        update_response = await client.put(
            f"/api/v1/users/{user_to_update['id']}",
            json=update_data,
            headers=admin_headers
        )
        assert update_response.status_code == 200
        updated_user = update_response.json()
        assert updated_user["full_name"] == update_data["full_name"]
        
        # Step 4: Deactivate a user
        user_to_deactivate = users_created[1]
        deactivate_response = await client.post(
            f"/api/v1/users/{user_to_deactivate['id']}/deactivate",
            headers=admin_headers
        )
        assert deactivate_response.status_code == 200
        
        # Verify user is deactivated
        get_user_response = await client.get(
            f"/api/v1/users/{user_to_deactivate['id']}",
            headers=admin_headers
        )
        assert get_user_response.status_code == 200
        user_info = get_user_response.json()
        assert user_info["is_active"] is False
        
        # Step 5: Reactivate the user
        activate_response = await client.post(
            f"/api/v1/users/{user_to_deactivate['id']}/activate",
            headers=admin_headers
        )
        assert activate_response.status_code == 200
        
        # Step 6: Delete a user
        user_to_delete = users_created[2]
        delete_response = await client.delete(
            f"/api/v1/users/{user_to_delete['id']}",
            headers=admin_headers
        )
        assert delete_response.status_code == 204
        
        # Verify user is deleted
        get_deleted_response = await client.get(
            f"/api/v1/users/{user_to_delete['id']}",
            headers=admin_headers
        )
        assert get_deleted_response.status_code == 404


@pytest.mark.e2e
class TestSystemMonitoringWorkflow:
    """Test system monitoring and health check workflows."""
    
    async def test_monitoring_endpoints_workflow(self, client: AsyncClient):
        """Test complete monitoring and health check workflow."""
        # Step 1: Check application health
        health_response = await client.get("/api/v1/monitoring/health")
        assert health_response.status_code == 200
        health_data = health_response.json()
        assert health_data["status"] == "healthy"
        assert "timestamp" in health_data
        assert "version" in health_data
        
        # Step 2: Check database health
        db_health_response = await client.get("/api/v1/monitoring/health/db")
        assert db_health_response.status_code == 200
        db_health_data = db_health_response.json()
        assert db_health_data["status"] == "healthy"
        
        # Step 3: Check Redis health (if available)
        redis_health_response = await client.get("/api/v1/monitoring/health/redis")
        # Redis might not be available in test environment
        assert redis_health_response.status_code in [200, 503]
        
        # Step 4: Get application metrics
        metrics_response = await client.get("/api/v1/monitoring/metrics")
        assert metrics_response.status_code == 200
        metrics_data = metrics_response.json()
        assert "http_requests_total" in metrics_data
        assert "system_info" in metrics_data
        
        # Step 5: Get Prometheus metrics
        prometheus_response = await client.get("/api/v1/monitoring/metrics/prometheus")
        assert prometheus_response.status_code == 200
        prometheus_data = prometheus_response.text
        assert "http_requests_total" in prometheus_data
        
        # Step 6: Check system info
        info_response = await client.get("/api/v1/monitoring/info")
        assert info_response.status_code == 200
        info_data = info_response.json()
        assert "application" in info_data
        assert "system" in info_data
        assert "database" in info_data


@pytest.mark.e2e
class TestErrorHandlingWorkflow:
    """Test error handling and recovery workflows."""
    
    async def test_error_handling_workflow(self, client: AsyncClient, test_user_headers: Dict[str, str]):
        """Test various error scenarios and recovery."""
        # Step 1: Test 404 errors
        not_found_response = await client.get(
            "/api/v1/resources/99999",
            headers=test_user_headers
        )
        assert not_found_response.status_code == 404
        error_data = not_found_response.json()
        assert "detail" in error_data
        
        # Step 2: Test validation errors
        invalid_user_response = await client.post(
            "/api/v1/users/",
            json={"username": "", "email": "invalid-email"},
            headers=test_user_headers
        )
        assert invalid_user_response.status_code == 422
        validation_error = invalid_user_response.json()
        assert "detail" in validation_error
        
        # Step 3: Test unauthorized access
        unauthorized_response = await client.get("/api/v1/users/")
        assert unauthorized_response.status_code == 401
        
        # Step 4: Test forbidden access (regular user trying admin action)
        forbidden_response = await client.post(
            "/api/v1/users/",
            json={
                "username": "testuser",
                "email": "test@example.com",
                "password": "password"
            },
            headers=test_user_headers
        )
        assert forbidden_response.status_code == 403
        
        # Step 5: Test rate limiting (if implemented)
        # Make multiple rapid requests
        rate_limit_responses = []
        for _ in range(10):
            response = await client.get("/api/v1/monitoring/health", headers=test_user_headers)
            rate_limit_responses.append(response.status_code)
        
        # Most should succeed, but some might be rate limited
        success_count = sum(1 for status in rate_limit_responses if status == 200)
        assert success_count >= 5  # At least half should succeed


@pytest.mark.e2e
@pytest.mark.performance
class TestPerformanceWorkflow:
    """Test performance-related workflows."""
    
    async def test_bulk_operations_performance(self, client: AsyncClient, test_user_headers: Dict[str, str]):
        """Test performance of bulk operations."""
        import time
        
        # Step 1: Create multiple resources quickly
        start_time = time.time()
        resources_created = []
        
        for i in range(20):
            resource_data = {
                "name": f"Bulk Resource {i+1}",
                "description": f"Description for bulk resource {i+1}",
                "resource_type": "service"
            }
            
            create_response = await client.post(
                "/api/v1/resources/",
                json=resource_data,
                headers=test_user_headers
            )
            assert create_response.status_code == 201
            resources_created.append(create_response.json())
        
        creation_time = time.time() - start_time
        assert creation_time < 10.0  # Should create 20 resources in less than 10 seconds
        
        # Step 2: List resources with pagination
        start_time = time.time()
        list_response = await client.get(
            "/api/v1/resources/",
            params={"limit": 50, "offset": 0},
            headers=test_user_headers
        )
        list_time = time.time() - start_time
        
        assert list_response.status_code == 200
        assert list_time < 2.0  # Should list resources in less than 2 seconds
        
        # Step 3: Search resources
        start_time = time.time()
        search_response = await client.get(
            "/api/v1/resources/search",
            params={"q": "Bulk"},
            headers=test_user_headers
        )
        search_time = time.time() - start_time
        
        assert search_response.status_code == 200
        assert search_time < 2.0  # Should search in less than 2 seconds
        search_results = search_response.json()
        assert len(search_results) >= 20
        
        # Step 4: Clean up - delete all created resources
        start_time = time.time()
        for resource in resources_created:
            delete_response = await client.delete(
                f"/api/v1/resources/{resource['id']}",
                headers=test_user_headers
            )
            assert delete_response.status_code == 204
        
        deletion_time = time.time() - start_time
        assert deletion_time < 10.0  # Should delete 20 resources in less than 10 seconds


@pytest.mark.e2e
class TestConcurrentOperations:
    """Test concurrent operations and race conditions."""
    
    async def test_concurrent_resource_creation(self, client: AsyncClient, test_user_headers: Dict[str, str]):
        """Test concurrent resource creation."""
        async def create_resource(index: int):
            resource_data = {
                "name": f"Concurrent Resource {index}",
                "description": f"Created concurrently {index}",
                "resource_type": "service"
            }
            
            response = await client.post(
                "/api/v1/resources/",
                json=resource_data,
                headers=test_user_headers
            )
            return response
        
        # Create 10 resources concurrently
        tasks = [create_resource(i) for i in range(10)]
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Check that all operations succeeded
        success_count = 0
        resource_ids = []
        
        for response in responses:
            if not isinstance(response, Exception) and response.status_code == 201:
                success_count += 1
                resource_ids.append(response.json()["id"])
        
        assert success_count == 10  # All concurrent operations should succeed
        assert len(set(resource_ids)) == 10  # All resources should have unique IDs
        
        # Clean up
        for resource_id in resource_ids:
            await client.delete(
                f"/api/v1/resources/{resource_id}",
                headers=test_user_headers
            )


@pytest.mark.e2e
@pytest.mark.slow
class TestDataConsistency:
    """Test data consistency across operations."""
    
    async def test_data_consistency_workflow(self, client: AsyncClient, test_user_headers: Dict[str, str], admin_headers: Dict[str, str]):
        """Test data consistency across multiple operations."""
        # Step 1: Create a resource
        resource_data = {
             "name": "Consistency Test Resource",
             "description": "Testing data consistency",
             "resource_type": "service"
         }
        
        create_response = await client.post(
            "/api/v1/resources/",
            json=resource_data,
            headers=test_user_headers
        )
        assert create_response.status_code == 201
        resource = create_response.json()
        resource_id = resource["id"]
        
        # Step 2: Verify resource appears in various listings
        # My resources
        my_resources_response = await client.get("/api/v1/resources/my", headers=test_user_headers)
        assert my_resources_response.status_code == 200
        my_resources = my_resources_response.json()
        assert any(r["id"] == resource_id for r in my_resources)
        
        # Public resources
        public_resources_response = await client.get("/api/v1/resources/public", headers=test_user_headers)
        assert public_resources_response.status_code == 200
        public_resources = public_resources_response.json()
        assert any(r["id"] == resource_id for r in public_resources)
        
        # All resources (admin view)
        all_resources_response = await client.get("/api/v1/resources/", headers=admin_headers)
        assert all_resources_response.status_code == 200
        all_resources = all_resources_response.json()
        assert any(r["id"] == resource_id for r in all_resources)
        
        # Step 3: Update resource and verify consistency
        update_data = {
            "name": "Updated Consistency Test Resource"
        }
        
        update_response = await client.put(
            f"/api/v1/resources/{resource_id}",
            json=update_data,
            headers=test_user_headers
        )
        assert update_response.status_code == 200
        
        # Verify update is reflected everywhere
        get_response = await client.get(
            f"/api/v1/resources/{resource_id}",
            headers=test_user_headers
        )
        assert get_response.status_code == 200
        updated_resource = get_response.json()
        assert updated_resource["name"] == update_data["name"]
        assert updated_resource["is_public"] == update_data["is_public"]
        
        # Should no longer appear in public resources
        public_resources_response = await client.get("/api/v1/resources/public", headers=test_user_headers)
        assert public_resources_response.status_code == 200
        public_resources = public_resources_response.json()
        assert not any(r["id"] == resource_id for r in public_resources)
        
        # Step 4: Delete resource and verify consistency
        delete_response = await client.delete(
            f"/api/v1/resources/{resource_id}",
            headers=test_user_headers
        )
        assert delete_response.status_code == 204
        
        # Verify resource is gone from all listings
        my_resources_response = await client.get("/api/v1/resources/my", headers=test_user_headers)
        assert my_resources_response.status_code == 200
        my_resources = my_resources_response.json()
        assert not any(r["id"] == resource_id for r in my_resources)
        
        # Direct access should return 404
        get_deleted_response = await client.get(
            f"/api/v1/resources/{resource_id}",
            headers=test_user_headers
        )
        assert get_deleted_response.status_code == 404