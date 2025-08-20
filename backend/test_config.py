#!/usr/bin/env python3

import os
from pathlib import Path

# Set working directory to backend
os.chdir(Path(__file__).parent)

print("Current working directory:", os.getcwd())
print("Looking for .env file...")

env_file = Path(".env")
if env_file.exists():
    print(f"Found .env file at: {env_file.absolute()}")
else:
    print("No .env file found")

print("\nTrying to load settings...")

try:
    from app.core.config import Settings
    print("Settings class imported successfully")
    
    # Try to create settings instance
    settings = Settings()
    print("Settings instance created successfully")
    print(f"DATABASE_USER: {settings.DATABASE_USER}")
    print(f"DATABASE_PASSWORD: {settings.DATABASE_PASSWORD}")
    print(f"DATABASE_HOST: {settings.DATABASE_HOST}")
    print(f"DATABASE_PORT: {settings.DATABASE_PORT}")
    print(f"DATABASE_NAME: {settings.DATABASE_NAME}")
    print(f"DATABASE_URL: {settings.DATABASE_URL}")
    print(f"REDIS_PASSWORD: {settings.REDIS_PASSWORD}")
    print(f"REDIS_HOST: {settings.REDIS_HOST}")
    print(f"REDIS_PORT: {settings.REDIS_PORT}")
    print(f"REDIS_DB: {settings.REDIS_DB}")
    print(f"REDIS_URL: {settings.REDIS_URL}")
    
except Exception as e:
    print(f"Error loading settings: {e}")
    import traceback
    traceback.print_exc()