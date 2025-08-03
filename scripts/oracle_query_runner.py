#!/usr/bin/env python3
"""
Interactive Oracle Query Runner

A simple interactive script to run Oracle queries against the configured database.
This script uses the existing OracleDB class and provides a user-friendly interface.

Usage:
    python oracle_query_runner.py
"""

import sys
import os
import json
from typing import Optional, List, Tuple
import getpass

# Add the parent directory to the path so we can import from backend
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database.oracle_db import OracleDB
from backend.core.password_encryption import PasswordEncryption


class OracleQueryRunner:
    def __init__(self):
        self.oracle_db: Optional[OracleDB] = None
        self.available_schemas = self._load_available_schemas()
    
    def _load_available_schemas(self) -> List[str]:
        """Load available schemas from schema_passwords.json or encrypted version"""
        try:
            # Try to load from encrypted file first
            encrypted_file = os.path.join(os.path.dirname(__file__), '../json_data/schema_passwords_encrypted.json')
            if os.path.exists(encrypted_file):
                encryption = PasswordEncryption()
                decrypted_passwords = encryption.decrypt_schema_passwords(encrypted_file)
                return list(decrypted_passwords.keys())
            
            # Fallback to unencrypted file
            schema_file = os.path.join(os.path.dirname(__file__), '../json_data/schema_passwords.json')
            if os.path.exists(schema_file):
                with open(schema_file, 'r') as f:
                    data = json.load(f)
                    return [item['db_schema'] for item in data['details']]
            
            print("Warning: No schema passwords file found")
            return []
            
        except Exception as e:
            print(f"Error loading schemas: {e}")
            return []
    
    def select_schema(self) -> str:
        """Interactive schema selection"""
        if not self.available_schemas:
            print("No schemas available. Please check schema_passwords.json")
            sys.exit(1)
        
        print("\n=== Available Schemas ===")
        for i, schema in enumerate(self.available_schemas, 1):
            print(f"{i}. {schema}")
        
        while True:
            try:
                choice = input(f"\nSelect schema (1-{len(self.available_schemas)}): ").strip()
                if not choice:
                    # Default to first schema
                    return self.available_schemas[0]
                
                choice_num = int(choice)
                if 1 <= choice_num <= len(self.available_schemas):
                    return self.available_schemas[choice_num - 1]
                else:
                    print(f"Please enter a number between 1 and {len(self.available_schemas)}")
            except ValueError:
                print("Please enter a valid number")
    
    def connect_to_database(self, schema: str) -> bool:
        """Connect to Oracle database with the selected schema"""
        try:
            print(f"\nConnecting to Oracle database with schema: {schema}")
            self.oracle_db = OracleDB(schema=schema)
            self.oracle_db.connect()
            print("✅ Successfully connected to Oracle database!")
            return True
        except Exception as e:
            print(f"❌ Failed to connect to database: {e}")
            return False
    
    def display_help(self):
        """Display help information"""
        print("\n=== Oracle Query Runner Help ===")
        print("Available commands:")
        print("  help, h          - Show this help message")
        print("  quit, q, exit    - Exit the application")
        print("  clear, cls       - Clear the screen")
        print("  schema           - Show current schema")
        print("  tables           - Show available tables (if connected)")
        print("  multiline        - Start a multiline query input")
        print("  <SQL query>      - Execute a SQL query")
        print("\nMultiline Queries:")
        print("  • Just start typing your query - if it doesn't end with ';',")
        print("    the script will continue asking for more lines")
        print("  • End multiline queries with ';' or an empty line")
        print("  • Type 'cancel' to cancel a multiline query")
        print("  • Use Ctrl+C to cancel at any time")
        print("\nExample queries:")
        print("  SELECT * FROM CUSTOMER_CONTACTS WHERE ROWNUM <= 5")
        print("  SELECT COUNT(*) FROM MATTERS_MASTER")
        print("  DESCRIBE MATTERS_ACTIVITIES_V")
        print("\nExample multiline query:")
        print("  SELECT m.MATTER_ID, m.MATTER_NAME,")
        print("         c.CONTACT_NAME, c.CONTACT_EMAIL")
        print("  FROM MATTERS_MASTER m")
        print("  JOIN CUSTOMER_CONTACTS c ON m.CLIENT_ID = c.CLIENT_ID")
        print("  WHERE m.STATUS = 'ACTIVE'")
        print("  ORDER BY m.MATTER_NAME;")
    
    def show_tables(self):
        """Show available tables in the current schema"""
        if not self.oracle_db:
            print("❌ Not connected to database. Please connect first.")
            return
        
        try:
            # Query to get table names from user_tables
            query = """
            SELECT table_name 
            FROM user_tables 
            ORDER BY table_name
            """
            results = self.oracle_db.execute_query(query)
            
            if results:
                print(f"\n=== Tables in schema {self.oracle_db.schema} ===")
                for i, (table_name,) in enumerate(results, 1):
                    print(f"{i:3d}. {table_name}")
            else:
                print("No tables found in this schema.")
                
        except Exception as e:
            print(f"❌ Error fetching tables: {e}")
    
    def execute_query(self, query: str) -> bool:
        """Execute a SQL query and display results"""
        if not self.oracle_db:
            print("❌ Not connected to database. Please connect first.")
            return False
        
        try:
            print(f"\nExecuting query: {query}")
            results = self.oracle_db.execute_query(query)
            
            if results:
                print(f"\n✅ Query executed successfully. Found {len(results)} row(s):")
                print("-" * 80)
                
                # Display results in a table format
                if results:
                    # Get column names if available (for SELECT queries)
                    if query.strip().upper().startswith('SELECT'):
                        try:
                            cursor = self.oracle_db.connection.cursor()
                            cursor.execute(query)
                            columns = [desc[0] for desc in cursor.description]
                            cursor.close()
                            
                            # Print header
                            header = " | ".join(f"{col:<20}" for col in columns)
                            print(header)
                            print("-" * len(header))
                            
                            # Print data rows
                            for row in results:
                                formatted_row = " | ".join(f"{str(val):<20}" for val in row)
                                print(formatted_row)
                        except:
                            # Fallback to simple display
                            for i, row in enumerate(results, 1):
                                print(f"Row {i}: {row}")
                    else:
                        # For non-SELECT queries, just show row count
                        for i, row in enumerate(results, 1):
                            print(f"Row {i}: {row}")
            else:
                print("✅ Query executed successfully. No results returned.")
            
            return True
            
        except Exception as e:
            print(f"❌ Error executing query: {e}")
            return False
    
    def get_multiline_query(self, schema: str) -> str:
        """Get a multiline query from user input"""
        print(f"\n[{schema}] Enter your SQL query (end with ';' or empty line):")
        print("(Type 'cancel' to cancel the query)")
        
        lines = []
        while True:
            try:
                line = input("  ").strip()
                
                if line.lower() == 'cancel':
                    return ""
                
                if not line:  # Empty line ends the query
                    break
                
                lines.append(line)
                
                # Check if query ends with semicolon
                if line.rstrip().endswith(';'):
                    break
                    
            except KeyboardInterrupt:
                print("\nQuery cancelled.")
                return ""
            except EOFError:
                print("\nQuery cancelled.")
                return ""
        
        return " ".join(lines).rstrip(';').strip()
    
    def run_interactive_session(self):
        """Run the main interactive session"""
        print("=== Oracle Query Runner ===")
        print("Interactive Oracle database query tool")
        
        # Select schema
        schema = self.select_schema()
        
        # Connect to database
        if not self.connect_to_database(schema):
            return
        
        print(f"\nConnected to schema: {schema}")
        print("Type 'help' for available commands, 'quit' to exit")
        print("For multiline queries, just start typing - end with ';' or empty line")
        
        # Main interactive loop
        while True:
            try:
                # Get user input
                query = input(f"\n[{schema}] SQL> ").strip()
                
                if not query:
                    continue
                
                # Handle special commands
                if query.lower() in ['quit', 'q', 'exit']:
                    print("Goodbye!")
                    break
                elif query.lower() in ['help', 'h']:
                    self.display_help()
                elif query.lower() in ['clear', 'cls']:
                    os.system('clear' if os.name == 'posix' else 'cls')
                elif query.lower() == 'schema':
                    print(f"Current schema: {schema}")
                elif query.lower() == 'tables':
                    self.show_tables()
                elif query.lower() == 'multiline':
                    # Get multiline query
                    multiline_query = self.get_multiline_query(schema)
                    if multiline_query:
                        self.execute_query(multiline_query)
                else:
                    # Check if this might be the start of a multiline query
                    # (doesn't end with semicolon and isn't a special command)
                    if not query.rstrip().endswith(';') and not query.lower() in ['help', 'h', 'quit', 'q', 'exit', 'clear', 'cls', 'schema', 'tables']:
                        # Get additional lines for multiline query
                        lines = [query]
                        while True:
                            try:
                                line = input("  ").strip()
                                
                                if not line:  # Empty line ends the query
                                    break
                                
                                lines.append(line)
                                
                                # Check if query ends with semicolon
                                if line.rstrip().endswith(';'):
                                    break
                                    
                            except KeyboardInterrupt:
                                print("\nQuery cancelled.")
                                lines = []
                                break
                            except EOFError:
                                print("\nQuery cancelled.")
                                lines = []
                                break
                        
                        if lines:
                            full_query = " ".join(lines).rstrip(';').strip()
                            self.execute_query(full_query)
                    else:
                        # Execute the single-line query
                        self.execute_query(query)
                    
            except KeyboardInterrupt:
                print("\n\nUse 'quit' to exit gracefully")
            except EOFError:
                print("\nGoodbye!")
                break
            except Exception as e:
                print(f"❌ Unexpected error: {e}")
        
        # Clean up
        if self.oracle_db:
            self.oracle_db.close()


def main():
    """Main entry point"""
    try:
        runner = OracleQueryRunner()
        runner.run_interactive_session()
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main() 