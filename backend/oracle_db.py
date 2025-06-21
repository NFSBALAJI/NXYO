import os
from typing import Optional
import oracledb
from dotenv import load_dotenv


class OracleDB:
    def __init__(self,schema: str = None, thick_mode= False):
        load_dotenv()
        self.username: str = os.getenv("ORACLE_USERNAME")
        self.password: str = os.getenv("ORACLE_PASSWORD")
        self.host: str = os.getenv("ORACLE_HOST")
        self.port: str = os.getenv("ORACLE_PORT")
        self.service_name: str = os.getenv("ORACLE_SERVICE_NAME")
        self.connection: Optional[oracledb.Connection] = None
        self.schema = schema
        self.thick_mode = thick_mode

    def get_conn_str(self) -> str:
        # Create SQLAlchemy engine URL
        return f"oracle+oracledb://{self.username}:{self.password}@{self.host}:{self.port}/?service_name={self.service_name}"

    def connect(self) -> None:
        """Establish connection to Oracle database for a specific schema if mentioned"""

        if self.thick_mode:
            ld = f"{str(os.getenv('Home'))}/Downloads/instantclient_23_3"
            oracledb.init_oracle_client(lib_dir=ld)

        try:
            dsn = f"{self.host}:{self.port}/{self.service_name}"
            self.connection = oracledb.connect(
                user=self.username,
                password=self.password,
                dsn=dsn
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