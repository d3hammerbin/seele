import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from httpx import AsyncClient
from app.main import app
from app.database.session import get_db
from tests.conftest import test_db, client
import pytest

async def debug_e2e_issue():
    """Debug the specific e2e test issue"""
    
    # Import test fixtures
    from tests.conftest import test_user, test_server
    
    # Use the test client from conftest
    async with AsyncClient(app=app, base_url="http://test") as test_client:
        # Override the get_db dependency
        from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
        from sqlalchemy.pool import StaticPool
        from app.models.base import Base
        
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
            # Step 1: Create test data
            from app.models.user import User
            from app.models.server import Server
            
            async with TestSessionLocal() as db:
                # Create test user
                test_user = User(
                    username="jdoe",
                    email="jdoe@example.com",
                    full_name="John Doe",
                    is_active=True
                )
                db.add(test_user)
                await db.commit()
                await db.refresh(test_user)
                print(f"Created test user: {test_user.id}")
                
                # Create test server
                test_server = Server(
                    name="Test Server",
                    hostname="test.example.com",
                    ip_address="192.168.1.100",
                    notes="Test server for debugging"
                )
                db.add(test_server)
                await db.commit()
                await db.refresh(test_server)
                print(f"Created test server: {test_server.id}")
            
            # Step 2: Login
            login_data = {
                "username": "jdoe",
                "password": "password123"
            }
            
            login_response = await test_client.post("/api/v1/auth/login", data=login_data)
            print(f"Login response status: {login_response.status_code}")
            print(f"Login response: {login_response.text}")
            
            if login_response.status_code != 200:
                print("Login failed, cannot proceed with resource creation test")
                return
            
            token_data = login_response.json()
            headers = {"Authorization": f"Bearer {token_data['access_token']}"}
            
            # Step 3: Try to create resource
            resource_data = {
                "name": "Test Resource 1",
                "description": "Description for test resource 1",
                "resource_type": "service",
                "server_id": test_server.id
            }
            
            print(f"Attempting to create resource with data: {resource_data}")
            
            create_resource_response = await test_client.post(
                "/api/v1/resources/",
                json=resource_data,
                headers=headers
            )
            
            print(f"Resource creation response status: {create_resource_response.status_code}")
            print(f"Resource creation response: {create_resource_response.text}")
            
            if create_resource_response.status_code == 422:
                print("Validation error details:")
                error_data = create_resource_response.json()
                print(error_data)
            
        except Exception as e:
            print(f"Error during debug: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(debug_e2e_issue())