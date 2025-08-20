import asyncio
from httpx import AsyncClient
from fastapi import FastAPI
from app.routes import api_router
from app.database.session import get_db_session
from tests.conftest import TestSessionLocal

async def test_valid_ldap_user():
    """Test login with a valid LDAP user from ldap.txt"""
    # Create a minimal FastAPI app with the full api_router
    app = FastAPI()
    
    # Include the full API router like in main.py
    app.include_router(
        api_router,
        prefix="/api/v1"
    )
    
    # Override database dependency
    async def override_get_db():
        return TestSessionLocal()
    
    app.dependency_overrides[get_db_session] = override_get_db
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Using valid LDAP user from ldap.txt
        login_data = {
            "username": "TLJ13119",  # Super Administrator
            "password": "Rmr16776.",
            "remember_me": False
        }
        
        print(f"Testing login with valid LDAP user: {login_data['username']}")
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
        elif response.status_code == 200:
            try:
                success_data = response.json()
                print(f"Login successful! Token received: {success_data.get('access_token', 'N/A')[:50]}...")
            except:
                print("Could not parse success response as JSON")
        elif response.status_code == 401:
            print("Authentication failed - this is expected if LDAP server is not available")

if __name__ == "__main__":
    asyncio.run(test_valid_ldap_user())