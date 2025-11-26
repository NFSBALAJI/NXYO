#!/usr/bin/env python3
"""
Migration script to migrate data from SQLite to PostgreSQL.

This script:
1. Connects to the SQLite database (data/chat_history.db)
2. Connects to PostgreSQL (using environment variables)
3. Drops existing tables in PostgreSQL (allows safe re-runs)
4. Creates tables in PostgreSQL
5. Migrates all data from SQLite to PostgreSQL
6. Handles password_hash values correctly (bcrypt hashes are typically 60 chars, but we ensure they fit)

Note: This script is idempotent - it will drop and recreate tables each time it runs,
allowing you to re-run it safely in case of failures.

Usage:
    export DATABASE_URL=postgresql://user:password@host:port/dbname
    # OR set individual env vars: POSTGRES_HOST, POSTGRES_PORT, POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD
    python scripts/migrate_sqlite_to_postgres.py
"""

import os
import sys
from pathlib import Path

# Add the backend directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.database.sqlite_db import SQLiteDB
from backend.database.postgres_db import PostgreSQLDB
from backend.logging.logging_config import get_component_logger

logger = get_component_logger("migrate_sqlite_to_postgres")


def truncate_password_hash(password_hash: str, max_length: int = 72) -> str:
    """
    Truncate password hash if it's longer than max_length bytes.
    Bcrypt hashes are typically 60 characters, but we handle edge cases.
    
    Args:
        password_hash: The password hash string
        max_length: Maximum length in bytes (default 72 for bcrypt)
    
    Returns:
        Truncated password hash if needed
    """
    if not password_hash:
        return password_hash
    
    # Convert to bytes to check actual byte length
    password_hash_bytes = password_hash.encode('utf-8')
    if len(password_hash_bytes) > max_length:
        logger.warning(f"Password hash is {len(password_hash_bytes)} bytes, truncating to {max_length} bytes")
        # Truncate and decode back to string
        truncated_bytes = password_hash_bytes[:max_length]
        return truncated_bytes.decode('utf-8', errors='ignore')
    
    return password_hash


def drop_tables(postgres_db: PostgreSQLDB):
    """
    Drop all migration tables in PostgreSQL in reverse dependency order.
    This allows the script to be re-run safely.
    
    Args:
        postgres_db: PostgreSQL database connection
    """
    logger.info("Dropping existing tables in PostgreSQL (if they exist)...")
    
    # Drop tables in reverse dependency order to avoid foreign key constraint errors
    # Order: chat_history → users → lawfirm → schemas
    tables_to_drop = ['chat_history', 'users', 'lawfirm', 'schemas']
    
    for table_name in tables_to_drop:
        try:
            drop_sql = f"DROP TABLE IF EXISTS {table_name} CASCADE"
            postgres_db._execute_query(drop_sql)
            postgres_db.connection.commit()
            logger.info(f"✓ Dropped table {table_name} (if it existed)")
        except Exception as e:
            logger.warning(f"Could not drop table {table_name}: {e}")
            # Continue with other tables even if one fails
            postgres_db.connection.rollback()
    
    logger.info("✓ Finished dropping tables")


def migrate_table(sqlite_db: SQLiteDB, postgres_db: PostgreSQLDB, table_name: str, 
                  columns: list, id_column: str = 'id', handle_custom_rules: bool = False):
    """
    Migrate data from SQLite to PostgreSQL for a specific table.
    
    Args:
        sqlite_db: SQLite database connection
        postgres_db: PostgreSQL database connection
        table_name: Name of the table to migrate
        columns: List of column names to migrate
        id_column: Name of the ID column (for checking existing records and resetting sequences)
        handle_custom_rules: Whether to handle custom_rules as BYTEA (for lawfirm table)
    """
    logger.info(f"Migrating table: {table_name}")
    
    # Fetch data from SQLite
    select_sql = f"SELECT {', '.join(columns)} FROM {table_name}"
    try:
        sqlite_cursor = sqlite_db.connection.execute(select_sql)
        rows = sqlite_cursor.fetchall()
        
        if not rows:
            logger.info(f"No data to migrate for table {table_name}")
            return
        
        logger.info(f"Found {len(rows)} records to migrate from {table_name}")
        
        # Prepare insert statement
        placeholders = ', '.join(['%s'] * len(columns))
        insert_sql = f"INSERT INTO {table_name} ({', '.join(columns)}) VALUES ({placeholders})"
        
        # Migrate each row
        migrated_count = 0
        max_id = None
        for row in rows:
            try:
                # Convert row to tuple, handling special cases
                values = []
                for i, col in enumerate(columns):
                    # SQLite returns Row objects, convert to dict for easier access
                    if hasattr(row, 'keys'):
                        value = row[col]
                    elif isinstance(row, tuple):
                        value = row[i]
                    else:
                        value = row.get(col) if hasattr(row, 'get') else row[i]
                    
                    # Special handling for password_hash column
                    if col == 'password_hash' and value:
                        value = truncate_password_hash(str(value))
                    
                    # Special handling for custom_rules (BYTEA in PostgreSQL)
                    if handle_custom_rules and col == 'custom_rules' and value:
                        if isinstance(value, str):
                            value = value.encode('utf-8')
                        elif value is not None and not isinstance(value, bytes):
                            value = str(value).encode('utf-8')
                    
                    # Track max ID for sequence reset
                    if col == id_column and value is not None:
                        try:
                            id_val = int(value)
                            if max_id is None or id_val > max_id:
                                max_id = id_val
                        except (ValueError, TypeError):
                            pass
                    
                    values.append(value)
                
                cursor = postgres_db._execute_query(insert_sql, tuple(values))
                migrated_count += 1
            except Exception as e:
                logger.error(f"Error migrating row from {table_name}: {e}")
                # Log row data for debugging (but mask sensitive data)
                row_data = {}
                if hasattr(row, 'keys'):
                    for key in row.keys():
                        if key == 'password_hash':
                            row_data[key] = '***masked***'
                        else:
                            row_data[key] = row[key]
                else:
                    row_data = str(row)[:200]  # Truncate long rows
                logger.debug(f"Row data: {row_data}")
                raise
        
        # Reset sequence if we inserted with explicit IDs
        if max_id is not None and id_column == 'id':
            try:
                sequence_name = f"{table_name}_{id_column}_seq"
                reset_sql = f"SELECT setval('{sequence_name}', {max_id}, true)"
                postgres_db._execute_query(reset_sql)
                logger.debug(f"Reset sequence {sequence_name} to {max_id}")
            except Exception as e:
                logger.warning(f"Could not reset sequence for {table_name}: {e}")
        
        postgres_db.connection.commit()
        logger.info(f"Successfully migrated {migrated_count} records to {table_name}")
        
    except Exception as e:
        postgres_db.connection.rollback()
        logger.error(f"Error migrating table {table_name}: {e}")
        raise


def migrate_all_data():
    """Main migration function"""
    logger.info("Starting SQLite to PostgreSQL migration")
    
    # Connect to SQLite
    logger.info("Connecting to SQLite database...")
    sqlite_db = SQLiteDB()
    try:
        sqlite_db.connect()
        logger.info("✓ Connected to SQLite database")
    except Exception as e:
        logger.error(f"Failed to connect to SQLite: {e}")
        return False
    
    # Connect to PostgreSQL
    logger.info("Connecting to PostgreSQL database...")
    postgres_db = PostgreSQLDB()
    try:
        postgres_db.connect()
        logger.info("✓ Connected to PostgreSQL database")
    except Exception as e:
        logger.error(f"Failed to connect to PostgreSQL: {e}")
        logger.error("Make sure PostgreSQL is running and environment variables are set correctly")
        logger.error("Required env vars: DATABASE_URL or POSTGRES_HOST, POSTGRES_PORT, POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD")
        sqlite_db.close()
        return False
    
    try:
        # Drop existing tables first (allows re-running the script)
        logger.info("\n" + "="*60)
        drop_tables(postgres_db)
        
        # Create tables in PostgreSQL
        logger.info("\n" + "="*60)
        logger.info("Creating tables in PostgreSQL...")
        postgres_db.create_tables()
        logger.info("✓ Tables created in PostgreSQL")
        
        # Migrate tables in order (respecting foreign key dependencies)
        # 1. schemas (no dependencies)
        logger.info("\n" + "="*60)
        migrate_table(
            sqlite_db, postgres_db, 
            'schemas',
            ['id', 'schema_name', 'encrypted_password', 'description', 'created_at', 'updated_at']
        )
        
        # 2. lawfirm (depends on schemas)
        logger.info("\n" + "="*60)
        migrate_table(
            sqlite_db, postgres_db,
            'lawfirm',
            ['id', 'name', 'logo_path', 'custom_rules', 'memories', 'pdf_design', 'schema', 'schema_id', 'created_at', 'updated_at'],
            handle_custom_rules=True
        )
        
        # 3. users (depends on lawfirm)
        logger.info("\n" + "="*60)
        migrate_table(
            sqlite_db, postgres_db,
            'users',
            ['id', 'email', 'username', 'password_hash', 'schema', 'role', 'must_change_password', 'lawfirm_id', 'created_at']
        )
        
        # 4. chat_history (depends on users, but user_id is TEXT so no strict FK)
        logger.info("\n" + "="*60)
        migrate_table(
            sqlite_db, postgres_db,
            'chat_history',
            ['id', 'user_id', 'message', 'response', 'thread_id', 'timestamp', 'graph_data']
        )
        
        logger.info("\n" + "="*60)
        logger.info("✓ Migration completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False
    finally:
        sqlite_db.close()
        postgres_db.close()
        logger.info("Database connections closed")


if __name__ == "__main__":
    success = migrate_all_data()
    sys.exit(0 if success else 1)
