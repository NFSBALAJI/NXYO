"""
Report Dashboard Executor

Executes report queries using pandas for caching and filtering.
Results are cached per user and filtered using pandas DataFrame operations.
"""

import json
import os
import hashlib
import time
import threading
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime, timedelta

import pandas as pd

from backend.logging.logging_config import get_component_logger
from backend.user_management.user_connection_pool import get_user_pooled_oracle
from backend.database.oracle_db import OracleDB

logger = get_component_logger("report_dashboard_executor")

# Path to dashboard views and queries JSON file
DASHBOARD_JSON_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
    "json_data",
    "dashboard_views_and_queries.json"
)

# Cache structure: Dict[cache_key, (DataFrame, timestamp)]
# Cache key format: f"{user_id}:{dashboard_name}:{report_name}:{query_hash}"
_cache: Dict[str, Tuple[pd.DataFrame, datetime]] = {}
_cache_lock = threading.RLock()
_cache_ttl = timedelta(minutes=30)


def _hash_query(query: str) -> str:
    """Generate hash for query string"""
    return hashlib.md5(query.encode()).hexdigest()


def _get_cache_key(user_id: str, dashboard_name: str, report_name: str, query: str) -> str:
    """Generate cache key including user_id"""
    query_hash = _hash_query(query)
    return f"{user_id}:{dashboard_name}:{report_name}:{query_hash}"


def _is_cache_expired(timestamp: datetime) -> bool:
    """Check if cache entry is expired"""
    return datetime.now() - timestamp > _cache_ttl


def _load_dashboard_json() -> Dict[str, Any]:
    """Load dashboard views and queries JSON file"""
    try:
        with open(DASHBOARD_JSON_PATH, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        logger.error(f"Dashboard JSON file not found: {DASHBOARD_JSON_PATH}")
        raise Exception(f"Dashboard configuration file not found: {DASHBOARD_JSON_PATH}")
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in dashboard file: {e}")
        raise Exception(f"Invalid dashboard configuration file: {e}")


def _get_report_config(dashboard_name: str, report_name: str) -> Dict[str, Any]:
    """Get report configuration from JSON file"""
    dashboard_data = _load_dashboard_json()
    
    for dashboard in dashboard_data.get('dashboards', []):
        if dashboard.get('name') == dashboard_name:
            for report in dashboard.get('reports', []):
                if report.get('name') == report_name:
                    return report
    
    raise ValueError(f"Report '{report_name}' not found in dashboard '{dashboard_name}'")


def _is_date_field(field_name: str) -> bool:
    """
    Check if a field name indicates it's a date field based on common patterns.
    
    Args:
        field_name: Name of the field to check
        
    Returns:
        True if field appears to be a date field, False otherwise
    """
    field_upper = field_name.upper()
    date_patterns = ['DATE', 'DATES', '_DATE', '_DT']
    return any(pattern in field_upper for pattern in date_patterns)


def _execute_query_to_dataframe(connection: OracleDB, query: str) -> pd.DataFrame:
    """
    Execute SQL query and convert result to pandas DataFrame
    
    Args:
        connection: Oracle database connection
        query: SQL query to execute
        
    Returns:
        pandas DataFrame with query results
    """
    try:
        # Ensure connection is established
        if not connection.connection:
            connection.connect()
        
        # Get column names first by executing query with cursor
        cursor = connection.connection.cursor()
        cursor.execute(query)
        columns = [desc[0] for desc in cursor.description]
        
        # Fetch all results
        results = cursor.fetchall()
        cursor.close()
        
        if not results:
            logger.info("Query returned no results")
            return pd.DataFrame()
        
        # Convert to DataFrame
        df = pd.DataFrame(results, columns=columns)
        logger.info(f"Query returned {len(df)} rows with {len(columns)} columns")
        
        return df
    except Exception as e:
        logger.error(f"Error executing query to DataFrame: {e}", exc_info=True)
        raise Exception(f"Error executing query: {e}")


def _apply_pandas_filters(df: pd.DataFrame, filters: Dict[str, Any]) -> pd.DataFrame:
    """
    Apply filters to pandas DataFrame
    
    Args:
        df: pandas DataFrame to filter
        filters: Dictionary of filters where key is column name and value is filter value
        
    Returns:
        Filtered pandas DataFrame
    """
    filtered_df = df.copy()
    original_rows = len(filtered_df)
    
    for column, value in filters.items():
        logger.info(f"Processing filter: {column} = {value} (type: {type(value)})")
        
        if column not in filtered_df.columns:
            # Try case-insensitive match
            matching_cols = [col for col in filtered_df.columns if col.upper() == column.upper()]
            if not matching_cols:
                logger.warning(f"Column '{column}' not found in DataFrame. Available columns: {list(filtered_df.columns)}")
                continue
            column = matching_cols[0]
            logger.info(f"Matched column '{column}' (case-insensitive)")
        
        if value is None or value == '':
            logger.debug(f"Skipping empty filter for column '{column}'")
            continue
        
        # Handle different filter types
        if isinstance(value, dict):
            # Range filter: { "min": 100, "max": 200 }
            if 'min' in value and 'max' in value:
                filtered_df = filtered_df[
                    (filtered_df[column] >= value['min']) &
                    (filtered_df[column] <= value['max'])
                ]
            elif 'min' in value:
                filtered_df = filtered_df[filtered_df[column] >= value['min']]
            elif 'max' in value:
                filtered_df = filtered_df[filtered_df[column] <= value['max']]
        elif isinstance(value, str):
            # Text contains filter (case-insensitive)
            try:
                filtered_df = filtered_df[
                    filtered_df[column].astype(str).str.contains(value, case=False, na=False)
                ]
            except Exception as e:
                logger.warning(f"Error applying text filter on column '{column}': {e}")
        else:
            # Equality filter
            try:
                filtered_df = filtered_df[filtered_df[column] == value]
            except Exception as e:
                logger.warning(f"Error applying equality filter on column '{column}': {e}")
    
    logger.info(f"Applied filters: {original_rows} rows -> {len(filtered_df)} rows")
    return filtered_df


def _cleanup_expired_cache():
    """Remove expired cache entries"""
    with _cache_lock:
        expired_keys = [
            key for key, (_, timestamp) in _cache.items()
            if _is_cache_expired(timestamp)
        ]
        for key in expired_keys:
            del _cache[key]
            logger.debug(f"Removed expired cache entry: {key}")


def _modify_query_to_include_filter_fields(query: str, view_name: str, filter_fields: List[str]) -> str:
    """
    Modify the report query to include filter fields in SELECT if not already present.
    This ensures we can filter the DataFrame even if filter fields aren't in the output.
    
    Args:
        query: Original report query
        view_name: Name of the view
        filter_fields: List of fields that might be used for filtering
        
    Returns:
        Modified query with filter fields included
    """
    if not filter_fields or not view_name:
        return query
    
    # Check which filter fields are not in the SELECT clause
    query_upper = query.upper()
    missing_fields = []
    
    for field in filter_fields:
        # Check if field appears in SELECT clause (case-insensitive)
        field_pattern = f" {field.upper()}"
        if field_pattern not in query_upper and f".{field.upper()}" not in query_upper:
            missing_fields.append(field)
    
    if not missing_fields:
        return query
    
    # Find the SELECT ... FROM part
    # Add missing fields to SELECT (we'll add them but they won't be in final output)
    # Actually, we don't need to modify the query - pandas can filter on columns that exist
    # The issue is that if filter fields aren't in the query result, we can't filter
    # So we need to ensure the query includes these fields
    
    # For now, just return original query - the fields should already be in the view
    # and if they're in the view, they'll be available in the DataFrame after we
    # modify the query to select them
    
    # Actually, let's try a different approach: if filter fields aren't selected,
    # we need to add them to the SELECT clause
    import re
    
    # Find SELECT clause and add missing fields
    select_match = re.search(r'SELECT\s+(.*?)\s+FROM', query, re.IGNORECASE | re.DOTALL)
    if select_match:
        select_part = select_match.group(1)
        # Add missing fields with view prefix
        for field in missing_fields:
            if field.upper() not in select_part.upper():
                # Add field to SELECT (before FROM)
                select_part = f"{select_part}, {view_name}.{field} AS {field}"
        
        # Replace SELECT clause
        query = re.sub(
            r'SELECT\s+.*?\s+FROM',
            f'SELECT {select_part} FROM',
            query,
            flags=re.IGNORECASE | re.DOTALL,
            count=1
        )
        logger.info(f"Modified query to include filter fields: {missing_fields}")
    
    return query


def execute_report_query_pandas(
    dashboard_name: str,
    report_name: str,
    filters: Dict[str, Any],
    user_id: str,
    limit: Optional[int] = None,
    offset: Optional[int] = None
) -> Dict[str, Any]:
    """
    Execute report query with pandas caching, filtering, and pagination
    
    Filters are applied to the report query by adding a WHERE clause that references
    view_name.column. The DataFrame is reloaded (not cached) when filters change,
    but cached when no filters are present.
    
    Args:
        dashboard_name: Name of the dashboard
        report_name: Name of the report
        filters: Dictionary of filters to apply (on view fields)
        user_id: User ID for connection and cache key
        limit: Maximum number of rows to return (optional)
        offset: Number of rows to skip (optional)
        
    Returns:
        Dictionary with:
            - data: List of dictionaries (rows)
            - total_rows: Total number of rows after filtering (before pagination)
            - columns: List of column names
            - execution_time_ms: Execution time in milliseconds
    """
    start_time = time.time()
    
    try:
        # Cleanup expired cache entries
        _cleanup_expired_cache()
        
        # Get report configuration
        report_config = _get_report_config(dashboard_name, report_name)
        base_query = report_config.get('query', '')
        view_name = report_config.get('view_name', '')
        fields_str = report_config.get('fields', '')
        
        if not base_query:
            raise ValueError(f"No query found for report '{report_name}'")
        
        # Parse filterable fields from fields string
        filter_fields = [f.strip() for f in fields_str.split(',') if f.strip()] if fields_str else []
        
        # If filters exist, add WHERE clause to the report query
        # Use column names only (not view_name.column) in WHERE clause
        query = base_query
        has_filters = filters and any(v != '' and v is not None for v in filters.values())
        
        if has_filters:
            import re
            
            # Build WHERE clause from filters using column name references
            where_conditions = []
            for column, value in filters.items():
                if value is None or value == '' or str(value).strip() == '':
                    continue
                
                # Use column name only (not view_name.column) for filtering
                column_ref = column
                
                # Check if this is a date field
                is_date_field = _is_date_field(column)
                
                # Handle different filter types
                if isinstance(value, dict):
                    # Date range filter or numeric range filter
                    if 'min' in value and 'max' in value:
                        min_val = value['min']
                        max_val = value['max']
                        if is_date_field:
                            # Use TO_DATE for date comparisons in Oracle
                            where_conditions.append(
                                f"{column_ref} >= TO_DATE('{min_val}', 'YYYY-MM-DD') "
                                f"AND {column_ref} <= TO_DATE('{max_val}', 'YYYY-MM-DD')"
                            )
                        else:
                            where_conditions.append(f"{column_ref} >= {min_val} AND {column_ref} <= {max_val}")
                    elif 'min' in value:
                        min_val = value['min']
                        if is_date_field:
                            where_conditions.append(f"{column_ref} >= TO_DATE('{min_val}', 'YYYY-MM-DD')")
                        else:
                            where_conditions.append(f"{column_ref} >= {min_val}")
                    elif 'max' in value:
                        max_val = value['max']
                        if is_date_field:
                            where_conditions.append(f"{column_ref} <= TO_DATE('{max_val}', 'YYYY-MM-DD')")
                        else:
                            where_conditions.append(f"{column_ref} <= {max_val}")
                elif isinstance(value, str):
                    if is_date_field:
                        # Single date value - convert to date range (same day)
                        where_conditions.append(
                            f"{column_ref} >= TO_DATE('{value}', 'YYYY-MM-DD') "
                            f"AND {column_ref} < TO_DATE('{value}', 'YYYY-MM-DD') + 1"
                        )
                    else:
                        escaped_value = value.replace("'", "''")
                        where_conditions.append(f"UPPER({column_ref}) LIKE UPPER('%{escaped_value}%')")
                else:
                    if isinstance(value, str):
                        escaped_value = value.replace("'", "''")
                        where_conditions.append(f"{column_ref} = '{escaped_value}'")
                    else:
                        where_conditions.append(f"{column_ref} = {value}")
            
            # Add WHERE clause to query
            # Insert WHERE/AND before GROUP BY / ORDER BY / HAVING if they exist
            # This matches the pattern from filter_utils.py
            if where_conditions:
                where_clause = " AND ".join(where_conditions)
                pattern = re.compile(r"\b(GROUP\s+BY|ORDER\s+BY|HAVING)\b", re.IGNORECASE)
                match = pattern.search(query)
                insert_pos = match.start() if match else len(query)
                before = query[:insert_pos].rstrip()
                after = query[insert_pos:]
                
                has_where = re.search(r"\bWHERE\b", before, re.IGNORECASE) is not None
                connector = " AND " if has_where else " WHERE "
                query = f"{before}{connector}{where_clause} {after}"
                
                logger.info(f"Applied WHERE clause to report query: {where_clause}")
                logger.info(f"Modified query (first 300 chars): {query[:300]}")
        
        # Generate cache key - include filter hash so filters are not cached (need to reload)
        filter_hash = hashlib.md5(json.dumps(filters, sort_keys=True).encode()).hexdigest() if filters else ''
        # Only cache when no filters (for faster response when filters are cleared)
        cache_key = _get_cache_key(user_id, dashboard_name, report_name, base_query) if not has_filters else None
        
        # Check cache (only if no filters)
        cached_df = None
        cached_total_rows = None
        if not has_filters and cache_key:
            with _cache_lock:
                if cache_key in _cache:
                    df, timestamp = _cache[cache_key]
                    if not _is_cache_expired(timestamp):
                        logger.info(f"Cache hit for {cache_key}")
                        cached_df = df.copy()
                        cached_total_rows = len(cached_df)
                    else:
                        logger.info(f"Cache expired for {cache_key}")
                        del _cache[cache_key]
        
        # Get user's Oracle connection (needed for query execution and totals calculation)
        connection = None
        
        # If not cached (or has filters), execute query
        if cached_df is None:
            logger.info(f"{'Cache miss' if not has_filters else 'Filters applied - reloading data'}. Executing query...")
            
            # Get user's Oracle connection (schema automatically determined from lawfirm)
            connection = get_user_pooled_oracle(user_id)
            if not connection:
                raise Exception(f"Could not get database connection for user {user_id}")
            
            # Execute query to get total count first (for pagination)
            # Apply pagination at SQL level using Oracle syntax
            paginated_query = query
            total_count_query = query
            
            # If pagination is requested, modify query
            if limit is not None:
                if offset is not None and offset > 0:
                    # Oracle syntax: OFFSET X ROWS FETCH FIRST Y ROWS ONLY
                    paginated_query = f"{query} OFFSET {offset} ROWS FETCH FIRST {limit} ROWS ONLY"
                else:
                    # Simple limit without offset
                    paginated_query = f"{query} FETCH FIRST {limit} ROWS ONLY"
            
            # Execute paginated query
            df = _execute_query_to_dataframe(connection, paginated_query)
            
            # Get total count (for pagination info)
            total_rows_count = len(df)
            if limit is not None or offset is not None:
                # We need to get the total count from a COUNT query
                # Extract the SELECT clause and create a COUNT query
                import re
                # Simple approach: wrap the original query in a subquery and count
                count_query = f"SELECT COUNT(*) as total_count FROM ({query})"
                try:
                    count_df = _execute_query_to_dataframe(connection, count_query)
                    if len(count_df) > 0 and 'total_count' in count_df.columns:
                        total_rows_count = int(count_df.iloc[0]['total_count'])
                except Exception as e:
                    logger.warning(f"Could not get total count, using paginated result size: {e}")
                    # Fallback: estimate from current result
                    if limit:
                        total_rows_count = len(df) + (offset or 0)  # Rough estimate
                    else:
                        total_rows_count = len(df)
            
            # Cache the result only if no filters and no pagination (for faster subsequent queries)
            if not has_filters and cache_key and limit is None and offset is None:
                with _cache_lock:
                    _cache[cache_key] = (df.copy(), datetime.now())
                    logger.info(f"Cached query result for {cache_key}")
            
            cached_df = df.copy()
            cached_total_rows = total_rows_count
        elif (limit is not None or offset is not None) and has_filters:
            # Using cached data but need connection for totals calculation from all filtered data
            connection = get_user_pooled_oracle(user_id)
            if not connection:
                logger.warning(f"Could not get database connection for totals calculation")
        
        # Filters are already applied at SQL level via WHERE clause
        # No need for pandas filtering since WHERE clause filtered at database level
        filtered_df = cached_df.copy()
        total_rows = cached_total_rows if cached_total_rows is not None else len(filtered_df)
        logger.info(f"Query returned {len(filtered_df)} rows (total: {total_rows}) with columns: {list(filtered_df.columns)}")
        
        # Calculate totals for numeric columns from ALL filtered data (not just paginated)
        # If pagination was applied, we need to calculate totals from all filtered rows
        totals = {}
        if (limit is not None or offset is not None) and connection is not None:
            # Pagination was applied, so totals need to be calculated from all filtered data
            try:
                # Execute query without pagination to get all filtered data for totals
                full_filtered_df = _execute_query_to_dataframe(connection, query)
                logger.info(f"Calculating totals from {len(full_filtered_df)} filtered rows")
                for col in full_filtered_df.columns:
                    try:
                        # Try to convert to numeric
                        numeric_series = pd.to_numeric(full_filtered_df[col], errors='coerce')
                        # Only calculate total if column has numeric values (not all NaN)
                        if not numeric_series.isna().all():
                            total = numeric_series.sum()
                            # If total is not NaN, include it
                            if pd.notna(total):
                                totals[col] = float(total)
                    except (ValueError, TypeError):
                        # Column is not numeric, skip it
                        pass
            except Exception as e:
                logger.warning(f"Could not calculate totals from all filtered data, using paginated data: {e}")
                # Fallback to calculating from paginated data
                for col in filtered_df.columns:
                    try:
                        numeric_series = pd.to_numeric(filtered_df[col], errors='coerce')
                        if not numeric_series.isna().all():
                            total = numeric_series.sum()
                            if pd.notna(total):
                                totals[col] = float(total)
                    except (ValueError, TypeError):
                        pass
        else:
            # No pagination, calculate totals from the data we have
            for col in filtered_df.columns:
                try:
                    # Try to convert to numeric
                    numeric_series = pd.to_numeric(filtered_df[col], errors='coerce')
                    # Only calculate total if column has numeric values (not all NaN)
                    if not numeric_series.isna().all():
                        total = numeric_series.sum()
                        # If total is not NaN, include it
                        if pd.notna(total):
                            totals[col] = float(total)
                except (ValueError, TypeError):
                    # Column is not numeric, skip it
                    pass
        
        # Convert to response format
        execution_time = (time.time() - start_time) * 1000  # Convert to milliseconds
        
        result = {
            'data': filtered_df.to_dict('records'),
            'total_rows': total_rows,
            'columns': list(filtered_df.columns),
            'execution_time_ms': int(execution_time),
            'totals': totals
        }
        
        logger.info(
            f"Report query executed successfully: {report_name}, "
            f"{len(filtered_df)} rows, {execution_time:.2f}ms"
        )
        
        return result
        
    except Exception as e:
        execution_time = (time.time() - start_time) * 1000
        logger.error(f"Error executing report query: {e}", exc_info=True)
        raise Exception(f"Failed to execute report query: {e}")
