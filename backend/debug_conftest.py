import asyncio
from httpx import AsyncClient
from fastapi import FastAPI
from pydantic import BaseModel
from app.routes import api_router
from app.routes.monitoring import router as monitoring_router
from app.database.session import get_db_session
from tests.conftest import TestSessionLocal

class LoginRequest(BaseModel):
    username: str
    password: str
    remember_me: bool = False

async def test_conftest_setup():
    # Recreate the exact same setup as conftest.py
    test_app = FastAPI(
        title="Seele Test App",
        description="Test version without middlewares",
        version="1.0.0"
    )
    
    # Include only the necessary routes
    test_app.include_router(api_router, prefix="/api/v1")
    test_app.include_router(monitoring_router, prefix="/api/v1", tags=["Monitoring"])
    
    # Create a simple test endpoint to verify request parsing
    @test_app.post("/test/login")
    async def test_login(request: LoginRequest):
        print(f"Received: username={request.username}, password={request.password}, remember_me={request.remember_me}")
        return {"status": "received", "username": request.username}
    
    async def override_get_db():
        async with TestSessionLocal() as session:
            yield session
    
    test_app.dependency_overrides[get_db_session] = override_get_db
    
    async with AsyncClient(app=test_app, base_url="http://test") as client:
        # Test our simple endpoint first
        login_data = {
            "username": "testuser",
            "password": "testpassword",
            "remember_me": False
        }
        
        print("Testing simple endpoint...")
        response = await client.post("/test/login", json=login_data)
        print(f"Simple endpoint - Status: {response.status_code}, Content: {response.text}")
        
        # Now test the actual auth endpoint
        print("\nTesting actual auth endpoint...")
        response = await client.post("/api/v1/auth/login", json=login_data)
        print(f"Auth endpoint - Status: {response.status_code}, Content: {response.text}")
        
        if response.status_code == 422:
            try:
                error_detail = response.json()
                print(f"Validation errors: {error_detail}")
            except:
                print("Could not parse error response as JSON")
    
    test_app.dependency_overrides.clear()

if __name__ == "__main__":
    asyncio.run(test_conftest_setup())