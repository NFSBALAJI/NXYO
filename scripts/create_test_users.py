#!/usr/bin/env python3
"""
Script to create test admin users for the Nyxo Backend API.
Run this before testing authentication.
"""
import sys
import os

# Add the backend directory to the Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from backend.database.sqlite_db import SQLiteDB
from passlib.hash import bcrypt

def create_test_users():
    """Create test users for authentication testing."""
    db = SQLiteDB()
    db.connect()
    db.create_user_table()
    
    try:
        # Create admin user
        print("Creating admin user...")
        admin_password_hash = bcrypt.hash("admin123")
        db.add_user(
            email="admin@nyxo.ai",
            username="admin", 
            password_hash=admin_password_hash,
            schema="Almazanlaw_AI",  # Admin gets Almazanlaw_AI schema
            role="admin"
        )
        print("✓ Admin user created: admin/admin123 (schema: Almazanlaw_AI, role: admin)")
        
        # Create regular user  
        print("Creating regular user...")
        user_password_hash = bcrypt.hash("user123")
        db.add_user(
            email="user@nyxo.ai",
            username="user",
            password_hash=user_password_hash, 
            schema="AI_DEMO",  # Regular user gets AI_DEMO schema
            role="user"
        )
        print("✓ Regular user created: user/user123 (schema: AI_DEMO, role: user)")
        
        # Create another admin for testing
        print("Creating test admin user...")
        test_admin_password_hash = bcrypt.hash("testadmin123")
        db.add_user(
            email="testadmin@nyxo.ai",
            username="testadmin",
            password_hash=test_admin_password_hash, 
            schema="Almazanlaw_AI",  # Test admin also gets Almazanlaw_AI schema
            role="admin"
        )
        print("✓ Test admin user created: testadmin/testadmin123 (schema: Almazanlaw_AI, role: admin)")
        
        
    except Exception as e:
        if "already exists" in str(e):
            print("⚠️  Users already exist, skipping creation")
        else:
            print(f"❌ Error creating users: {e}")
            return False
    finally:
        db.close()
    
    print("\nTest users ready for authentication testing!")
    return True

if __name__ == "__main__":
    create_test_users()
