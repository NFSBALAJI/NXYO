import sqlite3
import aiosqlite
from pathlib import Path
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from backend.database.sqlite_db import SQLiteDB

class UnifiedSQLiteCheckpointer:
    """
    A unified SQLite database that combines chat history and LangGraph checkpointer functionality.
    This allows using the same database for both chat storage and workflow state management.
    """
    
    def __init__(self):
        self.sqlite_db = SQLiteDB()
        self._sync_checkpointer = None
        self._async_checkpointer = None
        
    def get_chat_db(self):
        """Get the chat history database instance"""
        return self.sqlite_db
    
    def get_checkpointer(self):
        """Get the synchronous LangGraph checkpointer instance (for workflow.astream)"""
        if self._sync_checkpointer is None:
            # Ensure the chat DB is connected
            if not self.sqlite_db.connection:
                self.sqlite_db.connect()
            
            # Set check_same_thread=False to allow cross-thread usage
            # This is safe for our use case with proper connection management
            db_path = self.sqlite_db.db_path
            connection = sqlite3.connect(str(db_path), check_same_thread=False)
            connection.row_factory = sqlite3.Row
            
            # Create the synchronous checkpointer using the connection
            self._sync_checkpointer = SqliteSaver(connection)
            
            # Setup the checkpointer tables (this won't affect existing tables)
            self._sync_checkpointer.setup()
            
        return self._sync_checkpointer
    
    async def get_async_checkpointer(self):
        """Get the async LangGraph checkpointer instance (for direct async operations)"""
        if self._async_checkpointer is None:
            # Ensure the chat DB is connected
            if not self.sqlite_db.connection:
                self.sqlite_db.connect()
            
            # Get the database path for async connection
            db_path = self.sqlite_db.db_path
            
            # Create async connection to the same database
            async_conn = await aiosqlite.connect(str(db_path))
            
            # Create the async checkpointer using the connection
            self._async_checkpointer = AsyncSqliteSaver(async_conn)
            
            # Setup the checkpointer tables (this won't affect existing tables)
            await self._async_checkpointer.setup()
            
        return self._async_checkpointer
    
    async def close(self):
        """Close the database connections"""
        self.sqlite_db.close()
        if self._async_checkpointer and hasattr(self._async_checkpointer, 'conn'):
            await self._async_checkpointer.conn.close()
        self._sync_checkpointer = None
        self._async_checkpointer = None

def create_unified_checkpointer():
    """Factory function to create a unified checkpointer"""
    return UnifiedSQLiteCheckpointer()
