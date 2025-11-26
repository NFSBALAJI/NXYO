"""
Database factory to create appropriate database instance based on configuration.
Supports both SQLite and PostgreSQL.
"""

import os
from backend.database.sqlite_db import SQLiteDB
from backend.database.postgres_db import PostgreSQLDB
from backend.core.config import DATABASE_CONFIG

def create_database():
    """
    Create a database instance based on configuration.
    
    Returns:
        SQLiteDB or PostgreSQLDB instance
    """
    use_postgres = DATABASE_CONFIG.get("use_postgres", False)
    
    if use_postgres:
        return PostgreSQLDB()
    else:
        return SQLiteDB()




