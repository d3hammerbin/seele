import asyncio
from httpx import AsyncClient
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.routes import api_router
from app.routes.monitoring import router as monitoring_router
from app.database.session import get_db_session
from app.models.base import Base

async def test_conftest_replica():
    """Replicate conftest.py setup exactly"""
    
    # Create test database engine (same as conftest.py)
    TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"
    test_engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        poolclass=None,  # Use NullPool for SQLite
        connect_args={"check_same_thread": False}
    )
    
    # Create session factory
    TestSessionLocal = sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False
    )
    
    # Create tables
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Create FastAPI app (same as conftest.py)
    app = FastAPI()
    
    # Include routers (same as conftest.py)
    app.include_router(api_router, prefix="/api/v1")
    app.include_router(monitoring_router, prefix="/monitoring")
    
    # Override database dependency (same as conftest.py)
    async def override_get_db():
        return TestSessionLocal()
    
    app.dependency_overrides[get_db_session] = override_get_db
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Using valid LDAP user
        login_data = {
            "username": "TLJ13119",
            "password": "Rmr16776.",
            "remember_me": False
        }
        
        print(f"Testing with conftest replica setup")
        print(f"Login data: {login_data}")
        
        response = await client.post("/api/v1/auth/login", json=login_data)
        
        print(f"Response status: {response.status_code}")
        print(f"Response content: {response.text}")
        print(f"Response headers: {dict(response.headers)}")
        
        if response.status_code == 422:
            try:
                error_detail = response.json()
                print(f"Validation errors: {error_detail}")
            except:
                print("Could not parse error response as JSON")
    
    # Cleanup
    await test_engine.dispose()

if __name__ == "__main__":
    asyncio.run(test_conftest_replica())