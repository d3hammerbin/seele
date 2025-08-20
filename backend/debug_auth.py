#!/usr/bin/env python3

import asyncio
from app.core.security import create_password_hash, verify_password
from app.database.session import get_db_session
from app.services.user import UserService
from app.models.user import User
from sqlalchemy import select

async def debug_auth():
    """Debug authentication issues"""
    print("=== Debug Authentication ===")
    
    # Test password hashing
    test_password = "testpassword"
    print(f"Original password: {test_password}")
    
    try:
        hashed = create_password_hash(test_password)
        print(f"Hashed password: {hashed}")
        
        # Test verification
        is_valid = verify_password(test_password, hashed)
        print(f"Password verification: {is_valid}")
        
    except Exception as e:
        print(f"Error with password hashing/verification: {e}")
        import traceback
        traceback.print_exc()
    
    # Test database connection and user lookup
    try:
        db_gen = get_db_session()
        db = await anext(db_gen)
        try:
            user_service = UserService(db)
            
            # Find any test user
            result = await db.execute(
                select(User).where(User.username.like('testuser_%'))
            )
            test_user = result.scalar_one_or_none()
            
            if test_user:
                print(f"\nFound test user: {test_user.username}")
                print(f"User email: {test_user.email}")
                print(f"User is_active: {test_user.is_active}")
                print(f"User hashed_password: {test_user.hashed_password[:50]}...")
                
                # Test authentication
                auth_result = await user_service.authenticate(test_user.username, test_password)
                print(f"Authentication result: {auth_result is not None}")
                
                if auth_result:
                    print(f"Authenticated user: {auth_result.username}")
                else:
                    print("Authentication failed")
                    
                    # Test password verification directly
                    direct_verify = verify_password(test_password, test_user.hashed_password)
                    print(f"Direct password verification: {direct_verify}")
            else:
                print("\nNo test user found")
        finally:
            await db.close()
                
    except Exception as e:
        print(f"Error with database operations: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(debug_auth())