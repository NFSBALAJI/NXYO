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
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            graph_data TEXT
        );
        """
        
        try:
            with self.connection:
                self.connection.execute(create_table_sql)
                # Also create the users, schemas, and lawfirm tables
                self.create_user_table()
                self.create_schemas_table()
                self.create_lawfirm_table()
        except sqlite3.Error as e:
            raise Exception(f"Error creating tables: {str(e)}")
            
    def save_chat_message(self, message: str, response: str, thread_id: str, user_id: str = None, graph_data: str = None):
        """Save a chat message to the database"""
        if not self.connection:
            self.connect()
            
        insert_sql = """
        INSERT INTO chat_history (user_id, message, response, thread_id, graph_data)
        VALUES (?, ?, ?, ?, ?)
        """
        
        try:
            with self.connection:
                self.connection.execute(insert_sql, (user_id, message, response, thread_id, graph_data))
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
        SELECT user_id, message, response, thread_id, timestamp, graph_data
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
            lawfirm_id INTEGER,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (lawfirm_id) REFERENCES lawfirm(id) ON DELETE SET NULL
        );
        """
        try:
            with self.connection:
                self.connection.execute(create_user_table_sql)
                # Create index on lawfirm_id for better performance
                self.connection.execute("CREATE INDEX IF NOT EXISTS idx_users_lawfirm_id ON users(lawfirm_id)")
        except sqlite3.Error as e:
            raise Exception(f"Error creating users table: {str(e)}")

    def create_schemas_table(self):
        """Create the schemas table if it doesn't exist"""
        if not self.connection:
            self.connect()
        create_schemas_table_sql = """
        CREATE TABLE IF NOT EXISTS schemas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            schema_name TEXT UNIQUE NOT NULL,
            encrypted_password TEXT NOT NULL,
            description TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        """
        try:
            with self.connection:
                self.connection.execute(create_schemas_table_sql)
                self.connection.execute("CREATE INDEX IF NOT EXISTS idx_schemas_name ON schemas(schema_name);")
        except sqlite3.Error as e:
            raise Exception(f"Error creating schemas table: {str(e)}")

    def create_lawfirm_table(self):
        """Create the lawfirm table if it doesn't exist"""
        if not self.connection:
            self.connect()
        create_lawfirm_table_sql = """
        CREATE TABLE IF NOT EXISTS lawfirm (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            logo_path TEXT,
            custom_rules BLOB,
            memories TEXT,
            pdf_design TEXT,
            schema TEXT,
            schema_id INTEGER,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (schema_id) REFERENCES schemas(id) ON DELETE SET NULL
        );
        """
        try:
            with self.connection:
                self.connection.execute(create_lawfirm_table_sql)
        except sqlite3.Error as e:
            raise Exception(f"Error creating lawfirm table: {str(e)}")

    def add_user(self, email: str, username: str, password_hash: str, schema: str = None, role: str = 'user', must_change_password: int = 1, lawfirm_id: int = None):
        """Add a new user to the database"""
        if not self.connection:
            self.connect()
        
        # If no lawfirm_id provided, get the first available lawfirm
        if lawfirm_id is None:
            cursor = self.connection.cursor()
            cursor.execute("SELECT id FROM lawfirm ORDER BY id LIMIT 1")
            result = cursor.fetchone()
            if result:
                lawfirm_id = result[0]
            else:
                # Allow users to be created without a lawfirm initially
                lawfirm_id = None
        
        insert_sql = """
        INSERT INTO users (email, username, password_hash, schema, role, must_change_password, lawfirm_id)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        try:
            with self.connection:
                self.connection.execute(insert_sql, (email, username, password_hash, schema, role, must_change_password, lawfirm_id))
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
        
        # First check if user exists
        user = self.get_user_by_id(user_id)
        if not user:
            raise Exception(f"User with ID {user_id} does not exist")
        
        # Delete chat history for this user first
        try:
            with self.connection:
                cursor = self.connection.cursor()
                cursor.execute("DELETE FROM chat_history WHERE user_id = ?", (str(user_id),))
                chat_deleted = cursor.rowcount
                
                # Now delete the user
                cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
                user_deleted = cursor.rowcount
                
                if user_deleted == 0:
                    raise Exception(f"No user was deleted. User ID {user_id} may not exist.")
                
                return {
                    "user_deleted": user_deleted,
                    "chat_messages_deleted": chat_deleted,
                    "username": user.get('username', 'Unknown')
                }
        except sqlite3.Error as e:
            raise Exception(f"Error deleting user: {str(e)}")
    
    def get_users_by_lawfirm(self, lawfirm_id: int):
        """Get all users belonging to a specific lawfirm"""
        if not self.connection:
            self.connect()
        select_sql = """
        SELECT u.*, l.name as lawfirm_name, l.schema as lawfirm_schema 
        FROM users u 
        JOIN lawfirm l ON u.lawfirm_id = l.id 
        WHERE u.lawfirm_id = ?
        ORDER BY u.created_at DESC
        """
        try:
            with self.connection:
                cursor = self.connection.execute(select_sql, (lawfirm_id,))
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            raise Exception(f"Error retrieving users by lawfirm: {str(e)}")
    
    def update_user_lawfirm(self, user_id: int, lawfirm_id: int):
        """Update a user's lawfirm association"""
        if not self.connection:
            self.connect()
        
        # Verify lawfirm exists
        lawfirm = self.get_lawfirm_by_id(lawfirm_id)
        if not lawfirm:
            raise Exception(f"Lawfirm with ID {lawfirm_id} does not exist")
        
        update_sql = "UPDATE users SET lawfirm_id = ? WHERE id = ?"
        try:
            with self.connection:
                self.connection.execute(update_sql, (lawfirm_id, user_id))
        except sqlite3.Error as e:
            raise Exception(f"Error updating user lawfirm: {str(e)}")
    
    def update_user_details(self, user_id: int, email: str = None, username: str = None, 
                           schema: str = None, role: str = None, lawfirm_id: int = None):
        """Update user details (admin only)"""
        if not self.connection:
            self.connect()
        
        # Check if user exists
        user = self.get_user_by_id(user_id)
        if not user:
            raise Exception(f"User with ID {user_id} does not exist")
        
        # Build dynamic update query
        update_fields = []
        update_values = []
        
        if email is not None:
            update_fields.append("email = ?")
            update_values.append(email)
        
        if username is not None:
            update_fields.append("username = ?")
            update_values.append(username)
        
        if schema is not None:
            update_fields.append("schema = ?")
            update_values.append(schema)
        
        if role is not None:
            update_fields.append("role = ?")
            update_values.append(role)
        
        if lawfirm_id is not None:
            # Verify lawfirm exists if provided
            if lawfirm_id > 0:  # 0 or None means no lawfirm
                lawfirm = self.get_lawfirm_by_id(lawfirm_id)
                if not lawfirm:
                    raise Exception(f"Lawfirm with ID {lawfirm_id} does not exist")
            update_fields.append("lawfirm_id = ?")
            update_values.append(lawfirm_id)
        
        if not update_fields:
            raise Exception("No fields to update")
        
        update_values.append(user_id)
        update_sql = f"UPDATE users SET {', '.join(update_fields)} WHERE id = ?"
        
        try:
            with self.connection:
                self.connection.execute(update_sql, update_values)
        except sqlite3.Error as e:
            if "UNIQUE constraint failed" in str(e):
                if "email" in str(e):
                    raise Exception("Email already exists")
                elif "username" in str(e):
                    raise Exception("Username already exists")
            raise Exception(f"Error updating user details: {str(e)}")
    
    def reset_user_password(self, user_id: int, new_password_hash: str):
        """Reset a user's password (admin only)"""
        if not self.connection:
            self.connect()
        
        # Check if user exists
        user = self.get_user_by_id(user_id)
        if not user:
            raise Exception(f"User with ID {user_id} does not exist")
        
        # Add must_change_password column if not present
        try:
            self.connection.execute("ALTER TABLE users ADD COLUMN must_change_password INTEGER DEFAULT 1")
        except Exception:
            pass  # Ignore if already exists
        
        update_sql = "UPDATE users SET password_hash = ?, must_change_password = 1 WHERE id = ?"
        try:
            with self.connection:
                self.connection.execute(update_sql, (new_password_hash, user_id))
        except sqlite3.Error as e:
            raise Exception(f"Error resetting user password: {str(e)}")
    
    def get_user_with_lawfirm(self, user_id: int):
        """Get a user with their lawfirm information"""
        if not self.connection:
            self.connect()
        select_sql = """
        SELECT u.*, l.name as lawfirm_name, l.schema as lawfirm_schema
        FROM users u 
        LEFT JOIN lawfirm l ON u.lawfirm_id = l.id 
        WHERE u.id = ?
        """
        try:
            with self.connection:
                cursor = self.connection.execute(select_sql, (user_id,))
                row = cursor.fetchone()
                if row:
                    columns = [description[0] for description in cursor.description]
                    return dict(zip(columns, row))
                return None
        except sqlite3.Error as e:
            raise Exception(f"Error retrieving user with lawfirm: {str(e)}")
            
    def close(self):
        """Close the database connection"""
        if self.connection:
            self.connection.close()
            self.connection = None

    # Lawfirm CRUD operations
    def add_lawfirm(self, name: str, logo_path: str = None, custom_rules: str = None, 
                   memories: str = None, pdf_design: str = None, schema: str = None, schema_id: int = None):
        """Add a new lawfirm to the database"""
        if not self.connection:
            self.connect()
        insert_sql = """
        INSERT INTO lawfirm (name, logo_path, custom_rules, memories, pdf_design, schema, schema_id)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        try:
            with self.connection:
                cursor = self.connection.execute(insert_sql, (name, logo_path, custom_rules, memories, pdf_design, schema, schema_id))
                return cursor.lastrowid
        except sqlite3.Error as e:
            raise Exception(f"Error adding lawfirm: {str(e)}")

    def get_lawfirm_by_id(self, lawfirm_id: int):
        """Retrieve a lawfirm by ID"""
        if not self.connection:
            self.connect()
        select_sql = "SELECT * FROM lawfirm WHERE id = ?"
        try:
            with self.connection:
                cursor = self.connection.execute(select_sql, (lawfirm_id,))
                row = cursor.fetchone()
                if row:
                    # Convert to dictionary with column names
                    columns = [description[0] for description in cursor.description]
                    return dict(zip(columns, row))
                return None
        except sqlite3.Error as e:
            raise Exception(f"Error retrieving lawfirm: {str(e)}")

    def get_all_lawfirms(self):
        """Retrieve all lawfirms"""
        if not self.connection:
            self.connect()
        select_sql = "SELECT * FROM lawfirm ORDER BY created_at DESC"
        try:
            with self.connection:
                cursor = self.connection.execute(select_sql)
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            raise Exception(f"Error retrieving lawfirms: {str(e)}")

    def update_lawfirm(self, lawfirm_id: int, name: str = None, logo_path: str = None, 
                      custom_rules: str = None, memories: str = None, 
                      pdf_design: str = None, schema: str = None, schema_id: int = None):
        """Update a lawfirm by ID"""
        if not self.connection:
            self.connect()
        
        # Build dynamic update query
        update_parts = []
        params = []
        
        if name is not None:
            update_parts.append("name = ?")
            params.append(name)
        if logo_path is not None:
            update_parts.append("logo_path = ?")
            params.append(logo_path)
        if custom_rules is not None:
            update_parts.append("custom_rules = ?")
            params.append(custom_rules)
        if memories is not None:
            update_parts.append("memories = ?")
            params.append(memories)
        if pdf_design is not None:
            update_parts.append("pdf_design = ?")
            params.append(pdf_design)
        if schema is not None:
            update_parts.append("schema = ?")
            params.append(schema)
        if schema_id is not None:
            update_parts.append("schema_id = ?")
            params.append(schema_id)
        
        if not update_parts:
            raise Exception("No fields to update")
        
        update_parts.append("updated_at = CURRENT_TIMESTAMP")
        params.append(lawfirm_id)
        
        update_sql = f"UPDATE lawfirm SET {', '.join(update_parts)} WHERE id = ?"
        
        try:
            with self.connection:
                cursor = self.connection.execute(update_sql, params)
                if cursor.rowcount == 0:
                    raise Exception("Lawfirm not found")
                return True
        except sqlite3.Error as e:
            raise Exception(f"Error updating lawfirm: {str(e)}")

    def delete_lawfirm(self, lawfirm_id: int):
        """Delete a lawfirm by ID"""
        if not self.connection:
            self.connect()
        delete_sql = "DELETE FROM lawfirm WHERE id = ?"
        try:
            with self.connection:
                cursor = self.connection.execute(delete_sql, (lawfirm_id,))
                if cursor.rowcount == 0:
                    raise Exception("Lawfirm not found")
                return True
        except sqlite3.Error as e:
            raise Exception(f"Error deleting lawfirm: {str(e)}")

    # Schema CRUD operations
    def add_schema(self, schema_name: str, encrypted_password: str, description: str = None):
        """Add a new Oracle schema to the database"""
        if not self.connection:
            self.connect()
        insert_sql = """
        INSERT INTO schemas (schema_name, encrypted_password, description)
        VALUES (?, ?, ?)
        """
        try:
            with self.connection:
                cursor = self.connection.execute(insert_sql, (schema_name, encrypted_password, description))
                return cursor.lastrowid
        except sqlite3.IntegrityError:
            raise Exception(f"Schema '{schema_name}' already exists")
        except sqlite3.Error as e:
            raise Exception(f"Error adding schema: {str(e)}")

    def get_schema_by_id(self, schema_id: int):
        """Retrieve a schema by ID"""
        if not self.connection:
            self.connect()
        select_sql = "SELECT * FROM schemas WHERE id = ?"
        try:
            with self.connection:
                cursor = self.connection.execute(select_sql, (schema_id,))
                row = cursor.fetchone()
                if row:
                    columns = [description[0] for description in cursor.description]
                    return dict(zip(columns, row))
                return None
        except sqlite3.Error as e:
            raise Exception(f"Error retrieving schema: {str(e)}")

    def get_schema_by_name(self, schema_name: str):
        """Retrieve a schema by name"""
        if not self.connection:
            self.connect()
        select_sql = "SELECT * FROM schemas WHERE schema_name = ?"
        try:
            with self.connection:
                cursor = self.connection.execute(select_sql, (schema_name,))
                row = cursor.fetchone()
                if row:
                    columns = [description[0] for description in cursor.description]
                    return dict(zip(columns, row))
                return None
        except sqlite3.Error as e:
            raise Exception(f"Error retrieving schema: {str(e)}")

    def get_all_schemas(self):
        """Retrieve all schemas"""
        if not self.connection:
            self.connect()
        select_sql = "SELECT * FROM schemas ORDER BY schema_name ASC"
        try:
            with self.connection:
                cursor = self.connection.execute(select_sql)
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            raise Exception(f"Error retrieving schemas: {str(e)}")

    def update_schema(self, schema_id: int, schema_name: str = None, 
                     encrypted_password: str = None, description: str = None):
        """Update a schema by ID"""
        if not self.connection:
            self.connect()
        
        # Build dynamic update query
        update_parts = []
        params = []
        
        if schema_name is not None:
            update_parts.append("schema_name = ?")
            params.append(schema_name)
        if encrypted_password is not None:
            update_parts.append("encrypted_password = ?")
            params.append(encrypted_password)
        if description is not None:
            update_parts.append("description = ?")
            params.append(description)
        
        if not update_parts:
            raise Exception("No fields to update")
        
        update_parts.append("updated_at = CURRENT_TIMESTAMP")
        params.append(schema_id)
        
        update_sql = f"UPDATE schemas SET {', '.join(update_parts)} WHERE id = ?"
        
        try:
            with self.connection:
                cursor = self.connection.execute(update_sql, params)
                if cursor.rowcount == 0:
                    raise Exception("Schema not found")
                return True
        except sqlite3.IntegrityError:
            raise Exception(f"Schema name '{schema_name}' already exists")
        except sqlite3.Error as e:
            raise Exception(f"Error updating schema: {str(e)}")

    def delete_schema(self, schema_id: int):
        """Delete a schema by ID"""
        if not self.connection:
            self.connect()
        
        # Check if schema is being used by any lawfirms
        check_sql = "SELECT COUNT(*) FROM lawfirm WHERE schema_id = ?"
        try:
            with self.connection:
                cursor = self.connection.execute(check_sql, (schema_id,))
                count = cursor.fetchone()[0]
                if count > 0:
                    raise Exception(f"Cannot delete schema: it is being used by {count} lawfirm(s)")
                
                delete_sql = "DELETE FROM schemas WHERE id = ?"
                cursor = self.connection.execute(delete_sql, (schema_id,))
                if cursor.rowcount == 0:
                    raise Exception("Schema not found")
                return True
        except sqlite3.Error as e:
            raise Exception(f"Error deleting schema: {str(e)}")
