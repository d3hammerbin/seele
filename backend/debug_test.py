#!/usr/bin/env python3
import asyncio
import pytest
from httpx import AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_debug_login():
    """Debug test to see the actual error"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        login_data = {
            "username": "testuser",
            "password": "testpassword"
        }
        
        response = await client.post(
            "/api/v1/auth/login", 
            data=login_data, 
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        
        print(f"Status Code: {response.status_code}")
        print(f"Response Headers: {response.headers}")
        print(f"Response Text: {response.text}")
        
        if response.status_code != 200:
            print(f"Error Response: {response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text}")

if __name__ == "__main__":
    asyncio.run(test_debug_login())