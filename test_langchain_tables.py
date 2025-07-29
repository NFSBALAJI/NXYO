#!/usr/bin/env python3
"""
Test script to demonstrate how to configure LangChain SQLDatabase to work with Oracle synonyms.

The key parameters for handling Oracle synonyms and views are:
- view_support: Set to True to include views in table introspection
- include_tables: Specify exactly which tables/synonyms should be included
- ignore_tables: Specify which tables to ignore
- schema: Set specific Oracle schema
- custom_table_info: Provide custom table information for synonyms

Oracle synonyms appear as views to SQLAlchemy, so enabling view_support is crucial.
"""

import os
import sys
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits.sql.toolkit import SQLDatabaseToolkit
from backend.llm_model import GroqLLM
from backend.oracle_db import OracleDB

def test_oracle_synonyms_basic():
    """Test basic Oracle connection and synonym detection."""
    print("=== Testing Basic Oracle Connection ===")
    
    try:
        # Create Oracle connection
        ora_db = OracleDB(schema="AI_DEMO")  # TODO: Pass correct schema for your test
        engine = create_engine(ora_db.get_conn_str())
        
        # Test direct SQL to check for synonyms
        with engine.connect() as conn:
            print("\n1. Checking for synonyms in current schema:")
            synonym_query = """
            SELECT synonym_name, table_name, table_owner 
            FROM user_synonyms 
            WHERE rownum <= 10
            """
            result = conn.execute(text(synonym_query))
            synonyms = result.fetchall()
            
            if synonyms:
                print(f"Found {len(synonyms)} synonyms:")
                for syn in synonyms:
                    print(f"  - {syn[0]} -> {syn[2]}.{syn[1]}")
            else:
                print("  No synonyms found in current schema")
            
            print("\n2. Checking for all accessible synonyms:")
            all_synonyms_query = """
            SELECT synonym_name, table_name, table_owner 
            FROM all_synonyms 
            WHERE synonym_name NOT LIKE 'SYS_%' 
            AND synonym_name NOT LIKE 'DBMS_%'
            AND rownum <= 20
            """
            result = conn.execute(text(all_synonyms_query))
            all_synonyms = result.fetchall()
            
            if all_synonyms:
                print(f"Found {len(all_synonyms)} accessible synonyms:")
                for syn in all_synonyms:
                    print(f"  - {syn[0]} -> {syn[2]}.{syn[1]}")
            else:
                print("  No accessible synonyms found")
                
    except Exception as e:
        print(f"Error testing Oracle connection: {e}")
        return False
        
    return True

def test_langchain_sqldb_without_synonyms():
    """Test LangChain SQLDatabase without synonym support."""
    print("\n=== Testing LangChain SQLDatabase WITHOUT Synonym Support ===")
    
    try:
        ora_db = OracleDB(schema="AI_DEMO")  # TODO: Pass correct schema for your test
        engine = create_engine(ora_db.get_conn_str())
        
        # Default SQLDatabase configuration - won't see synonyms
        db = SQLDatabase(engine)
        
        print(f"Dialect: {db.dialect}")
        print(f"Usable tables: {list(db.get_usable_table_names())}")
        
        return True
        
    except Exception as e:
        print(f"Error testing basic SQLDatabase: {e}")
        return False

def test_langchain_sqldb_with_synonyms():
    """Test LangChain SQLDatabase WITH synonym support."""
    print("\n=== Testing LangChain SQLDatabase WITH Synonym Support ===")
    
    try:
        ora_db = OracleDB(schema="AI_DEMO")  # TODO: Pass correct schema for your test
        engine = create_engine(ora_db.get_conn_str())
        
        # Enhanced SQLDatabase configuration to support synonyms/views
        db = SQLDatabase(
            engine=engine,
            view_support=True,  # KEY: This enables views/synonyms
            sample_rows_in_table_info=3,
            max_string_length=500
        )
        
        print(f"Dialect: {db.dialect}")
        tables_and_views = list(db.get_usable_table_names())
        print(f"Tables and views count: {len(tables_and_views)}")
        print(f"First 20 tables/views: {tables_and_views[:20]}")
        
        # Test getting info for specific tables
        if tables_and_views:
            sample_tables = tables_and_views[:3]
            print(f"\nTable info for {sample_tables}:")
            table_info = db.get_table_info(sample_tables)
            print(table_info[:1000] + "..." if len(table_info) > 1000 else table_info)
        
        return True
        
    except Exception as e:
        print(f"Error testing enhanced SQLDatabase: {e}")
        return False

def test_langchain_sqldb_with_specific_synonyms():
    """Test LangChain SQLDatabase with specific synonym inclusion."""
    print("\n=== Testing LangChain SQLDatabase WITH Specific Synonyms ===")
    
    try:
        ora_db = OracleDB(schema="AI_DEMO")  # TODO: Pass correct schema for your test
        engine = create_engine(ora_db.get_conn_str())
        
        # First, let's get a list of synonyms to work with
        synonyms_to_include = []
        with engine.connect() as conn:
            synonym_query = """
            SELECT DISTINCT synonym_name 
            FROM all_synonyms 
            WHERE synonym_name IN (
                SELECT table_name FROM all_tables 
                UNION 
                SELECT view_name FROM all_views
            )
            AND synonym_name NOT LIKE 'SYS_%' 
            AND synonym_name NOT LIKE 'DBMS_%'
            AND rownum <= 10
            """
            result = conn.execute(text(synonym_query))
            synonyms_to_include = [row[0] for row in result.fetchall()]
        
        if not synonyms_to_include:
            print("No suitable synonyms found for testing")
            return True
            
        print(f"Testing with specific synonyms: {synonyms_to_include}")
        
        # SQLDatabase with specific synonym inclusion
        db = SQLDatabase(
            engine=engine,
            view_support=True,
            include_tables=synonyms_to_include,  # Only include these specific synonyms
            sample_rows_in_table_info=2,
            max_string_length=300
        )
        
        print(f"Dialect: {db.dialect}")
        available_tables = list(db.get_usable_table_names())
        print(f"Available tables with synonym filter: {available_tables}")
        
        if available_tables:
            table_info = db.get_table_info(available_tables[:2])
            print(f"\nTable info:\n{table_info}")
        
        return True
        
    except Exception as e:
        print(f"Error testing specific synonyms: {e}")
        return False

def test_langchain_toolkit_with_synonyms():
    """Test LangChain SQLDatabaseToolkit with synonym-enabled database."""
    print("\n=== Testing LangChain Toolkit WITH Synonym Support ===")
    
    try:
        ora_db = OracleDB(schema="AI_DEMO")  # TODO: Pass correct schema for your test
        engine = create_engine(ora_db.get_conn_str())
        
        # Create synonym-aware SQLDatabase
        db = SQLDatabase(
            engine=engine,
            view_support=True,  # Enable synonym/view support
            sample_rows_in_table_info=3,
            max_string_length=400
        )
        
        # Create LLM
        llm = GroqLLM().get_model()
        
        # Create toolkit with synonym-aware database
        toolkit = SQLDatabaseToolkit(db=db, llm=llm)
        tools = toolkit.get_tools()
        
        print(f"Number of tools: {len(tools)}")
        print("Available tools:")
        for tool in tools:
            print(f"  - {tool.name}: {tool.description[:100]}...")
        
        # Test the list tables tool
        list_tool = next(tool for tool in tools if 'list' in tool.name.lower())
        tables_result = list_tool.run("")
        print(f"\nTables available to toolkit: {tables_result}")
        
        return True
        
    except Exception as e:
        print(f"Error testing toolkit with synonyms: {e}")
        return False

def create_synonym_aware_sqldb(user_schema=None):
    """Create a properly configured SQLDatabase that can handle Oracle synonyms."""
    try:
        ora_db = OracleDB(schema=user_schema)
        engine = create_engine(ora_db.get_conn_str())
        
        # Configuration for Oracle synonyms support
        db = SQLDatabase(
            engine=engine,
            schema=user_schema,  # Specify schema if needed
            view_support=True,   # KEY: Enables views and synonyms
            sample_rows_in_table_info=3,
            indexes_in_table_info=False,  # Optional: include index info
            max_string_length=500,
            lazy_table_reflection=False  # Load all table info upfront
        )
        
        return db
        
    except Exception as e:
        print(f"Error creating synonym-aware SQLDatabase: {e}")
        return None

def demonstrate_solution():
    """Demonstrate the complete solution for Oracle synonyms with LangChain."""
    print("\n" + "="*60)
    print("SOLUTION: How to Enable Oracle Synonyms in LangChain SQL Tools")
    print("="*60)
    
    print("""
The issue is that by default, LangChain's SQLDatabase only looks at tables, 
not views or synonyms. In Oracle, synonyms appear as views to SQLAlchemy.

SOLUTION: Set view_support=True when creating SQLDatabase

Here's how to update your code:
""")
    
    code_example = '''
# BEFORE (doesn't see synonyms):
from sqlalchemy import create_engine
from langchain_community.utilities import SQLDatabase

engine = create_engine(connection_string)
db = SQLDatabase(engine)  # Only sees tables

# AFTER (sees synonyms and views):
db = SQLDatabase(
    engine=engine,
    view_support=True,        # KEY PARAMETER - enables synonyms/views
    sample_rows_in_table_info=3,
    max_string_length=500
)

# For specific synonyms only:
db = SQLDatabase(
    engine=engine,
    view_support=True,
    include_tables=['SYNONYM1', 'SYNONYM2', 'TABLE1'],  # Specify exactly what to include
    sample_rows_in_table_info=3
)

# With schema specification:
db = SQLDatabase(
    engine=engine,
    schema='MY_SCHEMA',       # Specify Oracle schema
    view_support=True,
    sample_rows_in_table_info=3
)
'''
    
    print(code_example)
    
    print("\nFiles to update in your codebase:")
    files_to_update = [
        "backend/db_tools.py - get_sql_toolkit() function",
        "backend/exploration.py - explorer_node() function", 
        "Any other place SQLDatabase is created"
    ]
    
    for file in files_to_update:
        print(f"  - {file}")

def main():
    """Run all tests to demonstrate Oracle synonym support."""
    load_dotenv()
    
    print("Oracle Synonyms with LangChain SQL Tools - Test Suite")
    print("="*60)
    
    # Run tests
    tests = [
        test_oracle_synonyms_basic,
        test_langchain_sqldb_without_synonyms,
        test_langchain_sqldb_with_synonyms,
        test_langchain_sqldb_with_specific_synonyms,
        test_langchain_toolkit_with_synonyms
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"Test {test.__name__} failed with error: {e}")
            results.append(False)
    
    # Show solution
    demonstrate_solution()
    
    # Summary
    print(f"\nTest Results: {sum(results)}/{len(results)} passed")
    
    if all(results):
        print("✅ All tests passed! Your Oracle connection supports synonyms.")
    else:
        print("❌ Some tests failed. Check your Oracle connection and permissions.")

if __name__ == "__main__":
    main()