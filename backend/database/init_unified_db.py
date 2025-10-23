#!/usr/bin/env python3
"""
Initialize the unified SQLite database with both chat history and LangGraph checkpointer tables.
This script sets up the database to support both chat storage and workflow state management.
"""

from backend.database.unified_sqlite_checkpointer import create_unified_checkpointer
import sys

def initialize_unified_database():
    """Initialize the unified database with all required tables"""
    print("Initializing unified SQLite database...")
    
    try:
        # Create the unified checkpointer
        unified_checkpointer = create_unified_checkpointer()
        
        # Initialize chat history tables
        chat_db = unified_checkpointer.get_chat_db()
        chat_db.connect()
        chat_db.create_tables()
        chat_db.create_user_table()
        print("✓ Chat history tables initialized")
        
        # Initialize checkpointer tables
        checkpointer = unified_checkpointer.get_checkpointer()
        print("✓ LangGraph checkpointer tables initialized")
        
        # Verify tables exist
        import sqlite3
        conn = chat_db.connection
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        
        print("\nDatabase tables created:")
        for table in sorted(tables):
            print(f"  - {table}")
            
        expected_tables = {'chat_history', 'users', 'schemas', 'lawfirm', 'checkpoints', 'writes'}
        if expected_tables.issubset(set(tables)):
            print("\n✅ All required tables created successfully!")
            print(f"Database location: {chat_db.db_path}")
        else:
            missing = expected_tables - set(tables)
            print(f"\n❌ Missing tables: {missing}")
            return False
            
        unified_checkpointer.close()
        return True
        
    except Exception as e:
        print(f"❌ Error initializing database: {e}")
        return False

if __name__ == "__main__":
    success = initialize_unified_database()
    sys.exit(0 if success else 1)
