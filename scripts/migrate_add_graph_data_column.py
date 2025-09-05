#!/usr/bin/env python3
"""
Migration script to add graph_data column to existing chat_history tables.
This script will safely add the graph_data column to both the main database
and any existing unified databases.
"""

import sqlite3
import os
import sys
from pathlib import Path

def get_default_db_paths():
    """Get the default database paths"""
    # Get the project root directory (assuming script is in scripts/ folder)
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    data_dir = project_root / "data"
    
    return [
        data_dir / "chat_history.db",  # Main chat history database
        data_dir / "nyxo.db"           # Unified database (if exists)
    ]

def add_graph_data_column(db_path: Path, verbose: bool = True):
    """
    Add graph_data column to chat_history table in the specified database
    
    Args:
        db_path: Path to the SQLite database file
        verbose: Whether to print detailed information
    """
    if not db_path.exists():
        if verbose:
            print(f"Database does not exist: {db_path}")
        return False
    
    if verbose:
        print(f"Adding graph_data column to: {db_path}")
    
    try:
        # Connect to SQLite database
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Check if chat_history table exists
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='chat_history'
        """)
        
        if not cursor.fetchone():
            if verbose:
                print(f"  No chat_history table found in {db_path}")
            conn.close()
            return False
        
        # Check if graph_data column already exists
        cursor.execute("PRAGMA table_info(chat_history)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'graph_data' in columns:
            if verbose:
                print(f"  graph_data column already exists in {db_path}")
            conn.close()
            return True
        
        # Add the graph_data column
        alter_sql = """
        ALTER TABLE chat_history 
        ADD COLUMN graph_data TEXT
        """
        
        cursor.execute(alter_sql)
        conn.commit()
        
        if verbose:
            print(f"  ✅ Successfully added graph_data column to {db_path}")
        
        conn.close()
        return True
        
    except sqlite3.Error as e:
        if verbose:
            print(f"  ❌ Error adding graph_data column to {db_path}: {str(e)}")
        return False
    except Exception as e:
        if verbose:
            print(f"  ❌ Unexpected error with {db_path}: {str(e)}")
        return False

def main():
    """Main migration function"""
    print("🔄 Starting migration: Adding graph_data column to chat_history tables")
    print("=" * 60)
    
    # Get default database paths
    db_paths = get_default_db_paths()
    
    # Check if custom database path was provided
    if len(sys.argv) > 1:
        custom_path = Path(sys.argv[1])
        db_paths = [custom_path]
        print(f"Using custom database path: {custom_path}")
    
    success_count = 0
    total_count = len(db_paths)
    
    for db_path in db_paths:
        if add_graph_data_column(db_path):
            success_count += 1
    
    print("=" * 60)
    print(f"Migration completed: {success_count}/{total_count} databases updated successfully")
    
    if success_count == total_count:
        print("✅ All migrations completed successfully!")
        return 0
    else:
        print("⚠️  Some migrations failed. Check the output above for details.")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
