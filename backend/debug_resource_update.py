#!/usr/bin/env python3
"""
Debug script to test resource update operation.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the backend directory to Python path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
from app.models.user import User
from app.models.resource import Resource
from app.models.server import Server
from app.schemas.resource import ResourceCreate, ResourceUpdate
from app.services.resource import ResourceService
from app.services.user import UserService
# ServerService not available, will create server directly
from app.models import Base

async def debug_resource_update():
    """Debug resource update operation."""
    
    # Create async engine
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=True,  # Enable SQL logging
        future=True
    )
    
    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Create session
    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    
    async with async_session() as session:
        try:
            # Create services
            user_service = UserService(session)
            resource_service = ResourceService(session)
            
            # Create a test user
            test_user = User(
                username="testuser",
                email="test@example.com",
                full_name="Test User",
                is_active=True
            )
            session.add(test_user)
            await session.commit()
            await session.refresh(test_user)
            print(f"Created user: {test_user.id}")
            
            # Create a test server
            test_server = Server(
                name="Test Server",
                hostname="test.example.com",
                ip_address="192.168.1.100",
                server_type="linux",
                is_active=True,
                created_by=test_user.id
            )
            session.add(test_server)
            await session.commit()
            await session.refresh(test_server)
            print(f"Created server: {test_server.id}")
            
            # Create a test resource
            resource_data = ResourceCreate(
                name="Test Resource",
                description="A test resource",
                resource_type="cpu",
                server_id=test_server.id
            )
            
            created_resource = await resource_service.create(resource_data, test_user.id)
            print(f"Created resource: {created_resource.id}")
            
            # Try to update the resource
            update_data = ResourceUpdate(
                name="Updated Test Resource",
                description="Updated description"
            )
            
            print("Attempting to update resource...")
            updated_resource = await resource_service.update(created_resource.id, update_data)
            print(f"Successfully updated resource: {updated_resource.name}")
            
        except Exception as e:
            print(f"Error occurred: {type(e).__name__}: {str(e)}")
            import traceback
            traceback.print_exc()
        
        finally:
            await session.close()
    
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(debug_resource_update())