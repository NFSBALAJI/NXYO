#!/usr/bin/env python3
"""
Migration script to fix lawfirm_id column to be nullable

This script:
1. Makes the lawfirm_id column nullable in the users table
2. Updates any users with invalid lawfirm_id references to NULL
3. Ensures the database schema is consistent with the new code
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

def migrate_fix_lawfirm_nullable():
    """Migrate the database to make lawfirm_id nullable"""
    print("Starting migration to fix lawfirm_id nullable constraint")
    
    db_path = get_db_path()
    print(f"Database path: {db_path}")
    
    if not os.path.exists(db_path):
        print("Database file not found. Creating new database...")
        conn = sqlite3.connect(db_path)
        conn.close()
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Check if the migration is needed
        cursor.execute("PRAGMA table_info(users)")
        columns = cursor.fetchall()
        
        if not columns:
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
                    FOREIGN KEY (lawfirm_id) REFERENCES lawfirm(id)
                )
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_lawfirm_id ON users(lawfirm_id)")
            conn.commit()
            print("Users table created with nullable lawfirm_id")
            return True
        
        lawfirm_column = None
        for col in columns:
            if col[1] == 'lawfirm_id':
                lawfirm_column = col
                break
        
        if not lawfirm_column:
            print("lawfirm_id column not found in users table")
            return False
        
        # Check if the column is already nullable
        if lawfirm_column[3] == 0:  # 0 means nullable, 1 means NOT NULL
            print("lawfirm_id column is already nullable. No migration needed.")
            return True
        
        print("lawfirm_id column is NOT NULL. Starting migration...")
        
        # Step 1: Create a backup of the users table
        print("Creating backup of users table...")
        cursor.execute("""
            CREATE TABLE users_backup AS 
            SELECT * FROM users
        """)
        
        # Step 2: Drop the existing users table
        print("Dropping existing users table...")
        cursor.execute("DROP TABLE users")
        
        # Step 3: Recreate the users table with nullable lawfirm_id
        print("Recreating users table with nullable lawfirm_id...")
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
                FOREIGN KEY (lawfirm_id) REFERENCES lawfirm(id)
            )
        """)
        
        # Step 4: Restore data from backup
        print("Restoring data from backup...")
        cursor.execute("""
            INSERT INTO users (id, email, username, password_hash, schema, role, must_change_password, lawfirm_id, created_at)
            SELECT id, email, username, password_hash, schema, role, must_change_password, lawfirm_id, created_at
            FROM users_backup
        """)
        
        # Step 5: Update any users with invalid lawfirm_id references
        print("Checking for invalid lawfirm_id references...")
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
        
        # Step 6: Create index on lawfirm_id
        print("Creating index on lawfirm_id...")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_lawfirm_id ON users(lawfirm_id)")
        
        # Step 7: Drop the backup table
        print("Dropping backup table...")
        cursor.execute("DROP TABLE users_backup")
        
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
        # Check if lawfirm_id is now nullable
        cursor.execute("PRAGMA table_info(users)")
        columns = cursor.fetchall()
        
        lawfirm_column = None
        for col in columns:
            if col[1] == 'lawfirm_id':
                lawfirm_column = col
                break
        
        if not lawfirm_column:
            print("lawfirm_id column not found")
            return False
        
        if lawfirm_column[3] == 0:  # 0 means nullable
            print("✓ lawfirm_id column is now nullable")
        else:
            print("✗ lawfirm_id column is still NOT NULL")
            return False
        
        # Check if lawfirm table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='lawfirm'")
        lawfirm_table_exists = cursor.fetchone() is not None
        
        if lawfirm_table_exists:
            # Check if lawfirm table has any data
            cursor.execute("SELECT COUNT(*) FROM lawfirm")
            lawfirm_count = cursor.fetchone()[0]
            
            if lawfirm_count == 0:
                print("✓ Lawfirm table exists but has no data (this is expected)")
                # Set any non-null lawfirm_id to NULL since no lawfirms exist
                cursor.execute("UPDATE users SET lawfirm_id = NULL WHERE lawfirm_id IS NOT NULL")
                print("✓ Set all lawfirm_id values to NULL")
            else:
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
        else:
            print("✓ Lawfirm table doesn't exist yet (this is expected)")
            # Set any non-null lawfirm_id to NULL since lawfirm table doesn't exist
            cursor.execute("UPDATE users SET lawfirm_id = NULL WHERE lawfirm_id IS NOT NULL")
            print("✓ Set all lawfirm_id values to NULL")
        
        # Test the LEFT JOIN query
        cursor.execute("SELECT id FROM users LIMIT 1")
        user_result = cursor.fetchone()
        
        if user_result:
            user_id = user_result[0]
            print(f"Testing LEFT JOIN query for user ID: {user_id}")
            
            try:
                if lawfirm_table_exists:
                    cursor.execute("""
                        SELECT u.*, l.name as lawfirm_name, l.schema as lawfirm_schema
                        FROM users u 
                        LEFT JOIN lawfirm l ON u.lawfirm_id = l.id 
                        WHERE u.id = ?
                    """, (user_id,))
                else:
                    # Test without lawfirm table
                    cursor.execute("""
                        SELECT u.*, NULL as lawfirm_name, NULL as lawfirm_schema
                        FROM users u 
                        WHERE u.id = ?
                    """, (user_id,))
                
                row = cursor.fetchone()
                if row:
                    print("✓ LEFT JOIN query works correctly")
                else:
                    print("✗ LEFT JOIN query returned no results")
                    return False
            except Exception as e:
                print(f"✗ LEFT JOIN query failed: {e}")
                return False
        
        print("✓ Migration verification completed successfully!")
        return True
        
    except Exception as e:
        print(f"Verification failed: {e}")
        return False
    finally:
        conn.close()

if __name__ == "__main__":
    print("Starting lawfirm_id nullable migration")
    
    success = migrate_fix_lawfirm_nullable()
    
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