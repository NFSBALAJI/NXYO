"""
Data Aggregation Utilities for Report Tools

This module provides utilities to aggregate report data based on LLM instructions.
The LLM decides when and how to aggregate, and these utilities perform the aggregation.
"""

import json
import pandas as pd
from typing import List, Dict, Any, Optional, Union
from backend.logging.logging_config import get_component_logger

logger = get_component_logger("data_aggregation_utils")

def _apply_ordering_to_dataframe(df: pd.DataFrame, ordering_instructions: str) -> pd.DataFrame:
    """
    Apply ordering instructions to a pandas DataFrame.
    
    Args:
        df: pandas DataFrame to order
        ordering_instructions: JSON string with ordering instructions
        
    Returns:
        Ordered DataFrame
        
    Example ordering_instructions:
    {
        "order_by": [
            {"field": "ATTORNEY_NAME", "direction": "ASC"},
            {"field": "TOTAL_BILLED_AMOUNT", "direction": "DESC"}
        ]
    }
    """
    if not ordering_instructions or not ordering_instructions.strip():
        return df
        
    try:
        # Parse ordering instructions
        if isinstance(ordering_instructions, str):
            instructions = json.loads(ordering_instructions)
        else:
            instructions = ordering_instructions
            
        if not isinstance(instructions, dict) or "order_by" not in instructions:
            logger.warning(f"Invalid ordering instructions format: {ordering_instructions}")
            return df
            
        order_by_list = instructions["order_by"]
        if not isinstance(order_by_list, list) or not order_by_list:
            logger.warning(f"Empty or invalid order_by list: {order_by_list}")
            return df
            
        # Build list of columns and directions for pandas sort_values
        sort_columns = []
        sort_ascending = []
        
        for order_item in order_by_list:
            if not isinstance(order_item, dict):
                logger.warning(f"Invalid order item format: {order_item}")
                continue
                
            field = order_item.get("field", "").strip()
            direction = order_item.get("direction", "ASC").strip().upper()
            
            if not field:
                logger.warning(f"Empty field in order item: {order_item}")
                continue
                
            # Check if field exists in DataFrame (case-insensitive)
            matching_col = None
            if field in df.columns:
                matching_col = field
            else:
                # Try case-insensitive match
                matching_cols = [df_col for df_col in df.columns if df_col.lower() == field.lower()]
                if matching_cols:
                    matching_col = matching_cols[0]
                    logger.info(f"Column name case mismatch for ordering: '{field}' -> '{matching_col}'")
            
            if matching_col:
                sort_columns.append(matching_col)
                sort_ascending.append(direction == "ASC")
            else:
                logger.warning(f"Field '{field}' not found in DataFrame columns: {list(df.columns)}")
                
        if not sort_columns:
            logger.warning("No valid order columns found")
            return df
            
        # Apply sorting
        df_sorted = df.sort_values(by=sort_columns, ascending=sort_ascending).reset_index(drop=True)
        logger.info(f"Applied ordering to DataFrame: {sort_columns} with directions {sort_ascending}")
        return df_sorted
        
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in ordering instructions: {e}")
        return df
    except Exception as e:
        logger.error(f"Error applying ordering to DataFrame: {e}", exc_info=True)
        return df


def aggregate_report_data(
    data: List[Dict[str, Any]], 
    aggregation_instructions: str,
    report_name: str = "",
    ordering_instructions: str = ""
) -> Union[List[Dict[str, Any]], str]:
    """
    Aggregate report data based on LLM instructions.
    
    Args:
        data: List of dictionaries containing report data
        aggregation_instructions: JSON string with aggregation instructions from LLM
        report_name: Name of the report for logging
        ordering_instructions: JSON string with ordering instructions to apply after aggregation (optional)
        
    Returns:
        Aggregated data as list of dictionaries or error message
        
    Example aggregation_instructions:
    {
        "operation": "sum",
        "columns": ["TOTAL_AMOUNT", "WIP_AMOUNT"],
        "group_by": ["PRACTICE_AREA"],
        "filters": {"YEAR": 2025}
    }
    
    {
        "operation": "total_sum",
        "columns": ["TOTAL_AMOUNT"]
    }
    
    {
        "operation": "count",
        "distinct_column": "MATTER_NUMBER"
    }
    
    Example ordering_instructions (applied after aggregation):
    {
        "order_by": [
            {"field": "PRACTICE_AREA", "direction": "ASC"},
            {"field": "TOTAL_AMOUNT", "direction": "DESC"}
        ]
    }
    """
    
    if not data:
        logger.info(f"No data to aggregate for {report_name}")
        return data
        
    try:
        # Parse aggregation instructions
        if isinstance(aggregation_instructions, str):
            instructions = json.loads(aggregation_instructions)
        else:
            instructions = aggregation_instructions
            
        logger.info(f"Aggregating {len(data)} rows for {report_name} with instructions: {instructions}")
        
        # Convert to DataFrame for easier manipulation
        df = pd.DataFrame(data)
        
        # Apply filters if specified
        if "filters" in instructions:
            df = _apply_filters(df, instructions["filters"])
            
        operation = instructions.get("operation", "").lower()
        
        # Perform aggregation operation
        if operation == "total_sum":
            result = _total_sum(df, instructions)
        elif operation == "sum":
            result = _group_sum(df, instructions)
        elif operation == "count":
            result = _count_operation(df, instructions)
        elif operation == "average":
            result = _average_operation(df, instructions)
        elif operation == "group_by":
            result = _group_by_operation(df, instructions)
        elif operation == "max":
            result = _max_operation(df, instructions)
        elif operation == "min":
            result = _min_operation(df, instructions)
        else:
            logger.warning(f"Unknown aggregation operation: {operation}")
            result = data
        
        # Apply ordering after aggregation if specified
        if ordering_instructions and ordering_instructions.strip():
            if isinstance(result, list) and len(result) > 0:
                # Convert result back to DataFrame for ordering
                result_df = pd.DataFrame(result)
                # Apply ordering
                result_df = _apply_ordering_to_dataframe(result_df, ordering_instructions)
                # Convert back to list of dictionaries
                result = result_df.to_dict('records')
                logger.info(f"Applied ordering to aggregated results: {len(result)} rows")
        
        return result
            
    except Exception as e:
        logger.error(f"Error aggregating data for {report_name}: {e}", exc_info=True)
        return f"Error aggregating data: {e}"


def _apply_filters(df: pd.DataFrame, filters: Dict[str, Any]) -> pd.DataFrame:
    """Apply filters to DataFrame"""
    for column, value in filters.items():
        if column in df.columns:
            df = df[df[column] == value]
    return df


def _total_sum(df: pd.DataFrame, instructions: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Calculate total sum of specified columns"""
    columns = instructions.get("columns", [])
    result = {}
    
    for col in columns:
        if col in df.columns:
            # Convert to numeric, handling non-numeric values
            numeric_col = pd.to_numeric(df[col], errors='coerce')
            result[f"TOTAL_{col}"] = numeric_col.sum()
        else:
            # Try case-insensitive match
            matching_cols = [df_col for df_col in df.columns if df_col.lower() == col.lower()]
            if matching_cols:
                matching_col = matching_cols[0]
                numeric_col = pd.to_numeric(df[matching_col], errors='coerce')
                result[f"TOTAL_{col}"] = numeric_col.sum()
                logger.info(f"Column name case mismatch: '{col}' -> '{matching_col}'")
            else:
                logger.warning(f"Column {col} not found in data. Available columns: {list(df.columns)}")
            
    result["ROW_COUNT"] = len(df)
    return [result]


def _group_sum(df: pd.DataFrame, instructions: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Group by specified columns and sum"""
    group_by = instructions.get("group_by", [])
    columns = instructions.get("columns", [])
    
    if not group_by:
        return _total_sum(df, instructions)
        
    # Ensure group_by columns exist (case-insensitive matching)
    valid_group_cols = []
    for col in group_by:
        # Try exact match first
        if col in df.columns:
            valid_group_cols.append(col)
        else:
            # Try case-insensitive match
            matching_cols = [df_col for df_col in df.columns if df_col.lower() == col.lower()]
            if matching_cols:
                valid_group_cols.append(matching_cols[0])  # Use first match
                logger.info(f"Column name case mismatch: '{col}' -> '{matching_cols[0]}'")
    
    if not valid_group_cols:
        logger.warning(f"No valid group_by columns found. Requested: {group_by}, Available: {list(df.columns)}")
        return _total_sum(df, instructions)
        
    # Convert numeric columns (case-insensitive matching)
    numeric_columns = []
    for col in columns:
        if col in df.columns:
            numeric_columns.append(col)
            df[col] = pd.to_numeric(df[col], errors='coerce')
        else:
            # Try case-insensitive match
            matching_cols = [df_col for df_col in df.columns if df_col.lower() == col.lower()]
            if matching_cols:
                matching_col = matching_cols[0]
                numeric_columns.append(matching_col)
                df[matching_col] = pd.to_numeric(df[matching_col], errors='coerce')
                logger.info(f"Column name case mismatch: '{col}' -> '{matching_col}'")
    
    # Update columns list to use actual column names
    columns = numeric_columns
    
    # Group and sum
    grouped = df.groupby(valid_group_cols)[columns].sum().reset_index()
    
    # Add row count per group
    count_df = df.groupby(valid_group_cols).size().reset_index(name='ROW_COUNT')
    result_df = grouped.merge(count_df, on=valid_group_cols)
    
    return result_df.to_dict('records')


def _count_operation(df: pd.DataFrame, instructions: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Count operations"""
    distinct_column = instructions.get("distinct_column")
    group_by = instructions.get("group_by", [])
    
    if group_by:
        valid_group_cols = [col for col in group_by if col in df.columns]
        if distinct_column and distinct_column in df.columns:
            # Count distinct values per group
            result_df = df.groupby(valid_group_cols)[distinct_column].nunique().reset_index()
            result_df.rename(columns={distinct_column: f"DISTINCT_{distinct_column}_COUNT"}, inplace=True)
        else:
            # Count rows per group
            result_df = df.groupby(valid_group_cols).size().reset_index(name='ROW_COUNT')
        return result_df.to_dict('records')
    else:
        if distinct_column and distinct_column in df.columns:
            count = df[distinct_column].nunique()
            return [{f"DISTINCT_{distinct_column}_COUNT": count, "TOTAL_ROWS": len(df)}]
        else:
            return [{"ROW_COUNT": len(df)}]


def _average_operation(df: pd.DataFrame, instructions: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Calculate averages"""
    columns = instructions.get("columns", [])
    group_by = instructions.get("group_by", [])
    
    # Convert to numeric
    for col in columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    if group_by:
        valid_group_cols = [col for col in group_by if col in df.columns]
        if valid_group_cols:
            grouped = df.groupby(valid_group_cols)[columns].mean().reset_index()
            # Add prefixes to make it clear these are averages
            for col in columns:
                if col in grouped.columns:
                    grouped.rename(columns={col: f"AVG_{col}"}, inplace=True)
            return grouped.to_dict('records')
    
    # Overall averages
    result = {}
    for col in columns:
        if col in df.columns:
            numeric_col = pd.to_numeric(df[col], errors='coerce')
            result[f"AVG_{col}"] = numeric_col.mean()
    result["ROW_COUNT"] = len(df)
    return [result]


def _group_by_operation(df: pd.DataFrame, instructions: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Generic group by operation with multiple aggregations"""
    group_by = instructions.get("group_by", [])
    aggregations = instructions.get("aggregations", {})
    
    if not group_by or not aggregations:
        logger.warning("group_by operation requires both group_by and aggregations")
        return df.to_dict('records')
        
    valid_group_cols = [col for col in group_by if col in df.columns]
    if not valid_group_cols:
        return df.to_dict('records')
        
    # Apply aggregations
    agg_dict = {}
    for col, agg_func in aggregations.items():
        if col in df.columns:
            if agg_func in ['sum', 'mean', 'count', 'min', 'max']:
                df[col] = pd.to_numeric(df[col], errors='coerce')
                agg_dict[col] = agg_func
                
    if agg_dict:
        result_df = df.groupby(valid_group_cols).agg(agg_dict).reset_index()
        # Flatten column names if needed
        result_df.columns = ['_'.join(col).strip('_') if isinstance(col, tuple) else col for col in result_df.columns]
        return result_df.to_dict('records')
    
    return df.to_dict('records')


def _max_operation(df: pd.DataFrame, instructions: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Find maximum values"""
    columns = instructions.get("columns", [])
    group_by = instructions.get("group_by", [])
    
    for col in columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    if group_by:
        valid_group_cols = [col for col in group_by if col in df.columns]
        if valid_group_cols:
            grouped = df.groupby(valid_group_cols)[columns].max().reset_index()
            for col in columns:
                if col in grouped.columns:
                    grouped.rename(columns={col: f"MAX_{col}"}, inplace=True)
            return grouped.to_dict('records')
    
    result = {}
    for col in columns:
        if col in df.columns:
            numeric_col = pd.to_numeric(df[col], errors='coerce')
            result[f"MAX_{col}"] = numeric_col.max()
    result["ROW_COUNT"] = len(df)
    return [result]


def _min_operation(df: pd.DataFrame, instructions: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Find minimum values"""
    columns = instructions.get("columns", [])
    group_by = instructions.get("group_by", [])
    
    for col in columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    if group_by:
        valid_group_cols = [col for col in group_by if col in df.columns]
        if valid_group_cols:
            grouped = df.groupby(valid_group_cols)[columns].min().reset_index()
            for col in columns:
                if col in grouped.columns:
                    grouped.rename(columns={col: f"MIN_{col}"}, inplace=True)
            return grouped.to_dict('records')
    
    result = {}
    for col in columns:
        if col in df.columns:
            numeric_col = pd.to_numeric(df[col], errors='coerce')
            result[f"MIN_{col}"] = numeric_col.min()
    result["ROW_COUNT"] = len(df)
    return [result]


def should_aggregate_data(data_size: int, user_query: str, report_name: str) -> bool:
    """
    Helper function to determine if data should be aggregated based on size and query intent.
    This is a simple heuristic - the LLM will make the final decision.
    """
    # Large datasets are candidates for aggregation
    if data_size > 100:
        return True
        
    # Check for aggregation keywords in query
    aggregation_keywords = [
        'total', 'sum', 'average', 'count', 'overall', 'aggregate',
        'how much', 'how many', 'what is the total', 'combined'
    ]
    
    query_lower = user_query.lower()
    return any(keyword in query_lower for keyword in aggregation_keywords)
