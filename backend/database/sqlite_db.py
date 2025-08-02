import sqlite3
import os
from datetime import datetime
from pathlib import Path

class SQLiteDB:
    def __init__(self):
        # Create the data directory if it doesn't exist
        data_dir = Path(__file__).parent.parent.parent / "data"
        data_dir.mkdir(exist_ok=True)
        
        self.db_path = data_dir / "chat_history.db"
        self.connection = None
        
    def connect(self):
        """Establish connection to SQLite database"""
        try:
            self.connection = sqlite3.connect(str(self.db_path))
            self.connection.row_factory = sqlite3.Row
            print(f"Connected to SQLite database at {self.db_path}")
        except sqlite3.Error as e:
            raise Exception(f"Error connecting to SQLite database: {str(e)}")
            
    def create_tables(self):
        """Create necessary tables if they don't exist"""
        if not self.connection:
            self.connect()
            
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            message TEXT NOT NULL,
            response TEXT NOT NULL,
            thread_id TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        try:
            with self.connection:
                self.connection.execute(create_table_sql)
                # Also create the users table
                self.create_user_table()
        except sqlite3.Error as e:
            raise Exception(f"Error creating tables: {str(e)}")
            
    def save_chat_message(self, message: str, response: str, thread_id: str, user_id: str = None):
        """Save a chat message to the database"""
        if not self.connection:
            self.connect()
            
        insert_sql = """
        INSERT INTO chat_history (user_id, message, response, thread_id)
        VALUES (?, ?, ?, ?)
        """
        
        try:
            with self.connection:
                self.connection.execute(insert_sql, (user_id, message, response, thread_id))
        except sqlite3.Error as e:
            raise Exception(f"Error saving chat message: {str(e)}")
            
    def get_chat_history(self, user_id: str = None, thread_id: str = None, limit: int = 10):
        """Get chat history for a user or thread"""
        if not self.connection:
            self.connect()
            
        where_clauses = []
        params = []
        
        if user_id:
            where_clauses.append("user_id = ?")
            params.append(user_id)
        if thread_id:
            where_clauses.append("thread_id = ?")
            params.append(thread_id)
            
        where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"
        
        select_sql = f"""
        SELECT user_id, message, response, thread_id, timestamp
        FROM chat_history
        WHERE {where_sql}
        ORDER BY timestamp DESC
        LIMIT ?
        """
        params.append(limit)
        
        try:
            with self.connection:
                cursor = self.connection.execute(select_sql, params)
                return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            raise Exception(f"Error retrieving chat history: {str(e)}")
            
    def get_all_chat_history(self):
        """Get all rows from chat_history table"""
        if not self.connection:
            self.connect()
        select_sql = "SELECT * FROM chat_history ORDER BY timestamp DESC"
        try:
            with self.connection:
                cursor = self.connection.execute(select_sql)
                return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            raise Exception(f"Error retrieving all chat history: {str(e)}")
            
    def delete_thread(self, thread_id: str):
        """Delete all messages in a thread by thread_id"""
        if not self.connection:
            self.connect()
        delete_sql = "DELETE FROM chat_history WHERE thread_id = ?"
        try:
            with self.connection:
                self.connection.execute(delete_sql, (thread_id,))
        except sqlite3.Error as e:
            raise Exception(f"Error deleting thread: {str(e)}")
            
    def create_user_table(self):
        """Create the users table if it doesn't exist"""
        if not self.connection:
            self.connect()
        create_user_table_sql = """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            schema TEXT,
            role TEXT DEFAULT 'user',
            must_change_password INTEGER DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        """
        try:
            with self.connection:
                self.connection.execute(create_user_table_sql)
        except sqlite3.Error as e:
            raise Exception(f"Error creating users table: {str(e)}")

    def add_user(self, email: str, username: str, password_hash: str, schema: str = None, role: str = 'user', must_change_password: int = 1):
        """Add a new user to the database"""
        if not self.connection:
            self.connect()
        insert_sql = """
        INSERT INTO users (email, username, password_hash, schema, role, must_change_password)
        VALUES (?, ?, ?, ?, ?, ?)
        """
        try:
            with self.connection:
                self.connection.execute(insert_sql, (email, username, password_hash, schema, role, must_change_password))
        except sqlite3.IntegrityError as e:
            raise Exception("Email or username already exists.")
        except sqlite3.Error as e:
            raise Exception(f"Error adding user: {str(e)}")

    def get_user_by_username(self, username: str):
        """Retrieve a user by username"""
        if not self.connection:
            self.connect()
        select_sql = "SELECT * FROM users WHERE username = ?"
        try:
            with self.connection:
                cursor = self.connection.execute(select_sql, (username,))
                row = cursor.fetchone()
                if row:
                    # Convert to dictionary with column names
                    columns = [description[0] for description in cursor.description]
                    return dict(zip(columns, row))
                return None
        except sqlite3.Error as e:
            raise Exception(f"Error retrieving user: {str(e)}")

    def get_user_by_id(self, user_id: int):
        """Retrieve a user by ID"""
        if not self.connection:
            self.connect()
        select_sql = "SELECT * FROM users WHERE id = ?"
        try:
            with self.connection:
                cursor = self.connection.execute(select_sql, (user_id,))
                row = cursor.fetchone()
                if row:
                    # Convert to dictionary with column names
                    columns = [description[0] for description in cursor.description]
                    return dict(zip(columns, row))
                return None
        except sqlite3.Error as e:
            raise Exception(f"Error retrieving user: {str(e)}")
    
    def delete_user(self, user_id: int):
        """Delete a user by ID"""
        if not self.connection:
            self.connect()
        delete_sql = "DELETE FROM users WHERE id = ?"
        try:
            with self.connection:
                self.connection.execute(delete_sql, (user_id,))
        except sqlite3.Error as e:
            raise Exception(f"Error deleting user: {str(e)}")
            
    def close(self):
        """Close the database connection"""
        if self.connection:
            self.connection.close()
            self.connection = None
