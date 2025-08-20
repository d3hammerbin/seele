import asyncio
import httpx
from app.main import app
from httpx import AsyncClient

async def test_login():
    async with AsyncClient(app=app, base_url="http://test") as client:
        login_data = {
            "username": "testuser",
            "password": "testpassword",
            "remember_me": False
        }
        
        print(f"Sending login request with data: {login_data}")
        
        # Try with explicit headers
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        
        response = await client.post("/api/v1/auth/login", json=login_data, headers=headers)
        
        print(f"Response status: {response.status_code}")
        print(f"Response content: {response.text}")
        print(f"Response headers: {dict(response.headers)}")
        
        if response.status_code == 422:
            try:
                error_detail = response.json()
                print(f"Validation errors: {error_detail}")
            except:
                print("Could not parse error response as JSON")

if __name__ == "__main__":
    asyncio.run(test_login())