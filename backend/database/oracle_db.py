import os
from typing import Optional
import oracledb
from dotenv import load_dotenv
from ..core.password_encryption import PasswordEncryption


class OracleDB:
    def __init__(self, schema: str, thick_mode=False):
        load_dotenv()
        self.schema = schema
        self.thick_mode = thick_mode
        self.host: str = os.getenv("ORACLE_HOST")
        self.port: str = os.getenv("ORACLE_PORT")
        self.service_name: str = os.getenv("ORACLE_SERVICE_NAME")
        self.connection: Optional[oracledb.Connection] = None
        
        # Always require schema and fetch username/password from database
        if not self.schema:
            raise ValueError("Schema name must be provided for OracleDB")
        
        # Get password from database
        pw = self._get_schema_password_from_db(self.schema)
        if not pw:
            raise ValueError(f"No password found for schema '{self.schema}' in database")
        
        self.username = self.schema
        self.password = pw

    def _get_schema_password_from_db(self, schema_name: str) -> Optional[str]:
        """Get decrypted password for schema from database (SQLite or PostgreSQL)"""
        try:
            from .db_factory import create_database
            
            db = create_database()
            db.connect()
            
            schema_record = db.get_schema_by_name(schema_name)
            db.close()
            
            if not schema_record:
                print(f"Warning: Schema '{schema_name}' not found in database")
                return None
            
            # Decrypt the password
            encrypted_password = schema_record.get('encrypted_password')
            if not encrypted_password:
                print(f"Warning: No encrypted password found for schema '{schema_name}'")
                return None
            
            encryption = PasswordEncryption()
            decrypted_password = encryption.decrypt_password(encrypted_password)
            
            return decrypted_password
            
        except Exception as e:
            print(f"Error retrieving schema password from database: {e}")
            return None

    def get_conn_str(self) -> str:
        # Create SQLAlchemy engine URL
        return f"oracle+oracledb://{self.username}:{self.password}@{self.host}:{self.port}/?service_name={self.service_name}"

    def connect(self) -> None:
        """Establish connection to Oracle database for a specific schema if mentioned"""

        if self.thick_mode:
            ld = f"{str(os.getenv('Home'))}/Downloads/instantclient_23_3"
            oracledb.init_oracle_client(lib_dir=ld)

        try:
            # Use explicit connection parameters for thin mode (no Oracle Instant Client required)
            # This avoids any config directory requirements
            self.connection = oracledb.connect(
                user=self.username,
                password=self.password,
                host=self.host,
                port=int(self.port),
                service_name=self.service_name
            )
            print(f"Connected to Oracle database: {self.connection.version}")
            if self.schema:
                with self.connection.cursor() as cursor:
                    cursor.execute(f"ALTER SESSION SET CURRENT_SCHEMA = {self.schema}")

            print(f"Connected to Oracle database: {self.connection.version}")
            if self.schema:
                print(f"Using schema: {self.schema}")

        except oracledb.Error as e:
            raise Exception(f"Error connecting to Oracle database: {str(e)}")

    def execute_query(self, query: str, params: tuple = None) -> list:
        """Execute a SQL query and return results"""
        if not self.connection:
            self.connect()

        try:
            cursor = self.connection.cursor()
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)

            result = cursor.fetchall()
            cursor.close()
            return result
        except oracledb.Error as e:
            raise Exception(f"Error executing query: {str(e)}")

    def close(self) -> None:
        """Close the database connection"""
        if self.connection:
            self.connection.close()
            self.connection = None