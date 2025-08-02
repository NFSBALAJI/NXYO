#!/usr/bin/env python3
"""
Migration script to add schema column to existing users table.
"""
import sys
import os
import sqlite3

# Add the backend directory to the Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from backend.database.sqlite_db import SQLiteDB

def migrate_add_schema_column():
    """Add schema column to existing users table."""
    db = SQLiteDB()
    db.connect()
    
    try:
        # Check if schema column already exists
        cursor = db.connection.execute("PRAGMA table_info(users)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'schema' not in columns:
            print("Adding 'schema' column to users table...")
            db.connection.execute("ALTER TABLE users ADD COLUMN schema TEXT")
            print("✓ Schema column added successfully!")
        else:
            print("✓ Schema column already exists!")
            
    except Exception as e:
        print(f"❌ Error during migration: {e}")
        return False
    finally:
        db.close()
    
    return True

if __name__ == "__main__":
    print("Running database migration to add schema column...")
    if migrate_add_schema_column():
        print("Migration completed successfully!")
    else:
        print("Migration failed!")
