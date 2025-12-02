import psycopg2
import psycopg2.extras
from psycopg2 import pool
import os
from datetime import datetime
from typing import Optional, Dict, List, Any

class PostgreSQLDB:
    """
    PostgreSQL database adapter that provides the same interface as SQLiteDB.
    Uses connection pooling for better performance.
    """
    
    _connection_pool = None
    
    def __init__(self, connection_string: Optional[str] = None):
        """
        Initialize PostgreSQL database connection.
        
        Args:
            connection_string: PostgreSQL connection string. If None, reads from DATABASE_URL env var.
        """
        if connection_string is None:
            connection_string = os.getenv("DATABASE_URL")
            if not connection_string:
                # Build from individual environment variables
                db_host = os.getenv("POSTGRES_HOST", "localhost")
                db_port = os.getenv("POSTGRES_PORT", "5432")
                db_name = os.getenv("POSTGRES_DB", "nyxo_db")
                db_user = os.getenv("POSTGRES_USER", "nyxo_user")
                db_password = os.getenv("POSTGRES_PASSWORD", "nyxo_password")
                connection_string = f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
        
        # Store connection string for later pool initialization
        self._connection_string = connection_string
        self.connection = None
    
    def connect(self):
        """Establish connection to PostgreSQL database"""
        try:
            if self.connection is None:
                # Initialize connection pool if not already done
                if PostgreSQLDB._connection_pool is None:
                    try:
                        # Increase pool size for better concurrent access
                        # minconn: connections to keep ready
                        # maxconn: maximum connections (adjust based on PostgreSQL max_connections)
                        PostgreSQLDB._connection_pool = psycopg2.pool.ThreadedConnectionPool(
                            minconn=5,
                            maxconn=30,
                            dsn=self._connection_string
                        )
                    except Exception as e:
                        raise Exception(f"Error creating PostgreSQL connection pool: {str(e)}")
                
                self.connection = PostgreSQLDB._connection_pool.getconn()
                # Set row factory to return dictionaries
                self.connection.cursor_factory = psycopg2.extras.RealDictCursor
            print(f"Connected to PostgreSQL database")
        except Exception as e:
            raise Exception(f"Error connecting to PostgreSQL database: {str(e)}")
    
    def _execute_query(self, query: str, params: tuple = None):
        """Execute a query and return cursor"""
        if not self.connection:
            self.connect()
        
        cursor = self.connection.cursor()
        try:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            return cursor
        except Exception as e:
            self.connection.rollback()
            raise Exception(f"Error executing query: {str(e)}")
    
    def _convert_row_to_dict(self, row) -> Dict[str, Any]:
        """Convert a database row to a dictionary with proper type serialization"""
        if row is None:
            return None
        row_dict = dict(row)
        # Convert special types for JSON serialization
        for key, value in row_dict.items():
            if isinstance(value, datetime):
                row_dict[key] = value.isoformat()
            elif isinstance(value, memoryview):
                # BYTEA columns return as memoryview, convert to string
                row_dict[key] = bytes(value).decode('utf-8')
            elif isinstance(value, bytes):
                # bytes also need to be decoded
                row_dict[key] = value.decode('utf-8')
        return row_dict
    
    def _fetch_dict(self, cursor) -> List[Dict[str, Any]]:
        """Fetch all rows as dictionaries"""
        # RealDictCursor already returns rows as RealDictRow objects
        # Convert them to regular dicts and handle datetime serialization
        return [self._convert_row_to_dict(row) for row in cursor.fetchall()]
    
    def create_tables(self):
        """Create necessary tables if they don't exist"""
        if not self.connection:
            self.connect()
        
        try:
            # Create schemas table first (no dependencies)
            self.create_schemas_table()
            # Create lawfirm table (depends on schemas)
            self.create_lawfirm_table()
            # Create users table (depends on lawfirm)
            self.create_user_table()
            # Create chat_history table (depends on users)
            self.create_chat_history_table()
            
            self.connection.commit()
        except Exception as e:
            self.connection.rollback()
            raise Exception(f"Error creating tables: {str(e)}")
    
    def create_chat_history_table(self):
        """Create the chat_history table if it doesn't exist"""
        if not self.connection:
            self.connect()
        
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS chat_history (
            id SERIAL PRIMARY KEY,
            user_id TEXT,
            message TEXT NOT NULL,
            response TEXT NOT NULL,
            thread_id TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            graph_data TEXT
        );
        """
        
        try:
            cursor = self._execute_query(create_table_sql)
            # Create index on thread_id for better performance
            self._execute_query("CREATE INDEX IF NOT EXISTS idx_chat_history_thread_id ON chat_history(thread_id)")
            self._execute_query("CREATE INDEX IF NOT EXISTS idx_chat_history_user_id ON chat_history(user_id)")
        except Exception as e:
            raise Exception(f"Error creating chat_history table: {str(e)}")
    
    def create_user_table(self):
        """Create the users table if it doesn't exist"""
        if not self.connection:
            self.connect()
        
        create_user_table_sql = """
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            email TEXT UNIQUE NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            schema TEXT,
            role TEXT DEFAULT 'user',
            must_change_password INTEGER DEFAULT 1,
            lawfirm_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (lawfirm_id) REFERENCES lawfirm(id) ON DELETE SET NULL
        );
        """
        
        try:
            self._execute_query(create_user_table_sql)
            self._execute_query("CREATE INDEX IF NOT EXISTS idx_users_lawfirm_id ON users(lawfirm_id)")
            self._execute_query("CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)")
            self._execute_query("CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)")
        except Exception as e:
            raise Exception(f"Error creating users table: {str(e)}")
    
    def create_schemas_table(self):
        """Create the schemas table if it doesn't exist"""
        if not self.connection:
            self.connect()
        
        create_schemas_table_sql = """
        CREATE TABLE IF NOT EXISTS schemas (
            id SERIAL PRIMARY KEY,
            schema_name TEXT UNIQUE NOT NULL,
            encrypted_password TEXT NOT NULL,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        try:
            self._execute_query(create_schemas_table_sql)
            self._execute_query("CREATE INDEX IF NOT EXISTS idx_schemas_name ON schemas(schema_name)")
        except Exception as e:
            raise Exception(f"Error creating schemas table: {str(e)}")
    
    def create_lawfirm_table(self):
        """Create the lawfirm table if it doesn't exist"""
        if not self.connection:
            self.connect()
        
        create_lawfirm_table_sql = """
        CREATE TABLE IF NOT EXISTS lawfirm (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            logo_path TEXT,
            custom_rules BYTEA,
            memories TEXT,
            pdf_design TEXT,
            schema TEXT,
            schema_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (schema_id) REFERENCES schemas(id) ON DELETE SET NULL
        );
        """
        
        try:
            self._execute_query(create_lawfirm_table_sql)
        except Exception as e:
            raise Exception(f"Error creating lawfirm table: {str(e)}")
    
    def save_chat_message(self, message: str, response: str, thread_id: str, user_id: str = None, graph_data = None):
        """Save a chat message to the database"""
        import json
        
        if not self.connection:
            self.connect()
        
        # Helper function to serialize non-string types
        def serialize_if_needed(value):
            if value is None:
                return None
            if isinstance(value, (dict, list)):
                return json.dumps(value)
            if not isinstance(value, str):
                return str(value)
            return value
        
        # Ensure all parameters are serializable for PostgreSQL
        message = serialize_if_needed(message)
        response = serialize_if_needed(response)
        thread_id = serialize_if_needed(thread_id)
        user_id = serialize_if_needed(user_id)
        graph_data = serialize_if_needed(graph_data)
        
        insert_sql = """
        INSERT INTO chat_history (user_id, message, response, thread_id, graph_data)
        VALUES (%s, %s, %s, %s, %s)
        """
        
        try:
            cursor = self._execute_query(insert_sql, (user_id, message, response, thread_id, graph_data))
            self.connection.commit()
        except Exception as e:
            self.connection.rollback()
            raise Exception(f"Error saving chat message: {str(e)}")
    
    def get_chat_history(self, user_id: str = None, thread_id: str = None, limit: int = 10):
        """Get chat history for a user or thread"""
        if not self.connection:
            self.connect()
        
        where_clauses = []
        params = []
        
        if user_id:
            where_clauses.append("user_id = %s")
            params.append(user_id)
        if thread_id:
            where_clauses.append("thread_id = %s")
            params.append(thread_id)
        
        where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"
        
        select_sql = f"""
        SELECT user_id, message, response, thread_id, timestamp, graph_data
        FROM chat_history
        WHERE {where_sql}
        ORDER BY timestamp DESC
        LIMIT %s
        """
        params.append(limit)
        
        try:
            cursor = self._execute_query(select_sql, tuple(params))
            results = self._fetch_dict(cursor)
            return results
        except Exception as e:
            raise Exception(f"Error retrieving chat history: {str(e)}")
    
    def get_all_chat_history(self):
        """Get all rows from chat_history table"""
        if not self.connection:
            self.connect()
        
        select_sql = "SELECT * FROM chat_history ORDER BY timestamp DESC"
        try:
            cursor = self._execute_query(select_sql)
            return self._fetch_dict(cursor)
        except Exception as e:
            raise Exception(f"Error retrieving all chat history: {str(e)}")
    
    def delete_thread(self, thread_id: str):
        """Delete all messages in a thread by thread_id"""
        if not self.connection:
            self.connect()
        
        delete_sql = "DELETE FROM chat_history WHERE thread_id = %s"
        try:
            cursor = self._execute_query(delete_sql, (thread_id,))
            self.connection.commit()
        except Exception as e:
            self.connection.rollback()
            raise Exception(f"Error deleting thread: {str(e)}")
    
    def add_user(self, email: str, username: str, password_hash: str, schema: str = None, role: str = 'user', must_change_password: int = 1, lawfirm_id: int = None):
        """Add a new user to the database"""
        if not self.connection:
            self.connect()
        
        # If no lawfirm_id provided, get the first available lawfirm
        if lawfirm_id is None:
            cursor = self._execute_query("SELECT id FROM lawfirm ORDER BY id LIMIT 1")
            result = cursor.fetchone()
            if result:
                # Handle both dict (RealDictCursor) and tuple row types
                lawfirm_id = result['id'] if hasattr(result, 'keys') else result[0]
            else:
                lawfirm_id = None
        
        insert_sql = """
        INSERT INTO users (email, username, password_hash, schema, role, must_change_password, lawfirm_id)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        try:
            cursor = self._execute_query(insert_sql, (email, username, password_hash, schema, role, must_change_password, lawfirm_id))
            self.connection.commit()
        except psycopg2.IntegrityError as e:
            self.connection.rollback()
            raise Exception("Email or username already exists.")
        except Exception as e:
            self.connection.rollback()
            raise Exception(f"Error adding user: {str(e)}")
    
    def get_user_by_username(self, username: str):
        """Retrieve a user by username"""
        if not self.connection:
            self.connect()
        
        select_sql = "SELECT * FROM users WHERE username = %s"
        try:
            cursor = self._execute_query(select_sql, (username,))
            row = cursor.fetchone()
            if row:
                return self._convert_row_to_dict(row)
            return None
        except Exception as e:
            raise Exception(f"Error retrieving user: {str(e)}")
    
    def get_user_by_id(self, user_id: int):
        """Retrieve a user by ID"""
        if not self.connection:
            self.connect()
        
        select_sql = "SELECT * FROM users WHERE id = %s"
        try:
            cursor = self._execute_query(select_sql, (user_id,))
            row = cursor.fetchone()
            if row:
                return self._convert_row_to_dict(row)
            return None
        except Exception as e:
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
            cursor = self._execute_query("DELETE FROM chat_history WHERE user_id = %s", (str(user_id),))
            chat_deleted = cursor.rowcount
            
            # Now delete the user
            cursor = self._execute_query("DELETE FROM users WHERE id = %s", (user_id,))
            user_deleted = cursor.rowcount
            
            if user_deleted == 0:
                raise Exception(f"No user was deleted. User ID {user_id} may not exist.")
            
            self.connection.commit()
            return {
                "user_deleted": user_deleted,
                "chat_messages_deleted": chat_deleted,
                "username": user.get('username', 'Unknown')
            }
        except Exception as e:
            self.connection.rollback()
            raise Exception(f"Error deleting user: {str(e)}")
    
    def get_users_by_lawfirm(self, lawfirm_id: int):
        """Get all users belonging to a specific lawfirm"""
        if not self.connection:
            self.connect()
        
        select_sql = """
        SELECT u.*, l.name as lawfirm_name, l.schema as lawfirm_schema 
        FROM users u 
        JOIN lawfirm l ON u.lawfirm_id = l.id 
        WHERE u.lawfirm_id = %s
        ORDER BY u.created_at DESC
        """
        try:
            cursor = self._execute_query(select_sql, (lawfirm_id,))
            return self._fetch_dict(cursor)
        except Exception as e:
            raise Exception(f"Error retrieving users by lawfirm: {str(e)}")
    
    def update_user_lawfirm(self, user_id: int, lawfirm_id: int):
        """Update a user's lawfirm association"""
        if not self.connection:
            self.connect()
        
        # Verify lawfirm exists
        lawfirm = self.get_lawfirm_by_id(lawfirm_id)
        if not lawfirm:
            raise Exception(f"Lawfirm with ID {lawfirm_id} does not exist")
        
        update_sql = "UPDATE users SET lawfirm_id = %s WHERE id = %s"
        try:
            cursor = self._execute_query(update_sql, (lawfirm_id, user_id))
            self.connection.commit()
        except Exception as e:
            self.connection.rollback()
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
            update_fields.append("email = %s")
            update_values.append(email)
        if username is not None:
            update_fields.append("username = %s")
            update_values.append(username)
        if schema is not None:
            update_fields.append("schema = %s")
            update_values.append(schema)
        if role is not None:
            update_fields.append("role = %s")
            update_values.append(role)
        if lawfirm_id is not None:
            # Verify lawfirm exists if provided
            if lawfirm_id > 0:  # 0 or None means no lawfirm
                lawfirm = self.get_lawfirm_by_id(lawfirm_id)
                if not lawfirm:
                    raise Exception(f"Lawfirm with ID {lawfirm_id} does not exist")
            update_fields.append("lawfirm_id = %s")
            update_values.append(lawfirm_id)
        
        if not update_fields:
            raise Exception("No fields to update")
        
        update_values.append(user_id)
        update_sql = f"UPDATE users SET {', '.join(update_fields)} WHERE id = %s"
        
        try:
            cursor = self._execute_query(update_sql, tuple(update_values))
            self.connection.commit()
        except psycopg2.IntegrityError as e:
            self.connection.rollback()
            if "email" in str(e).lower():
                raise Exception("Email already exists")
            elif "username" in str(e).lower():
                raise Exception("Username already exists")
            raise Exception(f"Error updating user details: {str(e)}")
        except Exception as e:
            self.connection.rollback()
            raise Exception(f"Error updating user details: {str(e)}")
    
    def reset_user_password(self, user_id: int, new_password_hash: str):
        """Reset a user's password (admin only)"""
        if not self.connection:
            self.connect()
        
        # Check if user exists
        user = self.get_user_by_id(user_id)
        if not user:
            raise Exception(f"User with ID {user_id} does not exist")
        
        # Add must_change_password column if not present (for migration compatibility)
        try:
            self._execute_query("ALTER TABLE users ADD COLUMN IF NOT EXISTS must_change_password INTEGER DEFAULT 1")
            self.connection.commit()
        except Exception:
            pass  # Ignore if already exists
        
        update_sql = "UPDATE users SET password_hash = %s, must_change_password = 1 WHERE id = %s"
        try:
            cursor = self._execute_query(update_sql, (new_password_hash, user_id))
            self.connection.commit()
        except Exception as e:
            self.connection.rollback()
            raise Exception(f"Error resetting user password: {str(e)}")
    
    def get_user_with_lawfirm(self, user_id: int):
        """Get a user with their lawfirm information"""
        if not self.connection:
            self.connect()
        
        select_sql = """
        SELECT u.*, l.name as lawfirm_name, l.schema as lawfirm_schema
        FROM users u 
        LEFT JOIN lawfirm l ON u.lawfirm_id = l.id 
        WHERE u.id = %s
        """
        try:
            cursor = self._execute_query(select_sql, (user_id,))
            row = cursor.fetchone()
            if row:
                return self._convert_row_to_dict(row)
            return None
        except Exception as e:
            raise Exception(f"Error retrieving user with lawfirm: {str(e)}")
    
    def close(self):
        """Close the database connection and return it to the pool"""
        if self.connection:
            PostgreSQLDB._connection_pool.putconn(self.connection)
            self.connection = None
    
    # Lawfirm CRUD operations
    def add_lawfirm(self, name: str, logo_path: str = None, custom_rules: str = None, 
                   memories: str = None, pdf_design: str = None, schema: str = None, schema_id: int = None):
        """Add a new lawfirm to the database"""
        if not self.connection:
            self.connect()
        
        # Convert custom_rules to bytes if it's a string
        if custom_rules and isinstance(custom_rules, str):
            custom_rules = custom_rules.encode('utf-8')
        
        insert_sql = """
        INSERT INTO lawfirm (name, logo_path, custom_rules, memories, pdf_design, schema, schema_id)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING id
        """
        try:
            cursor = self._execute_query(insert_sql, (name, logo_path, custom_rules, memories, pdf_design, schema, schema_id))
            result = cursor.fetchone()
            # Handle both dict (RealDictCursor) and tuple row types
            lawfirm_id = result['id'] if hasattr(result, 'keys') else result[0]
            self.connection.commit()
            return lawfirm_id
        except Exception as e:
            self.connection.rollback()
            raise Exception(f"Error adding lawfirm: {str(e)}")
    
    def get_lawfirm_by_id(self, lawfirm_id: int):
        """Retrieve a lawfirm by ID"""
        if not self.connection:
            self.connect()
        
        select_sql = "SELECT * FROM lawfirm WHERE id = %s"
        try:
            cursor = self._execute_query(select_sql, (lawfirm_id,))
            row = cursor.fetchone()
            if row:
                result = self._convert_row_to_dict(row)
                # Convert BYTEA back to string if needed
                if result.get('custom_rules') and isinstance(result['custom_rules'], bytes):
                    result['custom_rules'] = result['custom_rules'].decode('utf-8')
                return result
            return None
        except Exception as e:
            raise Exception(f"Error retrieving lawfirm: {str(e)}")
    
    def get_all_lawfirms(self):
        """Retrieve all lawfirms"""
        if not self.connection:
            self.connect()
        
        select_sql = "SELECT * FROM lawfirm ORDER BY created_at DESC"
        try:
            cursor = self._execute_query(select_sql)
            results = self._fetch_dict(cursor)
            # Convert BYTEA fields
            for result in results:
                if result.get('custom_rules') and isinstance(result['custom_rules'], bytes):
                    result['custom_rules'] = result['custom_rules'].decode('utf-8')
            return results
        except Exception as e:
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
            update_parts.append("name = %s")
            params.append(name)
        if logo_path is not None:
            update_parts.append("logo_path = %s")
            params.append(logo_path)
        if custom_rules is not None:
            # Convert to bytes if string
            if isinstance(custom_rules, str):
                custom_rules = custom_rules.encode('utf-8')
            update_parts.append("custom_rules = %s")
            params.append(custom_rules)
        if memories is not None:
            update_parts.append("memories = %s")
            params.append(memories)
        if pdf_design is not None:
            update_parts.append("pdf_design = %s")
            params.append(pdf_design)
        if schema is not None:
            update_parts.append("schema = %s")
            params.append(schema)
        if schema_id is not None:
            update_parts.append("schema_id = %s")
            params.append(schema_id)
        
        if not update_parts:
            raise Exception("No fields to update")
        
        update_parts.append("updated_at = CURRENT_TIMESTAMP")
        params.append(lawfirm_id)
        
        update_sql = f"UPDATE lawfirm SET {', '.join(update_parts)} WHERE id = %s"
        
        try:
            cursor = self._execute_query(update_sql, tuple(params))
            if cursor.rowcount == 0:
                raise Exception("Lawfirm not found")
            self.connection.commit()
            return True
        except Exception as e:
            self.connection.rollback()
            raise Exception(f"Error updating lawfirm: {str(e)}")
    
    def delete_lawfirm(self, lawfirm_id: int):
        """Delete a lawfirm by ID"""
        if not self.connection:
            self.connect()
        
        delete_sql = "DELETE FROM lawfirm WHERE id = %s"
        try:
            cursor = self._execute_query(delete_sql, (lawfirm_id,))
            if cursor.rowcount == 0:
                raise Exception("Lawfirm not found")
            self.connection.commit()
            return True
        except Exception as e:
            self.connection.rollback()
            raise Exception(f"Error deleting lawfirm: {str(e)}")
    
    # Schema CRUD operations
    def add_schema(self, schema_name: str, encrypted_password: str, description: str = None):
        """Add a new Oracle schema to the database"""
        if not self.connection:
            self.connect()
        
        insert_sql = """
        INSERT INTO schemas (schema_name, encrypted_password, description)
        VALUES (%s, %s, %s)
        RETURNING id
        """
        try:
            cursor = self._execute_query(insert_sql, (schema_name, encrypted_password, description))
            result = cursor.fetchone()
            # Handle both dict (RealDictCursor) and tuple row types
            schema_id = result['id'] if hasattr(result, 'keys') else result[0]
            self.connection.commit()
            return schema_id
        except psycopg2.IntegrityError:
            self.connection.rollback()
            raise Exception(f"Schema '{schema_name}' already exists")
        except Exception as e:
            self.connection.rollback()
            raise Exception(f"Error adding schema: {str(e)}")
    
    def get_schema_by_id(self, schema_id: int):
        """Retrieve a schema by ID"""
        if not self.connection:
            self.connect()
        
        select_sql = "SELECT * FROM schemas WHERE id = %s"
        try:
            cursor = self._execute_query(select_sql, (schema_id,))
            row = cursor.fetchone()
            if row:
                return self._convert_row_to_dict(row)
            return None
        except Exception as e:
            raise Exception(f"Error retrieving schema: {str(e)}")
    
    def get_schema_by_name(self, schema_name: str):
        """Retrieve a schema by name"""
        if not self.connection:
            self.connect()
        
        select_sql = "SELECT * FROM schemas WHERE schema_name = %s"
        try:
            cursor = self._execute_query(select_sql, (schema_name,))
            row = cursor.fetchone()
            if row:
                return self._convert_row_to_dict(row)
            return None
        except Exception as e:
            raise Exception(f"Error retrieving schema: {str(e)}")
    
    def get_all_schemas(self):
        """Retrieve all schemas"""
        if not self.connection:
            self.connect()
        
        select_sql = "SELECT * FROM schemas ORDER BY schema_name ASC"
        try:
            cursor = self._execute_query(select_sql)
            return self._fetch_dict(cursor)
        except Exception as e:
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
            update_parts.append("schema_name = %s")
            params.append(schema_name)
        if encrypted_password is not None:
            update_parts.append("encrypted_password = %s")
            params.append(encrypted_password)
        if description is not None:
            update_parts.append("description = %s")
            params.append(description)
        
        if not update_parts:
            raise Exception("No fields to update")
        
        update_parts.append("updated_at = CURRENT_TIMESTAMP")
        params.append(schema_id)
        
        update_sql = f"UPDATE schemas SET {', '.join(update_parts)} WHERE id = %s"
        
        try:
            cursor = self._execute_query(update_sql, tuple(params))
            if cursor.rowcount == 0:
                raise Exception("Schema not found")
            self.connection.commit()
            return True
        except psycopg2.IntegrityError:
            self.connection.rollback()
            raise Exception(f"Schema name '{schema_name}' already exists")
        except Exception as e:
            self.connection.rollback()
            raise Exception(f"Error updating schema: {str(e)}")
    
    def delete_schema(self, schema_id: int):
        """Delete a schema by ID"""
        if not self.connection:
            self.connect()
        
        # Check if schema is being used by any lawfirms
        check_sql = "SELECT COUNT(*) as cnt FROM lawfirm WHERE schema_id = %s"
        try:
            cursor = self._execute_query(check_sql, (schema_id,))
            result = cursor.fetchone()
            # Handle both dict (RealDictCursor) and tuple row types
            count = result['cnt'] if hasattr(result, 'keys') else result[0]
            if count > 0:
                raise Exception(f"Cannot delete schema: it is being used by {count} lawfirm(s)")
            
            delete_sql = "DELETE FROM schemas WHERE id = %s"
            cursor = self._execute_query(delete_sql, (schema_id,))
            if cursor.rowcount == 0:
                raise Exception("Schema not found")
            self.connection.commit()
            return True
        except Exception as e:
            self.connection.rollback()
            raise Exception(f"Error deleting schema: {str(e)}")

