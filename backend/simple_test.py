import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from httpx import AsyncClient
from app.main import app
from app.database.session import get_db
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool
from app.models.base import Base
from app.models.user import User
from app.models.server import Server, ServerType, ServerStatus, OperatingSystem

async def simple_test():
    """Simple test to isolate the 422 error"""
    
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
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        try:
            # Create test data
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
                    server_type=ServerType.VIRTUAL,
                    status=ServerStatus.ONLINE,
                    operating_system=OperatingSystem.LINUX,
                    notes="Test server for debugging"
                )
                db.add(test_server)
                await db.commit()
                await db.refresh(test_server)
                print(f"Created test server: {test_server.id}")
            
            # Test login
            print("\n=== Testing Login ===")
            login_response = await client.post("/api/v1/auth/login", data={
                "username": "jdoe",
                "password": "password123"
            })
            print(f"Login status: {login_response.status_code}")
            if login_response.status_code != 200:
                print(f"Login failed: {login_response.text}")
                return
            
            token_data = login_response.json()
            headers = {"Authorization": f"Bearer {token_data['access_token']}"}
            print("Login successful")
            
            # Test resource creation
            print("\n=== Testing Resource Creation ===")
            resource_data = {
                "name": "Test Resource 1",
                "description": "Description for test resource 1",
                "resource_type": "service",
                "server_id": test_server.id
            }
            print(f"Resource data: {resource_data}")
            
            create_response = await client.post(
                "/api/v1/resources/",
                json=resource_data,
                headers=headers
            )
            print(f"Resource creation status: {create_response.status_code}")
            print(f"Resource creation response: {create_response.text}")
            
            if create_response.status_code == 422:
                print("\n=== 422 Error Details ===")
                try:
                    error_data = create_response.json()
                    print(f"Error details: {error_data}")
                except:
                    print("Could not parse error response as JSON")
            
        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(simple_test())