#!/usr/bin/env python3
"""
Script to create chat history table in SQLite database.
This script can be run standalone to set up the chat history infrastructure.

Usage:
    python scripts/create_chat_history_table.py [--sample-data] [--db-path <path>]

Options:
    --sample-data    Insert sample chat data for testing
    --db-path        Specify custom database path (default: data/chat_history.db)
    --help           Show this help message
"""

import sqlite3
import os
import sys
from pathlib import Path
from datetime import datetime
import argparse

# Add the project root to the Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def get_default_db_path():
    """Get the default database path"""
    data_dir = project_root / "data"
    data_dir.mkdir(exist_ok=True)
    return data_dir / "chat_history.db"

def create_chat_history_table(db_path: Path, verbose: bool = True):
    """
    Create the chat history table and related indexes
    
    Args:
        db_path: Path to the SQLite database file
        verbose: Whether to print detailed information
    """
    if verbose:
        print(f"Creating chat history table in: {db_path}")
    
    try:
        # Connect to SQLite database
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Create chat_history table
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            message TEXT NOT NULL,
            response TEXT NOT NULL,
            thread_id TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            
            -- Additional fields for enhanced functionality
            message_type TEXT DEFAULT 'user_message',  -- 'user_message', 'clarification', 'system'
            status TEXT DEFAULT 'completed',           -- 'pending', 'completed', 'error'
            metadata TEXT,                             -- JSON string for additional data
            token_usage INTEGER DEFAULT 0,             -- Track token usage per message
            response_time_ms INTEGER DEFAULT 0,        -- Track response time in milliseconds
            graph_data TEXT                            -- JSON string for chart/graph data
        );
        """
        
        cursor.execute(create_table_sql)
        
        # Create indexes for better performance
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_chat_history_user_id ON chat_history(user_id);",
            "CREATE INDEX IF NOT EXISTS idx_chat_history_thread_id ON chat_history(thread_id);",
            "CREATE INDEX IF NOT EXISTS idx_chat_history_timestamp ON chat_history(timestamp);",
            "CREATE INDEX IF NOT EXISTS idx_chat_history_user_thread ON chat_history(user_id, thread_id);",
            "CREATE INDEX IF NOT EXISTS idx_chat_history_status ON chat_history(status);"
        ]
        
        for index_sql in indexes:
            cursor.execute(index_sql)
        
        # Create users table if it doesn't exist (for foreign key relationships)
        create_users_table_sql = """
        CREATE TABLE IF NOT EXISTS users (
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
        );
        """
        
        cursor.execute(create_users_table_sql)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_lawfirm_id ON users(lawfirm_id);")
        
        # Create lawfirm table if it doesn't exist
        create_lawfirm_table_sql = """
        CREATE TABLE IF NOT EXISTS lawfirm (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            logo_path TEXT,
            custom_rules BLOB,
            memories TEXT,
            pdf_design TEXT,
            schema TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        cursor.execute(create_lawfirm_table_sql)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_lawfirm_name ON lawfirm(name);")
        
        conn.commit()
        
        if verbose:
            print("✅ Chat history table created successfully")
            print("✅ Users table created successfully")
            print("✅ Lawfirm table created successfully")
            print("✅ All indexes created successfully")
        
        # Verify table creation
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        
        if verbose:
            print(f"\nTables in database:")
            for table in sorted(tables):
                print(f"  - {table}")
        
        return conn
        
    except sqlite3.Error as e:
        print(f"❌ Error creating chat history table: {e}")
        raise

def insert_sample_data(conn: sqlite3.Connection, verbose: bool = True):
    """Insert sample chat data for testing"""
    if verbose:
        print("\nInserting sample data...")
    
    cursor = conn.cursor()
    
    sample_data = [
        {
            'user_id': 'demo-user',
            'message': 'Hello, can you help me with legal research?',
            'response': 'Of course! I\'d be happy to help you with legal research. What specific topic or question do you need assistance with?',
            'thread_id': 'thread-001',
            'message_type': 'user_message',
            'status': 'completed',
            'token_usage': 150,
            'response_time_ms': 1250
        },
        {
            'user_id': 'demo-user',
            'message': 'I need information about contract law',
            'response': 'Contract law is a broad area. Here are some key concepts:\n\n1. **Formation**: Offer, acceptance, consideration\n2. **Validity**: Capacity, legality, mutual assent\n3. **Performance**: Conditions, warranties, breach\n4. **Remedies**: Damages, specific performance, rescission\n\nWhat specific aspect of contract law are you interested in?',
            'thread_id': 'thread-001',
            'message_type': 'user_message',
            'status': 'completed',
            'token_usage': 320,
            'response_time_ms': 2100
        },
        {
            'user_id': 'test-user',
            'message': 'What are the requirements for a valid will?',
            'response': 'A valid will typically requires:\n\n1. **Testamentary capacity**: The testator must be of sound mind\n2. **Written document**: Most jurisdictions require written wills\n3. **Signature**: The testator must sign the will\n4. **Witnesses**: Usually requires 2-3 witnesses depending on jurisdiction\n5. **Intent**: Clear intention to dispose of property upon death\n\nSpecific requirements may vary by jurisdiction. Would you like information about a particular state or country?',
            'thread_id': 'thread-002',
            'message_type': 'user_message',
            'status': 'completed',
            'token_usage': 280,
            'response_time_ms': 1800
        }
    ]
    
    insert_sql = """
    INSERT INTO chat_history 
    (user_id, message, response, thread_id, message_type, status, token_usage, response_time_ms)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """
    
    for data in sample_data:
        cursor.execute(insert_sql, (
            data['user_id'],
            data['message'],
            data['response'],
            data['thread_id'],
            data['message_type'],
            data['status'],
            data['token_usage'],
            data['response_time_ms']
        ))
    
    conn.commit()
    
    if verbose:
        print(f"✅ Inserted {len(sample_data)} sample chat entries")

def verify_table_structure(conn: sqlite3.Connection, verbose: bool = True):
    """Verify the table structure and show column information"""
    if verbose:
        print("\nVerifying table structure...")
    
    cursor = conn.cursor()
    
    # Get table info
    cursor.execute("PRAGMA table_info(chat_history)")
    columns = cursor.fetchall()
    
    if verbose:
        print("\nChat history table columns:")
        for col in columns:
            print(f"  - {col[1]} ({col[2]})" + (" - PRIMARY KEY" if col[5] else "") + (" - NOT NULL" if col[3] else ""))
    
    # Get index info
    cursor.execute("PRAGMA index_list(chat_history)")
    indexes = cursor.fetchall()
    
    if verbose and indexes:
        print(f"\nIndexes on chat_history table:")
        for idx in indexes:
            cursor.execute(f"PRAGMA index_info({idx[1]})")
            idx_columns = cursor.fetchall()
            col_names = [col[2] for col in idx_columns]
            print(f"  - {idx[1]}: {', '.join(col_names)}")
    
    # Show record count
    cursor.execute("SELECT COUNT(*) FROM chat_history")
    count = cursor.fetchone()[0]
    
    if verbose:
        print(f"\nTotal records in chat_history: {count}")
    
    return True

def main():
    """Main function to handle command line arguments and execute the script"""
    parser = argparse.ArgumentParser(
        description="Create chat history table in SQLite database",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    parser.add_argument(
        '--sample-data',
        action='store_true',
        help='Insert sample chat data for testing'
    )
    
    parser.add_argument(
        '--db-path',
        type=str,
        help='Specify custom database path (default: data/chat_history.db)'
    )
    
    parser.add_argument(
        '--quiet',
        action='store_true',
        help='Suppress verbose output'
    )
    
    args = parser.parse_args()
    
    # Determine database path
    if args.db_path:
        db_path = Path(args.db_path)
    else:
        db_path = get_default_db_path()
    
    verbose = not args.quiet
    
    try:
        # Create the table
        conn = create_chat_history_table(db_path, verbose)
        
        # Insert sample data if requested
        if args.sample_data:
            insert_sample_data(conn, verbose)
        
        # Verify table structure
        verify_table_structure(conn, verbose)
        
        conn.close()
        
        if verbose:
            print(f"\n🎉 Chat history database setup completed successfully!")
            print(f"Database location: {db_path}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
