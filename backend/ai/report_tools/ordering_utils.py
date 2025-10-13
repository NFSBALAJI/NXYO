"""
Utility functions for handling ordering and limiting instructions in report queries.
"""

import json
import re
from typing import Dict, List, Any, Union, Optional, Set
from backend.logging.logging_config import get_component_logger


def parse_ordering_instructions(ordering_instructions: str, allowed_fields: Set[str]) -> Optional[str]:
    """
    Parse ordering instructions and return ORDER BY clause.
    
    Args:
        ordering_instructions: JSON string with ordering instructions
        allowed_fields: Set of allowed fields for ordering
        
    Returns:
        ORDER BY clause string or None if invalid/empty
        
    Example ordering_instructions:
    {
        "order_by": [
            {"field": "ATTORNEY_NAME", "direction": "ASC"},
            {"field": "TOTAL_BILLED_AMOUNT", "direction": "DESC"}
        ]
    }
    """
    logger = get_component_logger("ordering_utils")
    
    if not ordering_instructions or not ordering_instructions.strip():
        return None
        
    try:
        instructions = json.loads(ordering_instructions)
        
        if not isinstance(instructions, dict) or "order_by" not in instructions:
            logger.warning(f"Invalid ordering instructions format: {ordering_instructions}")
            return None
            
        order_by_list = instructions["order_by"]
        if not isinstance(order_by_list, list) or not order_by_list:
            logger.warning(f"Empty or invalid order_by list: {order_by_list}")
            return None
            
        order_clauses = []
        for order_item in order_by_list:
            if not isinstance(order_item, dict):
                logger.warning(f"Invalid order item format: {order_item}")
                continue
                
            field = order_item.get("field", "").strip()
            direction = order_item.get("direction", "ASC").strip().upper()
            
            if not field:
                logger.warning(f"Empty field in order item: {order_item}")
                continue
                
            # Validate field is allowed
            if field not in allowed_fields:
                logger.warning(f"Field '{field}' not in allowed fields: {allowed_fields}")
                continue
                
            # Validate direction
            if direction not in ["ASC", "DESC"]:
                logger.warning(f"Invalid direction '{direction}', using ASC")
                direction = "ASC"
                
            order_clauses.append(f'"{field}" {direction}')
            
        if not order_clauses:
            logger.warning("No valid order clauses found")
            return None
            
        return f"ORDER BY {', '.join(order_clauses)}"
        
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in ordering instructions: {e}")
        return None
    except Exception as e:
        logger.error(f"Error parsing ordering instructions: {e}")
        return None


def parse_limit_instructions(limit_instructions: str) -> Optional[str]:
    """
    Parse limit instructions and return Oracle-compatible LIMIT clause.
    
    Args:
        limit_instructions: JSON string with limit instructions
        
    Returns:
        Oracle-compatible LIMIT clause string or None if invalid/empty
        
    Example limit_instructions:
    {
        "limit": 100,
        "offset": 0
    }
    or simply:
    {
        "limit": 50
    }
    
    Oracle 12c+ uses FETCH FIRST syntax for limiting results. For simple cases (no offset),
    we use FETCH FIRST n ROWS ONLY. For offset cases, we use OFFSET n ROWS FETCH FIRST m ROWS ONLY.
    """
    logger = get_component_logger("ordering_utils")
    
    if not limit_instructions or not limit_instructions.strip():
        return None
        
    try:
        instructions = json.loads(limit_instructions)
        
        if not isinstance(instructions, dict):
            logger.warning(f"Invalid limit instructions format: {limit_instructions}")
            return None
            
        limit_value = instructions.get("limit")
        if limit_value is None:
            logger.warning(f"No limit value found in instructions: {instructions}")
            return None
            
        # Validate limit value
        try:
            limit_int = int(limit_value)
            if limit_int <= 0:
                logger.warning(f"Invalid limit value: {limit_int}, must be positive")
                return None
        except (ValueError, TypeError):
            logger.warning(f"Invalid limit value type: {limit_value}")
            return None
            
        # Handle offset
        offset_value = instructions.get("offset", 0)
        try:
            offset_int = int(offset_value)
            if offset_int < 0:
                logger.warning(f"Invalid offset value: {offset_int}, must be non-negative")
                offset_int = 0
        except (ValueError, TypeError):
            logger.warning(f"Invalid offset value type: {offset_value}, using 0")
            offset_int = 0
            
        # Oracle-specific handling
        if offset_int > 0:
            # For Oracle with offset, use modern FETCH FIRST syntax
            return f"OFFSET {offset_int} ROWS FETCH FIRST {limit_int} ROWS ONLY"
        else:
            # Simple case: just limit without offset - use modern FETCH FIRST syntax
            return f"FETCH FIRST {limit_int} ROWS ONLY"
            
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in limit instructions: {e}")
        return None
    except Exception as e:
        logger.error(f"Error parsing limit instructions: {e}")
        return None


def apply_oracle_pagination(query: str, limit_clause: str) -> str:
    """
    Apply Oracle pagination using subquery approach for offset + limit.
    
    Args:
        query: The base SQL query
        limit_clause: Special Oracle pagination marker
        
    Returns:
        Modified query with Oracle pagination
    """
    if not limit_clause.startswith("ORACLE_PAGINATION:"):
        return query
        
    try:
        # Parse the pagination parameters
        parts = limit_clause.split(":")
        if len(parts) != 2:
            return query
            
        pagination_info = parts[1]  # OFFSET_X_LIMIT_Y
        pagination_parts = pagination_info.split("_")
        
        if len(pagination_parts) != 4:
            return query
            
        offset = int(pagination_parts[1])  # OFFSET_X
        limit = int(pagination_parts[3])   # LIMIT_Y
        
        # For Oracle, we need to handle ROWNUM properly
        # ROWNUM must be applied before GROUP BY, not after ORDER BY
        # We'll wrap the entire query in a subquery and apply ROWNUM there
        
        # Check if query has GROUP BY
        if "GROUP BY" in query.upper():
            # For queries with GROUP BY, we need to apply ROWNUM before GROUP BY
            # Split the query at GROUP BY
            group_by_pattern = re.compile(r"\bGROUP\s+BY\b", re.IGNORECASE)
            match = group_by_pattern.search(query)
            
            if match:
                before_group_by = query[:match.start()].rstrip()
                after_group_by = query[match.start():]
                
                # Add ROWNUM condition before GROUP BY
                if "WHERE" in before_group_by.upper():
                    # Add AND ROWNUM <= limit to existing WHERE clause
                    modified_query = f"{before_group_by} AND ROWNUM <= {offset + limit} {after_group_by}"
                else:
                    # Add WHERE ROWNUM <= limit
                    modified_query = f"{before_group_by} WHERE ROWNUM <= {offset + limit} {after_group_by}"
                
                # Now wrap in outer query for offset handling
                if offset > 0:
                    paginated_query = f"""
                    SELECT * FROM (
                        SELECT ROWNUM AS rn, inner_query.* FROM (
                            {modified_query}
                        ) inner_query
                    ) outer_query
                    WHERE rn > {offset}
                    """
                    return paginated_query.strip()
                else:
                    return modified_query
            else:
                # Fallback to original approach
                paginated_query = f"""
                SELECT * FROM (
                    SELECT ROWNUM AS rn, inner_query.* FROM (
                        {query}
                    ) inner_query
                    WHERE ROWNUM <= {offset + limit}
                ) outer_query
                WHERE rn > {offset}
                """
                return paginated_query.strip()
        else:
            # For queries without GROUP BY, use the original approach
            paginated_query = f"""
            SELECT * FROM (
                SELECT ROWNUM AS rn, inner_query.* FROM (
                    {query}
                ) inner_query
                WHERE ROWNUM <= {offset + limit}
            ) outer_query
            WHERE rn > {offset}
            """
            return paginated_query.strip()
        
    except Exception as e:
        logger = get_component_logger("ordering_utils")
        logger.error(f"Error applying Oracle pagination: {e}")
        return query


def validate_ordering_instructions(ordering_instructions: str, allowed_fields: Set[str]) -> bool:
    """
    Validate ordering instructions without parsing them.
    
    Args:
        ordering_instructions: JSON string with ordering instructions
        allowed_fields: Set of allowed fields for ordering
        
    Returns:
        True if valid, False otherwise
    """
    try:
        instructions = json.loads(ordering_instructions)
        
        if not isinstance(instructions, dict) or "order_by" not in instructions:
            return False
            
        order_by_list = instructions["order_by"]
        if not isinstance(order_by_list, list) or not order_by_list:
            return False
            
        for order_item in order_by_list:
            if not isinstance(order_item, dict):
                return False
                
            field = order_item.get("field", "").strip()
            direction = order_item.get("direction", "ASC").strip().upper()
            
            if not field or field not in allowed_fields:
                return False
                
            if direction not in ["ASC", "DESC"]:
                return False
                
        return True
        
    except (json.JSONDecodeError, Exception):
        return False


def validate_limit_instructions(limit_instructions: str) -> bool:
    """
    Validate limit instructions without parsing them.
    
    Args:
        limit_instructions: JSON string with limit instructions
        
    Returns:
        True if valid, False otherwise
    """
    try:
        instructions = json.loads(limit_instructions)
        
        if not isinstance(instructions, dict):
            return False
            
        limit_value = instructions.get("limit")
        if limit_value is None:
            return False
            
        try:
            limit_int = int(limit_value)
            if limit_int <= 0:
                return False
        except (ValueError, TypeError):
            return False
            
        offset_value = instructions.get("offset", 0)
        try:
            offset_int = int(offset_value)
            if offset_int < 0:
                return False
        except (ValueError, TypeError):
            return False
            
        return True
        
    except (json.JSONDecodeError, Exception):
        return False
