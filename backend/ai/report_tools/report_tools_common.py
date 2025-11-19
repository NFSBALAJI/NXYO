"""
Common functionality shared across all report tool modules.

This module contains shared functions, imports, and utilities used by
firm_outstanding.py, firm_performance.py, operations.py, and employee_dashboard.py
to avoid code duplication.
"""

from typing import Optional, Set
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.logging.logging_config import get_component_logger
from backend.user_management.user_connection_pool import get_user_pooled_oracle
from backend.ai.report_tools.filter_utils import create_query_executor
from backend.ai.report_tools.dashboard_reports_catalog import DashboardReportsCatalog
import re

# Load dashboard reports catalog (JSON-backed)
reports_catalog = DashboardReportsCatalog()

# Create the generic query executor
query_executor = create_query_executor()


def _parse_fields_to_set(fields_str: str) -> Set[str]:
    """Parse comma/newline separated fields string into a set of field names."""
    import logging
    logger = logging.getLogger(__name__)
    
    logger.info(f"Parsing fields string: '{fields_str}'")
    tokens = re.split(r"[\n,]+", fields_str or "")
    fields: Set[str] = set()
    for token in tokens:
        t = token.strip().upper()
        if not t:
            continue
        # keep only likely column-like tokens (A-Z, 0-9, _)
        if re.match(r"^[A-Z0-9_]+$", t):
            fields.add(t)
            logger.debug(f"Added field: {t}")
        else:
            logger.debug(f"Skipped token (doesn't match pattern): {t}")
    logger.info(f"Parsed fields set: {fields}")
    return fields


def _extract_column_aliases_from_query(query: str) -> Set[str]:
    """
    Extract column aliases from a SELECT query.
    
    This function parses the SELECT clause to find all column aliases (columns with AS alias_name).
    It handles various formats:
    - column AS alias
    - alias = column
    - column alias (without AS)
    - column_name (implicit alias)
    
    Args:
        query: SQL SELECT query string
        
    Returns:
        Set of column alias names (uppercase)
    """
    import logging
    logger = logging.getLogger(__name__)
    
    column_aliases: Set[str] = set()
    
    if not query or not query.strip():
        return column_aliases
    
    try:
        # Find the SELECT clause
        query_upper = query.upper()
        select_pos = query_upper.find("SELECT")
        if select_pos == -1:
            return column_aliases
        
        # Find FROM clause to determine end of SELECT list
        from_pos = query_upper.find("FROM", select_pos)
        if from_pos == -1:
            return column_aliases
        
        # Extract SELECT clause (between SELECT and FROM)
        select_clause = query[select_pos + 6:from_pos].strip()
        
        # Handle DISTINCT keyword
        if select_clause.upper().startswith("DISTINCT"):
            select_clause = select_clause[8:].strip()
        
        # Split by comma, but be careful with nested functions/parentheses
        # Use a simple approach: split on commas that are not inside parentheses
        columns = []
        current_col = ""
        paren_depth = 0
        
        for char in select_clause:
            if char == '(':
                paren_depth += 1
                current_col += char
            elif char == ')':
                paren_depth -= 1
                current_col += char
            elif char == ',' and paren_depth == 0:
                if current_col.strip():
                    columns.append(current_col.strip())
                current_col = ""
            else:
                current_col += char
        
        # Don't forget the last column
        if current_col.strip():
            columns.append(current_col.strip())
        
        # Extract alias from each column expression
        for col_expr in columns:
            col_expr_upper = col_expr.upper().strip()
            
            # Skip empty expressions
            if not col_expr_upper:
                continue
            
            # Pattern 1: column AS alias
            # Match "AS alias" at the end, allowing for whitespace
            as_match = re.search(r'\bAS\s+([A-Z0-9_]+)\s*$', col_expr_upper)
            if as_match:
                alias = as_match.group(1).strip().upper()
                if alias and re.match(r"^[A-Z0-9_]+$", alias):
                    column_aliases.add(alias)
                    logger.debug(f"Extracted alias (AS pattern): {alias}")
                continue
            
            # Pattern 2: alias = column (Oracle style)
            equals_match = re.search(r'^([A-Z0-9_]+)\s*=\s*.+$', col_expr_upper)
            if equals_match:
                alias = equals_match.group(1).strip().upper()
                if alias and re.match(r"^[A-Z0-9_]+$", alias):
                    column_aliases.add(alias)
                    logger.debug(f"Extracted alias (= pattern): {alias}")
                continue
            
            # Pattern 3: column alias (without AS)
            # Look for a simple identifier at the end (not part of a function)
            simple_alias_match = re.search(r'([A-Z0-9_]+)\s*$', col_expr_upper)
            if simple_alias_match:
                # Check if it's not just part of the expression (heuristic: if it looks like a function call, skip)
                potential_alias = simple_alias_match.group(1).strip().upper()
                # Only accept if the expression contains some operators or functions (indicating it's not just a column name)
                if re.search(r'[+\-*/()]', col_expr_upper):
                    if potential_alias and re.match(r"^[A-Z0-9_]+$", potential_alias):
                        column_aliases.add(potential_alias)
                        logger.debug(f"Extracted alias (simple pattern): {potential_alias}")
                else:
                    # If it's just a simple column name without AS, use it as the alias
                    if potential_alias and re.match(r"^[A-Z0-9_]+$", potential_alias):
                        column_aliases.add(potential_alias)
                        logger.debug(f"Extracted alias (column name): {potential_alias}")
        
        logger.info(f"Extracted {len(column_aliases)} column aliases from query: {sorted(column_aliases)}")
        
    except Exception as e:
        logger.warning(f"Error extracting column aliases from query: {e}")
    
    return column_aliases


def _get_available_fields_for_report(report_name: str) -> Set[str]:
    """Get available fields for a report from the catalog."""
    try:
        raw_fields = reports_catalog.get_available_fields_by_report_name(report_name)
        return _parse_fields_to_set(raw_fields) if raw_fields else set()
    except Exception:
        return set()


def _get_default_query_for_report(report_name: str) -> str:
    """Get default query for a report from the catalog."""
    try:
        return reports_catalog.get_report_query_by_report_name(report_name) or ''
    except Exception:
        return ''


def _execute_report_query(report_name: str, filters: str, state: Annotated[dict, InjectedState], aggregation_instructions: str = "", ordering_instructions: str = "", limit_instructions: str = ""):
    """
    Generic helper function to execute any report query with filters and optional aggregation.
    
    Args:
        report_name: Name of the report as defined in the catalog
        filters: JSON filter string
        state: Injected state containing user context
        aggregation_instructions: JSON string with aggregation instructions (optional)
        ordering_instructions: JSON string with ordering instructions (optional)
        limit_instructions: JSON string with limit instructions (optional)
        
    Returns:
        Query results (raw or aggregated) or error message
    """
    logger = get_component_logger(f"execute_report_{report_name.lower().replace(' ', '_')}")
    
    if not state:
        logger.error("No state provided")
        return "Error: No state provided"
    
    user_id = state.get('user_id')
    thread_id = state.get('thread_id')
    schema = getattr(state, 'schema', None)
    
    if not user_id:
        logger.error("user_id not found in state")
        return "Error: user_id not found in state"
    
    logger = get_component_logger(f"execute_report_{report_name.lower().replace(' ', '_')}", 
                                 thread_id=thread_id, user_id=user_id)
    
    # Get connection
    connection = get_user_pooled_oracle(user_id)
    
    # Get report details from catalog
    default_query = _get_default_query_for_report(report_name)
    available_fields = _get_available_fields_for_report(report_name)
    view_name = reports_catalog.get_view_name_by_report_name(report_name)
    
    # Extract column aliases from the query and merge with filterable fields
    # This ensures calculated columns like TOTAL_BILLED_AMOUNT are available for ordering
    if default_query:
        query_column_aliases = _extract_column_aliases_from_query(default_query)
        available_fields = available_fields.union(query_column_aliases)
        logger.info(f"Report {report_name} - merged fields (filterable + query columns): {sorted(available_fields)}")
    
    # Debug logging for field retrieval
    logger.info(f"Report {report_name} - available_fields: {sorted(available_fields)}")
    logger.info(f"Report {report_name} - view_name: {view_name}")
    logger.info(f"Report {report_name} - filters provided: {filters}")
    
    if not default_query:
        logger.error(f"No default query found for report: {report_name}")
        return f"Error: No default query found for report: {report_name}"
    
    # Execute the query with filters
    try:
        # Log the filters being passed for debugging
        if filters:
            logger.info(f"Executing report {report_name} with filters: {filters}")
        else:
            logger.info(f"Executing report {report_name} without filters")
            
        result = query_executor(
            filters=filters,
            connection=connection,
            logger=logger,
            schema=schema,
            query=default_query,
            allowed_fields=available_fields,
            override_view_name=view_name,
            ordering_instructions=ordering_instructions,
            limit_instructions=limit_instructions
        )
        
        # Parse JSON string result to list for processing
        if isinstance(result, str):
            try:
                import json
                parsed_result = json.loads(result)
                logger.info(f"Report {report_name} returned {len(parsed_result)} rows")
                
                # Apply aggregation if instructions provided
                if aggregation_instructions and aggregation_instructions.strip():
                    try:
                        from backend.ai.report_tools.data_aggregation_utils import aggregate_report_data
                        logger.info(f"Applying aggregation to {len(parsed_result)} rows: {aggregation_instructions}")
                        # Pass ordering_instructions to aggregation so it can be applied after aggregation
                        aggregated_result = aggregate_report_data(
                            parsed_result, 
                            aggregation_instructions, 
                            report_name,
                            ordering_instructions=ordering_instructions
                        )
                        
                        if isinstance(aggregated_result, list):
                            logger.info(f"Aggregation reduced data to after aggregation : {aggregated_result} ")
                            return aggregated_result  # Return raw JSON data for LLM processing
                        else:
                            # Error in aggregation
                            logger.error(f"Aggregation failed: {aggregated_result}")
                            return f"Aggregation error: {aggregated_result}"
                            
                    except Exception as e:
                        logger.error(f"Error during aggregation: {e}")
                        # Fall back to original result
                        return parsed_result  # Return raw JSON data for LLM processing
                
                return parsed_result  # Return raw JSON data for LLM processing
                
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON result: {e}")
                return result  # Return original string if JSON parsing fails
        elif isinstance(result, list):
            logger.info(f"Report {report_name} returned {len(result)} rows")
            
            # Apply aggregation if instructions provided
            if aggregation_instructions and aggregation_instructions.strip():
                try:
                    from backend.ai.report_tools.data_aggregation_utils import aggregate_report_data
                    logger.info(f"Applying aggregation to {len(result)} rows: {aggregation_instructions}")
                    # Pass ordering_instructions to aggregation so it can be applied after aggregation
                    aggregated_result = aggregate_report_data(
                        result, 
                        aggregation_instructions, 
                        report_name,
                        ordering_instructions=ordering_instructions
                    )
                    
                    if isinstance(aggregated_result, list):
                        logger.info(f"Aggregation reduced data to after aggregation : {aggregated_result} ")
                        return aggregated_result  # Return raw JSON data for LLM processing
                    else:
                        # Error in aggregation
                        logger.error(f"Aggregation failed: {aggregated_result}")
                        return f"Aggregation error: {aggregated_result}"
                        
                except Exception as e:
                    logger.error(f"Error during aggregation: {e}")
                    # Fall back to original result
                    return result  # Return raw JSON data for LLM processing
            
            return result  # Return raw JSON data for LLM processing
        
        return result
        
    except Exception as e:
        logger.error(f"Report {report_name} query failed: {e}")
        logger.error(f"Filters that caused the error: '{filters}'")
        # Check if it's a JSON parsing error and provide more context
        if "Invalid JSON in filters" in str(e):
            logger.error(f"JSON parsing error detected. Filter string: '{filters}'")
            return f"Error executing {report_name}: Invalid filter format. Please ensure filters are valid JSON. Error: {e}"
        return f"Error executing {report_name}: {e}"


def _format_result_as_markdown_table(result: list, report_name: str) -> str:
    """
    Format query results as a markdown table.
    
    Args:
        result: List of dictionaries containing query results
        report_name: Name of the report for context
        
    Returns:
        Formatted markdown table string
    """
    if not result:
        return f"## {report_name}\n\nNo data found."
    
    if not isinstance(result, list) or not result:
        return f"## {report_name}\n\nNo data available."
    
    # Get column names from the first row
    columns = list(result[0].keys())
    
    # Create markdown table header
    markdown = f"## {report_name}\n\n"
    markdown += "| " + " | ".join(columns) + " |\n"
    markdown += "| " + " | ".join(["---"] * len(columns)) + " |\n"
    
    # Add data rows
    for row in result:
        # Format each cell value, handling None values and long text
        formatted_row = []
        for col in columns:
            value = row.get(col)
            if value is None:
                formatted_value = ""
            elif isinstance(value, (int, float)):
                # Format numbers appropriately
                if isinstance(value, float):
                    formatted_value = f"{value:.2f}" if value != int(value) else str(int(value))
                else:
                    formatted_value = str(value)
            else:
                # For strings, truncate if too long and escape pipe characters
                str_value = str(value)
                if len(str_value) > 50:
                    str_value = str_value[:47] + "..."
                formatted_value = str_value.replace("|", "\\|")
            
            formatted_row.append(formatted_value)
        
        markdown += "| " + " | ".join(formatted_row) + " |\n"
    
    # Add summary
    markdown += f"\n*Total rows: {len(result)}*\n"
    
    return markdown
