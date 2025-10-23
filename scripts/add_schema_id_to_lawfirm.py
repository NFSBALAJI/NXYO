#!/usr/bin/env python3
"""
Migration script to add schema_id column to lawfirm table
This script updates existing lawfirm tables to reference the schemas table.
"""

import sys
import sqlite3
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.database.sqlite_db import SQLiteDB

def add_schema_id_column():
    """Add schema_id column to lawfirm table if it doesn't exist"""
    print("Checking lawfirm table for schema_id column...")
    
    db = SQLiteDB()
    try:
        db.connect()
        
        # Check if schema_id column exists
        cursor = db.connection.cursor()
        cursor.execute("PRAGMA table_info(lawfirm)")
        columns = [row[1] for row in cursor.fetchall()]
        
        if 'schema_id' in columns:
            print("✓ schema_id column already exists in lawfirm table")
            return True
        
        print("Adding schema_id column to lawfirm table...")
        
        # Add the column
        cursor.execute("""
            ALTER TABLE lawfirm 
            ADD COLUMN schema_id INTEGER 
            REFERENCES schemas(id) ON DELETE SET NULL
        """)
        
        db.connection.commit()
        print("✅ Successfully added schema_id column to lawfirm table")
        return True
        
    except Exception as e:
        print(f"❌ Error adding schema_id column: {e}")
        return False
    finally:
        db.close()

if __name__ == "__main__":
    success = add_schema_id_column()
    sys.exit(0 if success else 1)

