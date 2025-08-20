import asyncio
import json
from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from httpx import AsyncClient

# Define the LoginRequest schema directly
class LoginRequest(BaseModel):
    username: str
    password: str
    remember_me: bool = False

# Create a minimal login endpoint
app = FastAPI()

@app.post("/login")
async def login(request: LoginRequest):
    print(f"Received login request: username={request.username}, password={request.password}, remember_me={request.remember_me}")
    
    # Simulate authentication failure (like LDAP not configured)
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={"detail": "Authentication failed"}
    )

async def test_isolated_login():
    async with AsyncClient(app=app, base_url="http://test") as client:
        login_data = {
            "username": "testuser",
            "password": "testpassword",
            "remember_me": False
        }
        
        print(f"Sending login request with data: {login_data}")
        response = await client.post("/login", json=login_data)
        
        print(f"Response status: {response.status_code}")
        print(f"Response content: {response.text}")
        print(f"Response headers: {dict(response.headers)}")
        
        if response.status_code == 422:
            try:
                error_detail = response.json()
                print(f"Validation errors: {error_detail}")
            except:
                print("Could not parse error response as JSON")
        
        return response.status_code

if __name__ == "__main__":
    status_code = asyncio.run(test_isolated_login())
    print(f"Final status code: {status_code}")