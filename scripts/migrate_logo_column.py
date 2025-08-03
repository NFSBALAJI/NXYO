#!/usr/bin/env python3
"""
Migration script to update lawfirm table from logo to logo_path column
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database.sqlite_db import SQLiteDB
from backend.logging.logging_config import get_component_logger

logger = get_component_logger("migrate_logo_column")

def migrate_logo_column():
    """Migrate the lawfirm table from logo to logo_path column"""
    
    db = SQLiteDB()
    try:
        db.connect()
        
        # Check if logo_path column already exists
        cursor = db.connection.execute("PRAGMA table_info(lawfirm)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'logo_path' in columns:
            logger.info("logo_path column already exists, no migration needed")
            return
        
        logger.info("Starting migration from logo to logo_path column")
        
        # Add logo_path column
        db.connection.execute("ALTER TABLE lawfirm ADD COLUMN logo_path TEXT")
        logger.info("Added logo_path column")
        
        # Copy data from logo to logo_path if logo column exists
        if 'logo' in columns:
            db.connection.execute("UPDATE lawfirm SET logo_path = logo WHERE logo IS NOT NULL")
            logger.info("Copied data from logo to logo_path column")
            
            # Drop the old logo column
            # SQLite doesn't support DROP COLUMN directly, so we need to recreate the table
            logger.info("Recreating table to remove old logo column")
            
            # Get current data
            cursor = db.connection.execute("SELECT id, name, logo_path, custom_rules, memories, pdf_design, schema, created_at, updated_at FROM lawfirm")
            lawfirms = cursor.fetchall()
            
            # Drop and recreate table
            db.connection.execute("DROP TABLE lawfirm")
            db.create_lawfirm_table()
            
            # Reinsert data
            for lawfirm in lawfirms:
                db.connection.execute("""
                    INSERT INTO lawfirm (id, name, logo_path, custom_rules, memories, pdf_design, schema, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, lawfirm)
            
            logger.info("Successfully recreated table with new schema")
        
        db.connection.commit()
        logger.info("Migration completed successfully")
        
    except Exception as e:
        logger.error(f"Error during migration: {str(e)}")
        db.connection.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    migrate_logo_column() 