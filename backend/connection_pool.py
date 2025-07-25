"""
Connection Pool for Database Operations
Optimizes database connection setup by caching connections and tools.
"""

import time
from typing import Dict, Any
from sqlalchemy import create_engine
from langchain_community.utilities import SQLDatabase
from backend.oracle_db import OracleDB
from backend.ai_tools import InternalToolkit
from backend.db_tools import get_sql_toolkit
from langgraph.prebuilt import create_react_agent

class DatabaseConnectionPool:
    """Singleton connection pool for database operations"""
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            self._database = None
            self._tools_cache = {}
            self._agents_cache = {}  # Cache for React agents
            self._engine = None
            self._oracle_db = None
            DatabaseConnectionPool._initialized = True
    
    def initialize_eagerly(self):
        """Initialize database connection immediately at application startup"""
        print("[Connection Pool] Starting eager initialization...")
        startup_start = time.time()
        
        # Initialize database connection
        db = self.get_database()
        print(f"[Connection Pool] Database connection ready")
        
        # Pre-cache tools for the OpenAI model that will be used in database_node
        print("[Connection Pool] Pre-caching tools for OpenAI model...")
        from backend.llm_model import GroqLLM
        openai_model = GroqLLM().get_model()  # This returns the OpenAI model
        tools = self.get_tools(openai_model)  # This will cache the tools
        print(f"[Connection Pool] OpenAI model tools cached ({len(tools)} tools)")
        
        startup_time = time.time() - startup_start
        print(f"[Connection Pool] Eager initialization completed in {startup_time:.2f}s")
        print("[Connection Pool] ✅ Ready for immediate use!")
    
    def get_database(self) -> SQLDatabase:
        """Get cached database connection"""
        if self._database is None:
            print(f"[Connection Pool] Initializing database connection...")
            start_time = time.time()
            
            self._oracle_db = OracleDB()
            self._engine = create_engine(self._oracle_db.get_conn_str())
            self._database = SQLDatabase(self._engine)
            
            setup_time = time.time() - start_time
            print(f"[Connection Pool] Database initialized in {setup_time:.2f}s")
        
        return self._database
    
    def get_tools(self, llm) -> list:
        """Get cached tools for given LLM"""
        # Create a more comprehensive cache key based on LLM characteristics
        llm_type = type(llm).__name__
        model_name = getattr(llm, 'model_name', 'default')
        
        # For ChatOpenAI instances, also check the model field if model_name is not available
        if hasattr(llm, 'model'):
            model_name = llm.model
        
        llm_key = f"{llm_type}_{model_name}"
        
        if llm_key not in self._tools_cache:
            print(f"[Connection Pool] Creating tools for LLM: {llm_key}...")
            start_time = time.time()
            
            # Ensure database is initialized
            db = self.get_database()
            
            # Create tools
            internal_toolkit = InternalToolkit()
            sql_tools = get_sql_toolkit(llm).get_tools()
            tools = internal_toolkit.get_tools()
            tools.extend(sql_tools)
            
            self._tools_cache[llm_key] = tools
            
            tools_time = time.time() - start_time
            print(f"[Connection Pool] Tools created for {llm_key} in {tools_time:.2f}s")
        else:
            print(f"[Connection Pool] Using cached tools for {llm_key}")
        
        return self._tools_cache[llm_key]
    
    def get_oracle_connection(self):
        """Get direct Oracle connection for hybrid execution"""
        if self._oracle_db is None:
            # Initialize through get_database to ensure consistency
            self.get_database()
        return self._oracle_db
    
    def clear_cache(self):
        """Clear all cached connections (for testing/debugging)"""
        self._database = None
        self._tools_cache = {}
        self._engine = None
        self._oracle_db = None
        print("[Connection Pool] Cache cleared")

# Global instance
_connection_pool = DatabaseConnectionPool()

def get_pooled_database() -> SQLDatabase:
    """Get pooled database connection"""
    return _connection_pool.get_database()

def get_pooled_tools(llm) -> list:
    """Get pooled tools for LLM"""
    return _connection_pool.get_tools(llm)

def get_pooled_oracle() -> OracleDB:
    """Get pooled Oracle connection"""
    return _connection_pool.get_oracle_connection()

def clear_connection_pool():
    """Clear connection pool (for testing)"""
    _connection_pool.clear_cache()

def initialize_connection_pool_at_startup():
    """Initialize connection pool eagerly at application startup"""
    print("[Connection Pool] Initializing at application startup...")
    _connection_pool.initialize_eagerly()
    print("[Connection Pool] Startup initialization complete!")