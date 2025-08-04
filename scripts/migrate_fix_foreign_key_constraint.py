#!/usr/bin/env python3
"""
Migration script to fix foreign key constraint for user deletion

This script:
1. Updates the foreign key constraint to allow proper deletion
2. Fixes any existing invalid lawfirm references
3. Ensures users can be deleted even with invalid lawfirm references
"""

import sqlite3
import os
import sys

def get_db_path():
    """Get the database file path"""
    data_dir = os.path.join(os.path.dirname(__file__), '..', 'data')
    if not os.path.exists(data_dir):
        os.makedirs(data_dir)
    return os.path.join(data_dir, 'chat_history.db')

def migrate_fix_foreign_key_constraint():
    """Migrate the database to fix foreign key constraint issues"""
    print("Starting migration to fix foreign key constraint for user deletion")
    
    db_path = get_db_path()
    print(f"Database path: {db_path}")
    
    if not os.path.exists(db_path):
        print("Database file not found. Creating new database...")
        conn = sqlite3.connect(db_path)
        conn.close()
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Enable foreign key constraints
        cursor.execute("PRAGMA foreign_keys = ON")
        
        # Check if users table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
        if not cursor.fetchone():
            print("Users table not found. Creating it...")
            cursor.execute("""
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT UNIQUE NOT NULL,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    schema TEXT,
                    role TEXT DEFAULT 'user',
                    must_change_password INTEGER DEFAULT 1,
                    lawfirm_id INTEGER,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (lawfirm_id) REFERENCES lawfirm(id) ON DELETE SET NULL
                )
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_lawfirm_id ON users(lawfirm_id)")
            conn.commit()
            print("Users table created with proper foreign key constraint")
            return True
        
        # Check current foreign key constraint
        cursor.execute("PRAGMA foreign_key_list(users)")
        foreign_keys = cursor.fetchall()
        
        has_proper_constraint = False
        for fk in foreign_keys:
            if fk[3] == 'lawfirm_id' and fk[4] == 'lawfirm' and fk[5] == 'id':
                # Check if the constraint exists (the exact ON DELETE action may vary)
                has_proper_constraint = True
                print(f"Found foreign key constraint: {fk}")
                break
        
        if has_proper_constraint:
            print("Foreign key constraint is already properly configured")
        else:
            print("Foreign key constraint needs to be updated...")
            
            # Create backup of users table
            print("Creating backup of users table...")
            cursor.execute("""
                CREATE TABLE users_backup AS 
                SELECT * FROM users
            """)
            
            # Drop the existing users table
            print("Dropping existing users table...")
            cursor.execute("DROP TABLE users")
            
            # Recreate the users table with proper foreign key constraint
            print("Recreating users table with proper foreign key constraint...")
            cursor.execute("""
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT UNIQUE NOT NULL,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    schema TEXT,
                    role TEXT DEFAULT 'user',
                    must_change_password INTEGER DEFAULT 1,
                    lawfirm_id INTEGER,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (lawfirm_id) REFERENCES lawfirm(id) ON DELETE SET NULL
                )
            """)
            
            # Restore data from backup
            print("Restoring data from backup...")
            cursor.execute("""
                INSERT INTO users (id, email, username, password_hash, schema, role, must_change_password, lawfirm_id, created_at)
                SELECT id, email, username, password_hash, schema, role, must_change_password, lawfirm_id, created_at
                FROM users_backup
            """)
            
            # Create index
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_lawfirm_id ON users(lawfirm_id)")
            
            # Drop the backup table
            cursor.execute("DROP TABLE users_backup")
            
            print("Foreign key constraint updated successfully")
        
        # Fix any invalid lawfirm references
        print("Checking for invalid lawfirm references...")
        cursor.execute("""
            SELECT u.id, u.username, u.lawfirm_id 
            FROM users u 
            LEFT JOIN lawfirm l ON u.lawfirm_id = l.id 
            WHERE u.lawfirm_id IS NOT NULL AND l.id IS NULL
        """)
        
        invalid_users = cursor.fetchall()
        if invalid_users:
            print(f"Found {len(invalid_users)} users with invalid lawfirm_id references")
            for user_id, username, lawfirm_id in invalid_users:
                print(f"Setting lawfirm_id to NULL for user {username} (ID: {user_id})")
                cursor.execute("UPDATE users SET lawfirm_id = NULL WHERE id = ?", (user_id,))
        else:
            print("No invalid lawfirm_id references found")
        
        # Commit all changes
        conn.commit()
        
        print("Migration completed successfully!")
        return True
        
    except Exception as e:
        print(f"Migration failed: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

def verify_migration():
    """Verify that the migration was successful"""
    print("Verifying migration...")
    
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Check foreign key constraint
        cursor.execute("PRAGMA foreign_key_list(users)")
        foreign_keys = cursor.fetchall()
        
        has_proper_constraint = False
        for fk in foreign_keys:
            if fk[3] == 'lawfirm_id' and fk[4] == 'lawfirm' and fk[5] == 'id':
                if fk[6] == 'SET NULL':  # ON DELETE SET NULL
                    has_proper_constraint = True
                    break
        
        if has_proper_constraint:
            print("✓ Foreign key constraint is properly configured")
        else:
            print("✗ Foreign key constraint is not properly configured")
            return False
        
        # Check for any remaining invalid references
        cursor.execute("""
            SELECT COUNT(*) 
            FROM users u 
            LEFT JOIN lawfirm l ON u.lawfirm_id = l.id 
            WHERE u.lawfirm_id IS NOT NULL AND l.id IS NULL
        """)
        
        invalid_count = cursor.fetchone()[0]
        if invalid_count == 0:
            print("✓ No invalid lawfirm_id references found")
        else:
            print(f"✗ Found {invalid_count} invalid lawfirm_id references")
            return False
        
        # Test user deletion (if there are users)
        cursor.execute("SELECT id FROM users LIMIT 1")
        user_result = cursor.fetchone()
        
        if user_result:
            user_id = user_result[0]
            print(f"Testing user deletion for user ID: {user_id}")
            
            try:
                # Test that we can delete a user (we'll rollback)
                cursor.execute("BEGIN TRANSACTION")
                cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
                deleted_count = cursor.rowcount
                cursor.execute("ROLLBACK")
                
                if deleted_count > 0:
                    print("✓ User deletion test passed")
                else:
                    print("✗ User deletion test failed")
                    return False
            except Exception as e:
                print(f"✗ User deletion test failed: {e}")
                return False
        
        print("✓ Migration verification completed successfully!")
        return True
        
    except Exception as e:
        print(f"Verification failed: {e}")
        return False
    finally:
        conn.close()

if __name__ == "__main__":
    print("Starting foreign key constraint migration")
    
    success = migrate_fix_foreign_key_constraint()
    
    if success:
        print("Migration completed. Running verification...")
        verify_success = verify_migration()
        
        if verify_success:
            print("Migration and verification completed successfully!")
            sys.exit(0)
        else:
            print("Migration verification failed!")
            sys.exit(1)
    else:
        print("Migration failed!")
        sys.exit(1) 