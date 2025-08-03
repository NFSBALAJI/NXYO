#!/usr/bin/env python3
"""
Debug script to identify and fix the table1 error issue
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.ai.ai_tools import get_multiple_table_column_details_tool, get_column_details_tool
import json

def test_table_tools():
    """Test the table tools to identify the issue"""
    print("Testing table tools...")
    
    # Test 1: Valid JSON input
    print("\n=== Test 1: Valid JSON input ===")
    valid_input = '{"ezx_attorney_revenue_v": ["collection_amount", "matter_status"]}'
    try:
        result = get_multiple_table_column_details_tool(valid_input)
        print(f"Result: {result[:200]}...")
    except Exception as e:
        print(f"Error: {e}")
    
    # Test 2: Double-quoted string input (the problematic case)
    print("\n=== Test 2: Double-quoted string input ===")
    problematic_input = '"table1"'
    try:
        result = get_multiple_table_column_details_tool(problematic_input)
        print(f"Result: {result}")
    except Exception as e:
        print(f"Error: {e}")
    
    # Test 3: Single table column details
    print("\n=== Test 3: Single table column details ===")
    try:
        result = get_column_details_tool("ezx_attorney_revenue_v", ["collection_amount", "matter_status"])
        print(f"Result: {result[:200]}...")
    except Exception as e:
        print(f"Error: {e}")
    
    # Test 4: Invalid input types
    print("\n=== Test 4: Invalid input types ===")
    test_cases = [
        None,
        "",
        "invalid json",
        '{"table1": "not_a_list"}',
        '{"table1": []}',
    ]
    
    for i, test_input in enumerate(test_cases):
        print(f"\nTest 4.{i+1}: {test_input}")
        try:
            result = get_multiple_table_column_details_tool(test_input)
            print(f"Result: {result}")
        except Exception as e:
            print(f"Error: {e}")

def check_json_files():
    """Check if JSON files exist and are valid"""
    print("\n=== Checking JSON files ===")
    
    json_files = [
        'json_data/table_column_details.json',
        'backend/json_data/table_column_details.json',
        'json_data/tables_overview.json',
        'backend/json_data/tables_overview.json'
    ]
    
    for file_path in json_files:
        print(f"\nChecking: {file_path}")
        if os.path.exists(file_path):
            try:
                with open(file_path, 'r') as f:
                    data = json.load(f)
                print(f"✓ File exists and is valid JSON")
                if 'table' in data:
                    print(f"  - Contains {len(data['table'])} tables")
                elif 'tables' in data:
                    print(f"  - Contains {len(data['tables'])} tables")
            except Exception as e:
                print(f"✗ File exists but invalid JSON: {e}")
        else:
            print(f"✗ File does not exist")

if __name__ == "__main__":
    print("Debug script for table1 error")
    print("=" * 50)
    
    check_json_files()
    test_table_tools()
    
    print("\n" + "=" * 50)
    print("Debug complete") 