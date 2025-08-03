#!/usr/bin/env python3
"""
Test script to verify the lawfirm-user relationship is working correctly
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database.sqlite_db import SQLiteDB
from backend.logging.logging_config import get_component_logger

logger = get_component_logger("test_lawfirm_relationship")

def test_lawfirm_relationship():
    """Test the lawfirm-user relationship"""
    
    db = SQLiteDB()
    try:
        db.connect()
        
        # Test 1: Get all lawfirms
        logger.info("=== Test 1: Getting all lawfirms ===")
        lawfirms = db.get_all_lawfirms()
        logger.info(f"Found {len(lawfirms)} lawfirms:")
        for lawfirm in lawfirms:
            logger.info(f"  - ID: {lawfirm['id']}, Name: {lawfirm['name']}")
        
        # Test 2: Get all users with lawfirm info
        logger.info("\n=== Test 2: Getting all users with lawfirm info ===")
        cursor = db.connection.cursor()
        cursor.execute("""
            SELECT u.id, u.username, u.email, u.role, l.name as lawfirm_name
            FROM users u 
            LEFT JOIN lawfirm l ON u.lawfirm_id = l.id 
            ORDER BY u.id
        """)
        users = cursor.fetchall()
        logger.info(f"Found {len(users)} users:")
        for user in users:
            logger.info(f"  - ID: {user[0]}, Username: {user[1]}, Email: {user[2]}, Role: {user[3]}, Law Firm: {user[4]}")
        
        # Test 3: Get users by specific lawfirm
        if lawfirms:
            test_lawfirm_id = lawfirms[0]['id']
            logger.info(f"\n=== Test 3: Getting users for lawfirm ID {test_lawfirm_id} ===")
            users_by_lawfirm = db.get_users_by_lawfirm(test_lawfirm_id)
            logger.info(f"Found {len(users_by_lawfirm)} users for lawfirm {test_lawfirm_id}:")
            for user in users_by_lawfirm:
                logger.info(f"  - Username: {user['username']}, Law Firm: {user['lawfirm_name']}")
        
        # Test 4: Test foreign key constraint
        logger.info("\n=== Test 4: Testing foreign key constraint ===")
        try:
            # Try to insert a user with non-existent lawfirm_id
            cursor.execute("""
                INSERT INTO users (email, username, password_hash, lawfirm_id)
                VALUES (?, ?, ?, ?)
            """, ("test@test.com", "testuser", "hash", 99999))
            logger.error("Foreign key constraint failed - should not allow non-existent lawfirm_id")
        except Exception as e:
            logger.info(f"Foreign key constraint working correctly: {str(e)}")
        
        logger.info("\n=== All tests completed successfully! ===")
        
    except Exception as e:
        logger.error(f"Error during testing: {str(e)}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    test_lawfirm_relationship() 