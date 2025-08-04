#!/usr/bin/env python3
"""
Script to create the lawfirm table in the database
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database.sqlite_db import SQLiteDB
from backend.logging.logging_config import get_component_logger

logger = get_component_logger("create_lawfirm_table")

def create_lawfirm_table():
    """Create the lawfirm table in the database"""
    
    db = SQLiteDB()
    try:
        # Connect to database
        db.connect()
        logger.info("Connected to database successfully")
        
        # Create the lawfirm table
        db.create_lawfirm_table()
        logger.info("Lawfirm table created successfully")
        
        # Verify the table was created
        cursor = db.connection.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='lawfirm'")
        result = cursor.fetchone()
        
        if result:
            logger.info("✓ Lawfirm table exists in database")
            
            # Show table structure
            cursor.execute("PRAGMA table_info(lawfirm)")
            columns = cursor.fetchall()
            logger.info("Table structure:")
            for col in columns:
                logger.info(f"  - {col[1]} ({col[2]})")
        else:
            logger.error("✗ Lawfirm table was not created")
            return False
            
    except Exception as e:
        logger.error(f"Error creating lawfirm table: {str(e)}")
        return False
    finally:
        db.close()
        logger.info("Database connection closed")
    
    return True

if __name__ == "__main__":
    print("Creating lawfirm table...")
    success = create_lawfirm_table()
    
    if success:
        print("✓ Lawfirm table created successfully!")
    else:
        print("✗ Failed to create lawfirm table")
        sys.exit(1) 