#!/usr/bin/env python3
"""
Script to delete existing users and recreate them with proper roles and schemas.
"""
import sys
import os

# Add the backend directory to the Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from backend.database.sqlite_db import SQLiteDB
from passlib.hash import bcrypt

def recreate_users():
    """Delete existing users and recreate them with proper roles and schemas."""
    db = SQLiteDB()
    db.connect()
    
    try:
        # First, delete all existing users
        print("Deleting existing users...")
        delete_sql = "DELETE FROM users"
        with db.connection:
            db.connection.execute(delete_sql)
        print("✓ All existing users deleted")
        
        # Now create users with proper roles and schemas
        print("\nCreating users with proper roles and schemas...")
        
        # Create admin user with Almazanlaw_AI schema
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
        
        # Create regular user with AI_DEMO schema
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
        
        # Create test admin user with Almazanlaw_AI schema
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
        
        # Create another test user with AI_DEMO schema
        print("Creating another test user...")
        test_user_password_hash = bcrypt.hash("testuser123")
        db.add_user(
            email="testuser@nyxo.ai",
            username="testuser",
            password_hash=test_user_password_hash, 
            schema="AI_DEMO",  # Test user gets AI_DEMO schema
            role="user"
        )
        print("✓ Test user created: testuser/testuser123 (schema: AI_DEMO, role: user)")
        
    except Exception as e:
        print(f"❌ Error recreating users: {e}")
        return False
    finally:
        db.close()
    
    print("\n✅ Users successfully recreated with proper roles and schemas!")
    print("\nAvailable users:")
    print("- admin/admin123 (schema: Almazanlaw_AI, role: admin)")
    print("- testadmin/testadmin123 (schema: Almazanlaw_AI, role: admin)")
    print("- user/user123 (schema: AI_DEMO, role: user)")
    print("- testuser/testuser123 (schema: AI_DEMO, role: user)")
    return True

if __name__ == "__main__":
    recreate_users()
