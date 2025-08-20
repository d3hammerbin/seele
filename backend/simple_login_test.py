from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.auth import router as auth_router
from app.schemas.auth import LoginRequest

# Create a simple FastAPI app without middlewares
app = FastAPI()
app.include_router(auth_router, prefix="/api/v1")

# Create test client
client = TestClient(app)

def test_simple_login():
    login_data = {
        "username": "testuser",
        "password": "testpassword",
        "remember_me": False
    }
    
    print(f"Sending login request with data: {login_data}")
    response = client.post("/api/v1/auth/login", json=login_data)
    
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
    test_simple_login()