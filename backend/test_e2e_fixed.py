import pytest
import asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import app
from app.database.session import get_db
from app.models.server import Server, ServerType, ServerStatus, OperatingSystem
from app.models.user import User
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool
from app.models.base import Base

@pytest.mark.asyncio
async def test_complete_user_lifecycle_fixed():
    """Test complete user lifecycle with proper setup."""
    
    # Setup test database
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
                print(f"Created test server: {test_server.id}")
            
            # Step 1: Login
            login_response = await client.post("/api/v1/auth/login", data={
                "username": "jdoe",
                "password": "password123"
            })
            print(f"Login status: {login_response.status_code}")
            if login_response.status_code != 200:
                print(f"Login failed: {login_response.text}")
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
                print(f"Resource {i+1} creation status: {create_resource_response.status_code}")
                if create_resource_response.status_code != 201:
                    print(f"Resource creation failed: {create_resource_response.text}")
                assert create_resource_response.status_code == 201
                resource = create_resource_response.json()
                resources_created.append(resource)
            
            # Step 4: List user's resources
            my_resources_response = await client.get("/api/v1/resources/my", headers=headers)
            assert my_resources_response.status_code == 200
            my_resources = my_resources_response.json()
            assert len(my_resources) == 3
            
            print("All tests passed!")
            
    finally:
        app.dependency_overrides.clear()

if __name__ == "__main__":
    asyncio.run(test_complete_user_lifecycle_fixed())