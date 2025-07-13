from langchain_community.tools import tool
from langchain_core.tools.base import BaseToolkit
from typing import List
from langgraph.types import interrupt
import json
import os

# Cache loaded JSON data to avoid repeated file reads
_cache = {}
_scratchpad = ""

def _load_json_once(cache_key, file_paths):
    """Load JSON file once and cache it"""
    if cache_key not in _cache:
        for path in file_paths:
            if os.path.exists(path):
                with open(path, 'r') as f:
                    _cache[cache_key] = json.load(f)
                break
        else:
            _cache[cache_key] = None
    return _cache[cache_key]

# Define tools as standalone functions
@tool
def human_clarification_tool(question: str):
    """Get clarification from user for ambiguous questions."""
    # Interrupt the workflow to request human clarification
    response = interrupt({
        "type": "human_clarification", 
        "question": question,
        "message": f"Need clarification: {question}"
    })
    
    # When resumed, response will contain the user's clarification
    # The response should be a dict with clarification from Command(resume=...)
    if isinstance(response, dict):
        if "clarification" in response:
            return response["clarification"]
        elif "type" in response and response["type"] == "accept" and "clarification" in response:
            return response["clarification"]
    elif isinstance(response, str):
        # Handle case where clarification is provided directly as string
        return response
    else:
        # Fallback - return the response as-is
        return str(response)

@tool
def todays_date_tool():
    """Returns today's date in YYYY-MM-DD format."""
    from datetime import datetime
    return datetime.now().strftime("%Y-%m-%d")

@tool
def get_table_details_tool(table_name: str):
    """Get table description. Use for table info."""
    paths = ['json_data/tables_overview.json', 'backend/json_data/tables_overview.json']
    data = _load_json_once('_table_cache', paths)
    
    if not data:
        return f"Table {table_name} not found"
    
    for table in data.get("tables", []):
        if table["name"].lower() == table_name.lower():
            # Return minimal description, remove unnecessary words
            desc = table["description"]
            # Compress common phrases
            desc = desc.replace("This table contains", "Contains")
            desc = desc.replace("information about", "info on")
            desc = desc.replace("provides details", "details")
            return desc
    
    return f"{table_name} not found"

@tool
def get_column_details_tool(table_name: str, column_names: List[str]):
    """Get column descriptions. Specify table_name and column_names list."""
    paths = ['json_data/table_column_details.json', 'backend/json_data/table_column_details.json']
    data = _load_json_once('_column_cache', paths)
    
    if not data:
        return f"{table_name} columns not found"
    
    for table in data.get("table", []):
        if table["name"].lower() == table_name.lower():
            result = {}
            
            # Check both possible keys for columns
            columns_data = table.get("columns", table.get("columns", []))
            cols = {col["name"].lower(): col["description"] for col in columns_data}
            
            for col_name in column_names:
                desc = cols.get(col_name.lower(), f"{col_name} not found")
                # Compress descriptions
                desc = desc.replace("This column contains", "")
                desc = desc.replace("represents", "=")
                desc = desc.replace("indicates", "shows")
                result[col_name] = desc.strip()
            
            return json.dumps(result, separators=(',', ':'))
    
    return f"{table_name} not found"

class InternalToolkit(BaseToolkit):
    """Internal tools for database operations."""
    
    def get_tools(self):
        return [human_clarification_tool, todays_date_tool, get_table_details_tool, get_column_details_tool]
