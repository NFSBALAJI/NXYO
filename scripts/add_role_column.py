#!/usr/bin/env python3
"""
Migration script to add role column to users table.
This will add a role column with default value 'user' for existing users.
"""
import sys
import os
import sqlite3

# Add the backend directory to the Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from backend.database.sqlite_db import SQLiteDB

def add_role_column():
    """Add role column to users table if it doesn't exist."""
    db = SQLiteDB()
    db.connect()
    
    try:
        # Check if role column already exists
        cursor = db.connection.execute("PRAGMA table_info(users)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'role' in columns:
            print("✓ Role column already exists")
            return True
            
        # Add role column with default value 'user'
        print("Adding role column to users table...")
        db.connection.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'user'")
        db.connection.commit()
        
        # Update existing users to have 'user' role by default
        db.connection.execute("UPDATE users SET role = 'user' WHERE role IS NULL")
        db.connection.commit()
        
        print("✓ Role column added successfully")
        
        # Verify the update
        cursor = db.connection.execute("SELECT username, role FROM users")
        users = cursor.fetchall()
        print("\nCurrent users and their roles:")
        for user in users:
            username = user[0] if isinstance(user, tuple) else user['username']
            role = user[1] if isinstance(user, tuple) else user['role']
            print(f"  - {username}: {role}")
            
        return True
        
    except Exception as e:
        print(f"❌ Error adding role column: {e}")
        return False
    finally:
        db.close()

if __name__ == "__main__":
    add_role_column()
