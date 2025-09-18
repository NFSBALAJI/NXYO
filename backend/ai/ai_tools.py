import math
import types
import pandas as pd
import re
from langchain_community.tools import tool
from langchain_core.messages import ToolMessage
from langchain_core.tools import InjectedToolCallId
from langchain_core.tools.base import BaseToolkit
from typing import Annotated, List
from langgraph.types import Command, interrupt
import json
import os
import time
from backend.ai.Prompts import EDIT_FILE_TOOL_DESCRIPTION, GET_TABLE_DETAILS_TOOL_DESCRIPTION, READ_FILE_TOOL_DESCRIPTION, TODOS_TOOL_DESCRIPTION
from backend.logging.logging_config import get_component_logger
from backend.streaming.state import State, Todo
from langgraph.prebuilt import InjectedState
from langgraph_bigtool.utils import ( convert_positional_only_function_to_tool )
# Cache loaded JSON data to avoid repeated file reads
_cache = {}
_scratchpad = ""

# Simple rate limiting for column details tool
_column_details_last_call = 0
_column_details_min_interval = 0.1  # Minimum 100ms between calls

def _get_json_paths(filename):
    """Get absolute paths for JSON files, trying multiple possible locations."""
    # Get the directory where this script is located
    current_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Possible paths relative to different starting points
    possible_paths = [
        # Relative to current script location
        os.path.join(current_dir, '..', '..', 'json_data', filename),
        # Relative to project root (if running from project root)
        os.path.join('json_data', filename),
        # Relative to backend directory
        os.path.join('backend', 'json_data', filename),
        # Absolute path from project root (if we can determine it)
        os.path.join(os.getcwd(), 'json_data', filename),
    ]
    
    return possible_paths

def _load_json_once(cache_key, file_paths):
    """Load JSON file once and cache it"""
    logger = get_component_logger("_load_json_once")
    
    if cache_key not in _cache:
        logger.debug(f"Cache miss for key '{cache_key}', loading from file paths: {file_paths}")
        for path in file_paths:
            if os.path.exists(path):
                logger.info(f"Loading JSON data from path: {path}")
                try:
                    with open(path, 'r') as f:
                        _cache[cache_key] = json.load(f)
                    logger.info(f"Successfully loaded JSON data from {path}")
                    break
                except Exception as e:
                    logger.error(f"Error loading JSON from {path}: {str(e)}")
                    continue
        else:
            logger.warning(f"No valid JSON file found in paths: {file_paths}")
            _cache[cache_key] = None
    else:
        logger.debug(f"Cache hit for key '{cache_key}', using cached data")
    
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
    
    # When resumed, response will contain the user's clarification directly
    # The response is the string value from Command(resume=...)
    return str(response)

@tool
def todays_date_tool():
    """Returns today's date in YYYY-MM-DD format."""
    from datetime import datetime
    return datetime.now().strftime("%Y-%m-%d")

@tool(description=GET_TABLE_DETAILS_TOOL_DESCRIPTION)
def get_table_details_tool(table_name: str):
    # Initialize logger for this tool
    logger = get_component_logger("get_table_details_tool")
    
    # Log function entry with parameters
    logger.info(f"get_table_details_tool called with table_name='{table_name}'")
    
    try:
        paths = _get_json_paths('tables_overview.json')
        logger.debug(f"Loading table details from paths: {paths}")
        
        data = _load_json_once('_table_cache', paths)
        
        if not data:
            logger.warning(f"Table details data not found for table '{table_name}' - no data loaded from paths")
            return f"Table {table_name} not found"
        
        logger.debug(f"Successfully loaded table details data with {len(data.get('tables', []))} tables")
        
        for table in data.get("tables", []):
            if table["name"].lower() == table_name.lower():
                logger.info(f"Found table '{table_name}' in table details data")
                
                # Return minimal description, remove unnecessary words
                desc = table["description"]
                # Compress common phrases
                desc = desc.replace("This table contains", "Contains")
                desc = desc.replace("information about", "info on")
                desc = desc.replace("provides details", "details")
                
                logger.info(f"get_table_details_tool completed successfully for table '{table_name}' - returning description")
                return desc
        
        logger.warning(f"Table '{table_name}' not found in table details data")
        return f"{table_name} not found"
        
    except Exception as e:
        logger.error(f"Error in get_table_details_tool for table '{table_name}': {str(e)}", exc_info=True)
        return f"Error retrieving table details for {table_name}: {str(e)}"

@tool
def get_column_details_tool(table_name: str, column_names: List[str]):
    """Get column descriptions for multiple columns in a single call. 
    
    IMPORTANT: Always batch multiple columns from the same table in ONE call to prevent rate limiting.
    Example: get_column_details_tool("table_name", ["col1", "col2", "col3"])
    
    Args:
        table_name: Name of the table
        column_names: List of column names to get descriptions for (batch multiple columns together)
    """
    # Initialize logger for this tool
    logger = get_component_logger("get_column_details_tool")
    
    # Log function entry with parameters
    logger.info(f"get_column_details_tool called with table_name='{table_name}', column_names={column_names} (batch size: {len(column_names)})")
    
    # Validate input
    if not table_name or not isinstance(table_name, str):
        logger.error(f"Invalid table_name: {table_name} (type: {type(table_name)})")
        return "Error: table_name must be a non-empty string"
    
    if not column_names or not isinstance(column_names, list):
        logger.error(f"Invalid column_names: {column_names} (type: {type(column_names)})")
        return "Error: column_names must be a non-empty list"
    
    if len(column_names) == 0:
        logger.warning("get_column_details_tool called with empty column_names list")
        return "Error: column_names list cannot be empty. Please provide a list of column names to get descriptions for."
    
    if len(column_names) == 1:
        logger.info("Single column request - consider batching with other columns from same table for efficiency")
    
    # Simple rate limiting to prevent too many rapid calls
    global _column_details_last_call
    current_time = time.time()
    time_since_last_call = current_time - _column_details_last_call
    
    if time_since_last_call < _column_details_min_interval:
        sleep_time = _column_details_min_interval - time_since_last_call
        logger.info(f"Rate limiting: sleeping for {sleep_time:.3f}s to prevent too many rapid calls")
        time.sleep(sleep_time)
    
    _column_details_last_call = time.time()
    
    try:
        paths = _get_json_paths('table_column_details.json')
        logger.debug(f"Loading column details from paths: {paths}")
        
        data = _load_json_once('_column_cache', paths)
        
        if not data:
            logger.warning(f"Column details data not found for table '{table_name}' - no data loaded from paths")
            return f"{table_name} columns not found"
        
        logger.debug(f"Successfully loaded column details data with {len(data.get('table', []))} tables")
        
        table_found = False
        for table in data.get("table", []):
            if table["name"].lower() == table_name.lower():
                table_found = True
                logger.info(f"Found table '{table_name}' in column details data")
                
                result = {}
                
                # Check both possible keys for columns
                columns_data = table.get("columns", table.get("columns", []))
                logger.debug(f"Table '{table_name}' has {len(columns_data)} columns")
                
                cols = {col["name"].lower(): col["description"] for col in columns_data}
                logger.debug(f"Available columns in table '{table_name}': {list(cols.keys())}")
                
                found_columns = []
                not_found_columns = []
                
                for col_name in column_names:
                    if col_name.lower() in cols:
                        desc = cols.get(col_name.lower(), f"{col_name} not found")
                        # Compress descriptions
                        desc = desc.replace("This column contains", "")
                        desc = desc.replace("represents", "=")
                        desc = desc.replace("indicates", "shows")
                        result[col_name] = desc.strip()
                        found_columns.append(col_name)
                        logger.debug(f"Found column '{col_name}' with description: {desc.strip()}")
                    else:
                        result[col_name] = f"{col_name} not found in table '{table_name}'. Use sql_db_schema tool to see available columns."
                        not_found_columns.append(col_name)
                        logger.warning(f"Column '{col_name}' not found in table '{table_name}'")
                
                logger.info(f"Column lookup results for table '{table_name}': {len(found_columns)} found, {len(not_found_columns)} not found")
                if found_columns:
                    logger.info(f"Found columns: {found_columns}")
                if not_found_columns:
                    logger.warning(f"Not found columns: {not_found_columns}")
                
                result_json = json.dumps(result, separators=(',', ':'))
                logger.info(f"get_column_details_tool completed successfully for table '{table_name}' - returning {len(result)} column descriptions")
                return result_json
        
        if not table_found:
            logger.warning(f"Table '{table_name}' not found in column details data")
            return f"{table_name} not found. Use sql_db_list_tables tool to see available tables, then use sql_db_schema tool to check table structure."
            
    except Exception as e:
        logger.error(f"Error in get_column_details_tool for table '{table_name}': {str(e)}", exc_info=True)
        return f"Error retrieving column details for {table_name}: {str(e)}"

@tool
def get_multiple_table_column_details_tool(table_column_mapping: str):
    """Get column descriptions for multiple tables and columns in a single call.
    
    This tool is optimized to prevent rate limiting by batching all column requests.
    Pass a JSON string mapping tables to their columns.
    
    Example: {"table1": ["col1", "col2"], "table2": ["col3", "col4"]}
    
    Args:
        table_column_mapping: JSON string mapping table names to lists of column names
    """
    logger = get_component_logger("get_multiple_table_column_details_tool")
    
    try:
        # Input validation and cleaning
        if not table_column_mapping or not isinstance(table_column_mapping, str):
            logger.error(f"Invalid input type for table_column_mapping: {type(table_column_mapping)}")
            return "Error: table_column_mapping must be a non-empty string"
        
        # Clean the input string - remove any extra quotes or whitespace
        cleaned_mapping = table_column_mapping.strip()
        if cleaned_mapping.startswith('"') and cleaned_mapping.endswith('"'):
            # Remove outer quotes if they exist
            cleaned_mapping = cleaned_mapping[1:-1]
        
        logger.info(f"get_multiple_table_column_details_tool called with input: '{table_column_mapping}' (cleaned: '{cleaned_mapping}')")
        
        # Parse the mapping
        try:
            mapping = json.loads(cleaned_mapping)
        except json.JSONDecodeError as parse_error:
            logger.error(f"JSON decode error in get_multiple_table_column_details_tool: {str(parse_error)}")
            logger.error(f"Failed to parse: '{cleaned_mapping}'")
            return f"Error: Invalid JSON format in table_column_mapping. Please ensure it's a valid JSON object like {{\"table1\": [\"col1\", \"col2\"]}}. Error: {str(parse_error)}"
        
        if not isinstance(mapping, dict):
            logger.error(f"Parsed mapping is not a dict: {type(mapping)}")
            return "Error: table_column_mapping must be a JSON object mapping table names to column lists"
        
        logger.info(f"get_multiple_table_column_details_tool parsed {len(mapping)} tables")
        
        # Load the column details data once
        paths = _get_json_paths('table_column_details.json')
        data = _load_json_once('_column_cache', paths)
        
        if not data:
            logger.error("Column details data not found")
            return "Error: Column details data not found"
        
        results = {}
        
        # Process each table
        for table_name, column_names in mapping.items():
            if not isinstance(column_names, list):
                results[table_name] = f"Error: Column names for table '{table_name}' must be a list"
                continue
                
            table_found = False
            for table in data.get("table", []):
                if table["name"].lower() == table_name.lower():
                    table_found = True
                    
                    cols = {col["name"].lower(): col["description"] for col in table.get("columns", [])}
                    table_results = {}
                    
                    for col_name in column_names:
                        if col_name.lower() in cols:
                            desc = cols.get(col_name.lower(), f"{col_name} not found")
                            # Compress descriptions
                            desc = desc.replace("This column contains", "")
                            desc = desc.replace("represents", "=")
                            desc = desc.replace("indicates", "shows")
                            table_results[col_name] = desc.strip()
                        else:
                            table_results[col_name] = f"{col_name} not found in table '{table_name}'"
                    
                    results[table_name] = table_results
                    break
            
            if not table_found:
                results[table_name] = f"Table '{table_name}' not found"
        
        result_json = json.dumps(results, separators=(',', ':'))
        logger.info(f"get_multiple_table_column_details_tool completed successfully - processed {len(mapping)} tables")
        return result_json
        
    except Exception as e:
        logger.error(f"Unexpected error in get_multiple_table_column_details_tool: {str(e)}", exc_info=True)
        return f"Error retrieving multiple table column details: {str(e)}"
        
@tool(description=TODOS_TOOL_DESCRIPTION)
def write_todos(todos: list[Todo], tool_call_id: Annotated[str,InjectedToolCallId]) -> Command:
    return Command(
        update={
            "todos": todos,
            "messages":[ToolMessage(f"Update todo list to {todos}", tool_call_id=tool_call_id)]
        }
    )

@tool
def ls(state: Annotated[State, InjectedState]) -> list[str]:
    """List all files"""
    try:
        print(f"DEBUG: LS TOOL - State type: {type(state)}")
        print(f"DEBUG: LS TOOL - State keys: {list(state.keys()) if hasattr(state, 'keys') else 'No keys method'}")
        
        if hasattr(state, 'get'):
            files = state.get("files", {})
            print(f"DEBUG: LS TOOL - Files from state: {files}")
            return list(files.keys())
        else:
            print(f"DEBUG: LS TOOL - State is not dict-like, returning empty list")
            return []
    except Exception as e:
        print(f"DEBUG: LS TOOL - Error: {str(e)}")
        return []


@tool(description=READ_FILE_TOOL_DESCRIPTION)
def read_file(
    file_path: str,
    state: Annotated[State, InjectedState],
    offset: int = 0,
    limit: int = 2000,
) -> str:
    """Read file."""
    mock_filesystem = state.get("files", {})
    if file_path not in mock_filesystem:
        return f"Error: File '{file_path}' not found"

    # Get file content
    content = mock_filesystem[file_path]

    # Handle empty file
    if not content or content.strip() == "":
        return "System reminder: File exists but has empty contents"

    # Split content into lines
    lines = content.splitlines()

    # Apply line offset and limit
    start_idx = offset
    end_idx = min(start_idx + limit, len(lines))

    # Handle case where offset is beyond file length
    if start_idx >= len(lines):
        return f"Error: Line offset {offset} exceeds file length ({len(lines)} lines)"

    # Format output with line numbers (cat -n format)
    result_lines = []
    for i in range(start_idx, end_idx):
        line_content = lines[i]

        # Truncate lines longer than 2000 characters
        if len(line_content) > 2000:
            line_content = line_content[:2000]

        # Line numbers start at 1, so add 1 to the index
        line_number = i + 1
        result_lines.append(f"{line_number:6d}\t{line_content}")

    return "\n".join(result_lines)


def write_file(
    file_path: str,
    content: str,
    state: Annotated[State, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Write to a file."""
    files = state.get("files", {})
    files[file_path] = content
    return Command(
        update={
            "files": files,
            "messages": [
                ToolMessage(f"Updated file {file_path}", tool_call_id=tool_call_id)
            ],
        }
    )


@tool(description=EDIT_FILE_TOOL_DESCRIPTION)
def edit_file(
    file_path: str,
    old_string: str,
    new_string: str,
    state: Annotated[State, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
    replace_all: bool = False,
) -> str:
    """Write to a file."""
    mock_filesystem = state.get("files", {})
    # Check if file exists in mock filesystem
    if file_path not in mock_filesystem:
        return f"Error: File '{file_path}' not found"

    # Get current file content
    content = mock_filesystem[file_path]

    # Check if old_string exists in the file
    if old_string not in content:
        return f"Error: String not found in file: '{old_string}'"

    # If not replace_all, check for uniqueness
    if not replace_all:
        occurrences = content.count(old_string)
        if occurrences > 1:
            return f"Error: String '{old_string}' appears {occurrences} times in file. Use replace_all=True to replace all instances, or provide a more specific string with surrounding context."
        elif occurrences == 0:
            return f"Error: String not found in file: '{old_string}'"

    # Perform the replacement
    if replace_all:
        new_content = content.replace(old_string, new_string)
        replacement_count = content.count(old_string)
        result_msg = f"Successfully replaced {replacement_count} instance(s) of the string in '{file_path}'"
    else:
        new_content = content.replace(
            old_string, new_string, 1
        )  # Replace only first occurrence
        result_msg = f"Successfully replaced string in '{file_path}'"

    # Update the mock filesystem
    mock_filesystem[file_path] = new_content
    return Command(
        update={
            "files": mock_filesystem,
            "messages": [
                ToolMessage(f"Updated file {file_path}", tool_call_id=tool_call_id)
            ],
        }
    )


@tool
def get_available_columns_tool(table_name: str):
    """Get list of available columns for a table. Use this before accessing specific columns to ensure they exist."""
    # Initialize logger for this tool
    logger = get_component_logger("get_available_columns_tool")
    
    # Log function entry with parameters
    logger.info(f"get_available_columns_tool called with table_name='{table_name}'")
    
    try:
        paths = _get_json_paths('table_column_details.json')
        logger.debug(f"Loading column details from paths: {paths}")
        
        data = _load_json_once('_column_cache', paths)
        
        if not data:
            logger.warning(f"Column details data not found for table '{table_name}' - no data loaded from paths")
            return f"Table {table_name} not found"
        
        logger.debug(f"Successfully loaded column details data with {len(data.get('table', []))} tables")
        
        for table in data.get("table", []):
            if table["name"].lower() == table_name.lower():
                logger.info(f"Found table '{table_name}' in column details data")
                
                # Get all column names
                columns_data = table.get("columns", table.get("columns", []))
                column_names = [col["name"] for col in columns_data]
                
                logger.info(f"Table '{table_name}' has {len(column_names)} available columns")
                logger.debug(f"Available columns in table '{table_name}': {column_names}")
                
                # Return formatted list of columns
                result = f"Available columns in table '{table_name}':\n" + "\n".join([f"- {col}" for col in column_names])
                
                logger.info(f"get_available_columns_tool completed successfully for table '{table_name}' - returning {len(column_names)} columns")
                return result
        
        logger.warning(f"Table '{table_name}' not found in column details data")
        return f"Table {table_name} not found"
        
    except Exception as e:
        logger.error(f"Error in get_available_columns_tool for table '{table_name}': {str(e)}", exc_info=True)
        return f"Error retrieving available columns for {table_name}: {str(e)}"

@tool
def format_large_number_tool(amount: float):
    """Convert large numbers to human-readable format with appropriate suffixes (K, M, B, T).
    Only applies formatting for amounts greater than 99,999.
    
    Args:
        amount: The numeric value to format
        
    Returns:
        Human-readable formatted string (e.g., 150000 -> "150K", 2500000 -> "2.5M")
        Numbers <= 99,999 are returned as-is (e.g., 50000 -> "50000")
    """
    logger = get_component_logger("format_large_number_tool")
    logger.info(f"format_large_number_tool called with amount={amount}")
    
    try:
        # Handle negative numbers
        is_negative = amount < 0
        abs_amount = abs(amount)
        
        # Define suffixes and their corresponding values
        suffixes = [
            (1_000_000_000_000, 'T'),  # Trillion
            (1_000_000_000, 'B'),      # Billion
            (1_000_000, 'M'),          # Million
            (1_000, 'K'),              # Thousand
        ]
        
        # For numbers less than or equal to 99999, return as is
        if abs_amount <= 99999:
            formatted = str(int(amount)) if amount == int(amount) else f"{amount:.2f}".rstrip('0').rstrip('.')
            logger.info(f"Number {amount} is less than or equal to 99999, returning as-is: {formatted}")
            return formatted
        
        # Find the appropriate suffix
        for threshold, suffix in suffixes:
            if abs_amount >= threshold:
                # Calculate the scaled value
                scaled_value = amount / threshold
                
                # Format with up to 2 decimal places, removing trailing zeros
                if scaled_value == int(scaled_value):
                    formatted = f"{int(scaled_value)}{suffix}"
                else:
                    formatted = f"{scaled_value:.2f}".rstrip('0').rstrip('.') + suffix
                
                logger.info(f"Formatted {amount} to {formatted}")
                return formatted
        
        # Fallback (should not reach here for numbers > 99999)
        formatted = str(int(amount)) if amount == int(amount) else f"{amount:.2f}".rstrip('0').rstrip('.')
        logger.info(f"Fallback formatting for {amount}: {formatted}")
        return formatted
        
    except Exception as e:
        logger.error(f"Error in format_large_number_tool for amount {amount}: {str(e)}", exc_info=True)
        return f"Error formatting number {amount}: {str(e)}"

class InternalToolkit(BaseToolkit):
    """Internal tools for database operations."""
    
    def get_tools(self):
        return [todays_date_tool, write_todos, ls, read_file, edit_file, human_clarification_tool, format_large_number_tool]

@tool
def add(a: float, b: float):
    """Add two numbers (supports int, float, and other numeric types)"""
    print(f"DEBUG: ADD TOOL : {a} + {b}")
    return a + b

@tool
def subtract(a: float, b: float):
    """Subtract two numbers (supports int, float, and other numeric types)"""
    print(f"DEBUG: SUBTRACT TOOL : {a} - {b}")
    return a - b

@tool
def multiply(a: float, b: float):
    """Multiply two numbers (supports int, float, and other numeric types)"""
    print(f"DEBUG: MULTIPLY TOOL : {a} * {b}")
    return a * b

@tool
def divide(a: float, b: float):
    """Divide two numbers (supports int, float, and other numeric types)"""
    print(f"DEBUG: DIVIDE TOOL : {a} / {b}")
    return a / b

@tool
def percent(a: float, b: float):
    """Calculate the percentage of two numbers (supports int, float, and other numeric types)"""
    print(f"DEBUG: PERCENT TOOL : {a} / {b} * 100")
    return (a / b) * 100

@tool
def average(list: list[float]):
    """Calculate the average of a list of numbers (supports int, float, and other numeric types)"""
    print(f"DEBUG: AVERAGE TOOL : {list}")
    return sum(list) / len(list)

@tool
def add_all(list: list[float]):
    """Add all numbers in a list (supports int, float, and other numeric types)"""
    print(f"DEBUG: ADD_ALL TOOL : {list}")
    return sum(list)

@tool
def max(list: list[float]):
    """Find the maximum number in a list (supports int, float, and other numeric types)"""
    print(f"DEBUG: MAX TOOL : {list}")
    return max(list)

@tool
def min(list: list[float]):
    """Find the minimum number in a list (supports int, float, and other numeric types)"""
    return min(list)

class MathsToolkit(BaseToolkit):
    """Maths toolkit"""
    def get_tools(self):
        maths_tools = [add, subtract, multiply, divide, percent, average, add_all, max, min]
        return maths_tools

@tool
def markdown_table_operations_tool(table: str, filter: str = "", sort: str = "", limit: int = 0) -> str:
    """
    Filter and sort a markdown table by converting it to a pandas DataFrame.
    
    Args:
        table: Markdown table as a string
        filter: Filter criteria in format "column:value" or "column:operator:value" (e.g., "age:>25", "name:contains:John")
        sort: Sort criteria in format "column:asc" or "column:desc" (e.g., "name:asc", "age:desc")
        limit: Maximum number of rows to return (0 means no limit)
    
    Returns:
        Filtered, sorted, and limited markdown table as a string
    """
    try:
        # Parse markdown table into pandas DataFrame
        lines = table.strip().split('\n')
        
        # Find the table header (line with | separators)
        header_line = None
        separator_line = None
        data_start_idx = 0
        
        for i, line in enumerate(lines):
            if '|' in line and not line.strip().startswith('|---'):
                if header_line is None:
                    header_line = line
                    data_start_idx = i + 1
                elif separator_line is None and '---' in line:
                    separator_line = line
                    data_start_idx = i + 1
                elif separator_line is not None:
                    break
        
        if header_line is None:
            return "Error: No valid markdown table found"
        
        # Extract column names
        columns = [col.strip() for col in header_line.split('|') if col.strip()]
        
        # Extract data rows
        data_rows = []
        for line in lines[data_start_idx:]:
            if '|' in line and line.strip():
                row = [cell.strip() for cell in line.split('|') if cell.strip()]
                if len(row) == len(columns):
                    data_rows.append(row)
        
        # Create DataFrame
        df = pd.DataFrame(data_rows, columns=columns)
        
        # Apply filters if specified
        if filter.strip():
            filter_parts = filter.split(':')
            if len(filter_parts) >= 2:
                column = filter_parts[0].strip()
                if column not in df.columns:
                    return f"Error: Column '{column}' not found in table. Available columns: {list(df.columns)}"
                
                if len(filter_parts) == 2:
                    # Simple equality filter: column:value
                    value = filter_parts[1].strip()
                    df = df[df[column].astype(str).str.contains(value, case=False, na=False)]
                elif len(filter_parts) == 3:
                    # Operator filter: column:operator:value
                    operator = filter_parts[1].strip()
                    value = filter_parts[2].strip()
                    
                    # Try to convert to numeric for numeric operations
                    try:
                        df[column] = pd.to_numeric(df[column], errors='ignore')
                        value = float(value)
                    except:
                        pass
                    
                    if operator == '>':
                        df = df[df[column] > value]
                    elif operator == '>=':
                        df = df[df[column] >= value]
                    elif operator == '<':
                        df = df[df[column] < value]
                    elif operator == '<=':
                        df = df[df[column] <= value]
                    elif operator == '==':
                        df = df[df[column] == value]
                    elif operator == '!=':
                        df = df[df[column] != value]
                    elif operator == 'contains':
                        df = df[df[column].astype(str).str.contains(value, case=False, na=False)]
                    elif operator == 'not_contains':
                        df = df[~df[column].astype(str).str.contains(value, case=False, na=False)]
                    else:
                        return f"Error: Unsupported operator '{operator}'. Supported: >, >=, <, <=, ==, !=, contains, not_contains"
        
        # Apply sorting if specified
        if sort.strip():
            sort_parts = sort.split(':')
            if len(sort_parts) == 2:
                column = sort_parts[0].strip()
                direction = sort_parts[1].strip().lower()
                
                if column not in df.columns:
                    return f"Error: Column '{column}' not found in table. Available columns: {list(df.columns)}"
                
                if direction not in ['asc', 'desc']:
                    return f"Error: Sort direction must be 'asc' or 'desc', got '{direction}'"
                
                # Try to convert to numeric for proper sorting
                try:
                    df[column] = pd.to_numeric(df[column], errors='ignore')
                except:
                    pass
                
                df = df.sort_values(by=column, ascending=(direction == 'asc'))
            else:
                return f"Error: Sort format should be 'column:asc' or 'column:desc', got '{sort}'"
        
        # Apply limit if specified
        if limit > 0:
            df = df.head(limit)
        
        # Convert back to markdown table
        if df.empty:
            return "No data matches the filter criteria."
        
        # Create markdown table
        markdown_lines = []
        
        # Header
        header = '| ' + ' | '.join(df.columns) + ' |'
        markdown_lines.append(header)
        
        # Separator
        separator = '|' + '|'.join([' --- ' for _ in df.columns]) + '|'
        markdown_lines.append(separator)
        
        # Data rows
        for _, row in df.iterrows():
            data_row = '| ' + ' | '.join([str(cell) for cell in row.values]) + ' |'
            markdown_lines.append(data_row)
        result = '\n'.join(markdown_lines)
        print(f"DEBUG: MARKDOWN TABLE OPERATIONS TOOL : {result}")
        return result
        
    except Exception as e:
        return f"Error processing table: {str(e)}"

@tool
def get_value_from_markdown_table_tool(table: str, column: str, row: int):
    """
    Extract a value from a markdown table by column name and row number.
    
    Args:
        table (str): The markdown table as a string
        column (str): The name of the column to extract from
        row (int): The row number (1-indexed) to extract from
        
    Returns:
        str: The value in format "column_name[row_num]: value" or error message
    """
    try:
        # Split the table into lines and filter out empty lines
        lines = [line.strip() for line in table.split('\n') if line.strip()]
        
        if len(lines) < 2:
            return "Error: Table must have at least a header and one data row"
        
        # Find the header row (usually the first line with |)
        header_line = None
        header_index = 0
        
        for i, line in enumerate(lines):
            if '|' in line and not line.startswith('|---'):
                header_line = line
                header_index = i
                break
        
        if not header_line:
            return "Error: No valid header row found in table"
        
        # Parse header to get column names and positions
        header_cells = [cell.strip() for cell in header_line.split('|') if cell.strip()]
        
        # Find the column index
        try:
            column_index = header_cells.index(column)
        except ValueError:
            available_columns = ', '.join(header_cells)
            return f"Error: Column '{column}' not found. Available columns: {available_columns}"
        
        # Calculate data row index (accounting for header and separator rows)
        # Skip separator rows (lines that start with |---)
        data_rows = []
        for i in range(header_index + 1, len(lines)):
            line = lines[i]
            if '|' in line and not line.startswith('|---'):
                data_rows.append(line)
        
        if row < 1 or row > len(data_rows):
            return f"Error: Row number {row} is out of range. Table has {len(data_rows)} data rows"
        
        # Get the data row (convert to 0-indexed)
        data_row = data_rows[row - 1]
        data_cells = [cell.strip() for cell in data_row.split('|') if cell.strip()]
        
        if column_index >= len(data_cells):
            return f"Error: Column index {column_index} is out of range for row {row}"
        
        # Extract the value
        value = data_cells[column_index]
        
        # Return in the requested format
        return f"{column}[{row}]: {value}"
        
    except Exception as e:
        return f"Error processing table: {str(e)}"