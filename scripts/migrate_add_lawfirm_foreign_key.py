#!/usr/bin/env python3
"""
Migration script to add lawfirm_id foreign key to users table

This script:
1. Adds a lawfirm_id column to the users table
2. Creates a foreign key constraint to the lawfirm table
3. Updates existing users to have a default lawfirm association
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database.sqlite_db import SQLiteDB
from backend.logging.logging_config import get_component_logger

logger = get_component_logger("migrate_lawfirm_foreign_key")

def migrate_add_lawfirm_foreign_key():
    """Add lawfirm_id foreign key to users table"""
    
    db = SQLiteDB()
    try:
        db.connect()
        
        # Check if lawfirm_id column already exists
        cursor = db.connection.cursor()
        cursor.execute("PRAGMA table_info(users)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'lawfirm_id' in columns:
            logger.info("lawfirm_id column already exists in users table")
            return
        
        logger.info("Adding lawfirm_id column to users table")
        
        # Add lawfirm_id column
        cursor.execute("ALTER TABLE users ADD COLUMN lawfirm_id INTEGER")
        
        # Create a default lawfirm if none exists
        cursor.execute("SELECT COUNT(*) FROM lawfirm")
        lawfirm_count = cursor.fetchone()[0]
        
        if lawfirm_count == 0:
            logger.info("No lawfirms exist, creating default lawfirm")
            cursor.execute("""
                INSERT INTO lawfirm (name, schema, created_at, updated_at)
                VALUES (?, ?, datetime('now'), datetime('now'))
            """, ("Default Law Firm", "default_schema"))
            default_lawfirm_id = cursor.lastrowid
            logger.info(f"Created default lawfirm with ID: {default_lawfirm_id}")
        else:
            # Get the first lawfirm as default
            cursor.execute("SELECT id FROM lawfirm ORDER BY id LIMIT 1")
            default_lawfirm_id = cursor.fetchone()[0]
            logger.info(f"Using existing lawfirm with ID: {default_lawfirm_id} as default")
        
        # Update all existing users to have the default lawfirm
        cursor.execute("UPDATE users SET lawfirm_id = ? WHERE lawfirm_id IS NULL", (default_lawfirm_id,))
        updated_users = cursor.rowcount
        logger.info(f"Updated {updated_users} users with default lawfirm_id")
        
        # Make lawfirm_id NOT NULL after setting default values
        cursor.execute("""
            CREATE TABLE users_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                schema TEXT,
                role TEXT DEFAULT 'user',
                must_change_password INTEGER DEFAULT 1,
                lawfirm_id INTEGER NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (lawfirm_id) REFERENCES lawfirm(id)
            )
        """)
        
        # Copy data from old table to new table
        cursor.execute("""
            INSERT INTO users_new 
            SELECT id, email, username, password_hash, schema, role, must_change_password, lawfirm_id, created_at
            FROM users
        """)
        
        # Drop old table and rename new table
        cursor.execute("DROP TABLE users")
        cursor.execute("ALTER TABLE users_new RENAME TO users")
        
        # Create index on lawfirm_id for better performance
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_lawfirm_id ON users(lawfirm_id)")
        
        db.connection.commit()
        logger.info("Successfully migrated users table with lawfirm foreign key")
        
    except Exception as e:
        logger.error(f"Error during migration: {str(e)}")
        db.connection.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    migrate_add_lawfirm_foreign_key() 