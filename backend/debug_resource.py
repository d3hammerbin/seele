#!/usr/bin/env python3

import asyncio
import sys
sys.path.append('.')

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.models.base import Base
from app.models.user import User
from app.models.server import Server, ServerType, ServerStatus, OperatingSystem
from app.schemas.resource import ResourceCreate
from app.services.resource import ResourceService

# Test database setup
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
    echo=False
)
TestSessionLocal = sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False
)

async def debug_resource_creation():
    """Debug resource creation to identify validation issues."""
    
    # Create tables
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Get test database session
    async with TestSessionLocal() as db:
        try:
            # Create a test user
            test_user = User(
                username="testuser",
                email="test@example.com",
                full_name="Test User",
                is_active=True,
                is_admin=False
            )
            db.add(test_user)
            await db.commit()
            await db.refresh(test_user)
            print(f"Created test user: {test_user.id}")
            
            # Create a test server
            test_server = Server(
                name="test-server-debug",
                hostname="test-debug.local",
                ip_address="192.168.1.100",
                server_type=ServerType.VIRTUAL,
                status=ServerStatus.ONLINE,
                operating_system=OperatingSystem.LINUX,
                notes="Debug test server"
            )
            db.add(test_server)
            await db.commit()
            await db.refresh(test_server)
            print(f"Created test server: {test_server.id}")
            
            # Try to create a resource
            resource_data = ResourceCreate(
                name="Debug Test Resource",
                description="A test resource for debugging",
                resource_type="service",
                server_id=test_server.id
            )
            
            print(f"Resource data: {resource_data.model_dump()}")
            
            resource_service = ResourceService(db)
            resource = await resource_service.create(resource_data, test_user.id)
            
            print(f"Successfully created resource: {resource.id}")
            print(f"Resource details: name={resource.name}, server_id={resource.server_id}, created_by={resource.created_by}")
            
        except Exception as e:
            print(f"Error creating resource: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(debug_resource_creation())