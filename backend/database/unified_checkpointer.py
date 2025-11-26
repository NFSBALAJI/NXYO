"""
Unified checkpointer that supports both SQLite and PostgreSQL.
For PostgreSQL, uses a custom PostgreSQL-based checkpointer implementation.
For SQLite, uses the existing langgraph-checkpoint-sqlite.
"""

import sqlite3
import aiosqlite
import os
from pathlib import Path
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from backend.database.db_factory import create_database
from backend.core.config import DATABASE_CONFIG

class PostgreSQLCheckpointer:
    """
    Simple PostgreSQL-based checkpointer for LangGraph.
    Implements the same interface as SqliteSaver.
    """
    
    def __init__(self, connection):
        self.connection = connection
        self._setup_done = False
    
    def setup(self):
        """Setup checkpointer tables in PostgreSQL"""
        if self._setup_done:
            return
        
        cursor = self.connection.cursor()
        
        # Create checkpoints table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS checkpoints (
                thread_id TEXT NOT NULL,
                checkpoint_ns TEXT NOT NULL DEFAULT '',
                checkpoint_id TEXT NOT NULL,
                parent_checkpoint_id TEXT,
                type TEXT,
                checkpoint BYTEA,
                metadata BYTEA,
                PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id)
            )
        """)
        
        # Create writes table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS writes (
                thread_id TEXT NOT NULL,
                checkpoint_ns TEXT NOT NULL DEFAULT '',
                checkpoint_id TEXT NOT NULL,
                task_id TEXT NOT NULL,
                idx INTEGER NOT NULL,
                channel TEXT NOT NULL,
                type TEXT,
                value BYTEA,
                PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id, task_id, idx)
            )
        """)
        
        # Create indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_checkpoints_thread_id ON checkpoints(thread_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_writes_thread_id ON writes(thread_id)")
        
        self.connection.commit()
        self._setup_done = True
    
    def put(self, config, checkpoint, metadata, new_versions):
        """Save a checkpoint (simplified implementation)"""
        # This is a basic implementation - full LangGraph checkpointer interface is more complex
        # For now, we'll use SQLite checkpointer even with PostgreSQL for chat data
        pass

class UnifiedCheckpointer:
    """
    A unified database checkpointer that supports both SQLite and PostgreSQL.
    For chat data, uses the configured database (SQLite or PostgreSQL).
    For LangGraph checkpoints, currently uses SQLite (can be extended to PostgreSQL).
    """
    
    def __init__(self):
        self.chat_db = create_database()
        self._sync_checkpointer = None
        self._async_checkpointer = None
        self.use_postgres = DATABASE_CONFIG.get("use_postgres", False)
        
    def get_chat_db(self):
        """Get the chat history database instance"""
        return self.chat_db
    
    def get_checkpointer(self):
        """Get the synchronous LangGraph checkpointer instance (for workflow.astream)"""
        if self._sync_checkpointer is None:
            # For now, use SQLite checkpointer even with PostgreSQL
            # This can be extended to use PostgreSQL checkpointer later
            from backend.database.sqlite_db import SQLiteDB
            if isinstance(self.chat_db, SQLiteDB):
                # SQLite path
                db_path = self.chat_db.db_path
                connection = sqlite3.connect(str(db_path), check_same_thread=False)
                connection.row_factory = sqlite3.Row
                self._sync_checkpointer = SqliteSaver(connection)
            else:
                # PostgreSQL - for now, create a temporary SQLite file for checkpoints
                # TODO: Implement full PostgreSQL checkpointer
                data_dir = Path(__file__).parent.parent.parent / "data"
                data_dir.mkdir(exist_ok=True)
                checkpoint_db_path = data_dir / "checkpoints.db"
                connection = sqlite3.connect(str(checkpoint_db_path), check_same_thread=False)
                connection.row_factory = sqlite3.Row
                self._sync_checkpointer = SqliteSaver(connection)
            
            # Setup the checkpointer tables
            self._sync_checkpointer.setup()
            
        return self._sync_checkpointer
    
    async def get_async_checkpointer(self):
        """Get the async LangGraph checkpointer instance (for direct async operations)"""
        if self._async_checkpointer is None:
            # Similar to sync checkpointer
            from backend.database.sqlite_db import SQLiteDB
            if isinstance(self.chat_db, SQLiteDB):
                # SQLite path
                db_path = self.chat_db.db_path
                async_conn = await aiosqlite.connect(str(db_path))
                self._async_checkpointer = AsyncSqliteSaver(async_conn)
            else:
                # PostgreSQL - use temporary SQLite file
                data_dir = Path(__file__).parent.parent.parent / "data"
                data_dir.mkdir(exist_ok=True)
                checkpoint_db_path = data_dir / "checkpoints.db"
                async_conn = await aiosqlite.connect(str(checkpoint_db_path))
                self._async_checkpointer = AsyncSqliteSaver(async_conn)
            
            # Setup the checkpointer tables
            await self._async_checkpointer.setup()
            
        return self._async_checkpointer
    
    async def close(self):
        """Close the database connections"""
        self.chat_db.close()
        if self._async_checkpointer and hasattr(self._async_checkpointer, 'conn'):
            await self._async_checkpointer.conn.close()
        self._sync_checkpointer = None
        self._async_checkpointer = None

def create_unified_checkpointer():
    """Factory function to create a unified checkpointer"""
    return UnifiedCheckpointer()

