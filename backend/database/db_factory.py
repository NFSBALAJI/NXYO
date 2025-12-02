"""
Database factory to create appropriate database instance based on configuration.
Supports both SQLite and PostgreSQL.
"""

import os
from backend.database.sqlite_db import SQLiteDB
from backend.database.postgres_db import PostgreSQLDB

def create_database():
    """
    Create a database instance based on configuration.
    
    Checks USE_POSTGRES environment variable at runtime (not import time)
    to ensure Docker environment variables are properly read.
    
    Returns:
        SQLiteDB or PostgreSQLDB instance
    """
    # Check env var directly at runtime, not from cached config
    use_postgres = os.getenv("USE_POSTGRES", "false").lower() == "true"
    
    if use_postgres:
        return PostgreSQLDB()
    else:
        return SQLiteDB()




