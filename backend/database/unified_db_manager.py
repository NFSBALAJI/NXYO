"""
Utility functions for working with the unified SQLite database that contains
both chat history and LangGraph checkpointer data.
"""

from backend.database.unified_sqlite_checkpointer import create_unified_checkpointer
from typing import Dict, List, Optional, Any
import sqlite3
from datetime import datetime

class UnifiedDatabaseManager:
    """
    Manager class for working with the unified SQLite database.
    Provides convenience methods for both chat history and checkpointer operations.
    """
    
    def __init__(self):
        self.unified_checkpointer = create_unified_checkpointer()
        self._connection = None
    
    @property
    def connection(self):
        """Get the database connection"""
        if not self._connection:
            chat_db = self.unified_checkpointer.get_chat_db()
            if not chat_db.connection:
                chat_db.connect()
            self._connection = chat_db.connection
        return self._connection
    
    def get_chat_db(self):
        """Get the chat database instance"""
        return self.unified_checkpointer.get_chat_db()
    
    def get_checkpointer(self):
        """Get the LangGraph checkpointer instance"""
        return self.unified_checkpointer.get_checkpointer()
    
    def save_chat_message(self, message: str, response: str, thread_id: str, user_id: str = None, graph_data: str = None):
        """Save a chat message using the existing chat functionality"""
        chat_db = self.get_chat_db()
        chat_db.save_chat_message(message, response, thread_id, user_id, graph_data)
    
    def get_chat_history(self, user_id: str = None, thread_id: str = None, limit: int = 10):
        """Get chat history using the existing chat functionality"""
        chat_db = self.get_chat_db()
        return chat_db.get_chat_history(user_id, thread_id, limit)
    
    def get_workflow_checkpoints(self, thread_id: str) -> List[Dict[str, Any]]:
        """Get all checkpoints for a specific thread"""
        cursor = self.connection.cursor()
        cursor.execute("""
            SELECT checkpoint_id, parent_checkpoint_id, type, 
                   datetime(json_extract(metadata, '$.ts')) as timestamp
            FROM checkpoints 
            WHERE thread_id = ? 
            ORDER BY checkpoint_id
        """, (thread_id,))
        
        columns = [desc[0] for desc in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]
    
    def get_thread_statistics(self, thread_id: str) -> Dict[str, Any]:
        """Get statistics for a specific thread including both chat and workflow data"""
        cursor = self.connection.cursor()
        
        # Chat message count
        cursor.execute("SELECT COUNT(*) FROM chat_history WHERE thread_id = ?", (thread_id,))
        chat_count = cursor.fetchone()[0]
        
        # Checkpoint count
        cursor.execute("SELECT COUNT(*) FROM checkpoints WHERE thread_id = ?", (thread_id,))
        checkpoint_count = cursor.fetchone()[0]
        
        # Write operations count
        cursor.execute("SELECT COUNT(*) FROM writes WHERE thread_id = ?", (thread_id,))
        writes_count = cursor.fetchone()[0]
        
        # Latest activity
        cursor.execute("""
            SELECT MAX(timestamp) FROM chat_history WHERE thread_id = ?
        """, (thread_id,))
        last_chat = cursor.fetchone()[0]
        
        return {
            'thread_id': thread_id,
            'chat_messages': chat_count,
            'workflow_checkpoints': checkpoint_count,
            'workflow_writes': writes_count,
            'last_chat_activity': last_chat,
            'has_workflow_data': checkpoint_count > 0
        }
    
    def list_all_threads(self) -> List[Dict[str, Any]]:
        """List all threads with their activity statistics"""
        cursor = self.connection.cursor()
        
        # Get all unique thread IDs from both chat_history and checkpoints
        cursor.execute("""
            SELECT DISTINCT thread_id FROM (
                SELECT thread_id FROM chat_history
                UNION
                SELECT thread_id FROM checkpoints
            ) ORDER BY thread_id
        """)
        
        thread_ids = [row[0] for row in cursor.fetchall()]
        return [self.get_thread_statistics(thread_id) for thread_id in thread_ids]
    
    def cleanup_old_checkpoints(self, days_old: int = 30):
        """Clean up checkpoints older than specified days (keeps chat history intact)"""
        cursor = self.connection.cursor()
        
        # Only delete checkpoints and writes, not chat history
        cursor.execute("""
            DELETE FROM checkpoints 
            WHERE json_extract(metadata, '$.ts') < datetime('now', '-{} days')
        """.format(days_old))
        
        cursor.execute("""
            DELETE FROM writes 
            WHERE checkpoint_id NOT IN (SELECT checkpoint_id FROM checkpoints)
        """)
        
        self.connection.commit()
        return cursor.rowcount
    
    def close(self):
        """Close the database connection"""
        self.unified_checkpointer.close()
        self._connection = None

def create_database_manager():
    """Factory function to create a database manager"""
    return UnifiedDatabaseManager()
