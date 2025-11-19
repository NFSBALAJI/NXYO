"""
Utility functions for building dynamic SQL filters from JSON filter trees.
Supports nested AND/OR conditions with safe parameter binding.
"""

import json
import re
from typing import Any, Dict, List, Tuple, Set, Optional
from backend.ai.report_tools.ordering_utils import parse_ordering_instructions, parse_limit_instructions, apply_oracle_pagination


def validate_filter_json(filters: str) -> Tuple[bool, Optional[str], Optional[Dict]]:
    """
    Validate JSON filter string and return parsed object if valid.
    
    Args:
        filters: JSON string to validate
        
    Returns:
        Tuple of (is_valid, error_message, parsed_object)
    """
    if not filters or not isinstance(filters, str):
        return True, None, None
    
    try:
        parsed = json.loads(filters)
        return True, None, parsed
    except json.JSONDecodeError as e:
        error_msg = f"Invalid JSON in filters: {e}. Filter string: '{filters}'"
        return False, error_msg, None
    except Exception as e:
        error_msg = f"Error parsing filters: {e}. Filter string: '{filters}'"
        return False, error_msg, None


class FilterBuilder:
    """
    Builder class for constructing SQL WHERE clauses from JSON filter trees.
    """
    
    def __init__(self, allowed_fields: Set[str], allowed_ops: Set[str] = None):
        """
        Initialize FilterBuilder with allowed fields and operators.
        
        Args:
            allowed_fields: Set of allowed column names (case-insensitive)
            allowed_ops: Set of allowed operators. Defaults to standard set.
        """
        self.allowed_fields = {field.upper() for field in allowed_fields}
        self.allowed_ops = allowed_ops or {
            "=", "!=", ">", ">=", "<", "<=", "IN", "NOT IN", "BETWEEN", "LIKE", "NOT LIKE", "IS NULL", "IS NOT NULL"
        }
    
    def _next_placeholder(self, params_list: List[Any]) -> str:
        """Generate next parameter placeholder for Oracle bind variables."""
        return f":{len(params_list) + 1}"
    
    def _build_leaf_condition(self, node: Dict[str, Any], params_out: List[Any]) -> str:
        """
        Build a single condition (leaf node) from filter specification.
        
        Args:
            node: Dictionary with 'field', 'op', and 'value' keys
            params_out: List to append parameter values to
            
        Returns:
            SQL condition string with placeholders
            
        Raises:
            ValueError: If field or operator is not allowed, or value format is invalid
        """
        import logging
        logger = logging.getLogger(__name__)
        
        field = str(node.get('field', '')).upper()
        op = str(node.get('op', '=')).upper()
        value = node.get('value')
        
        logger.info(f"Allowed fields: {sorted(self.allowed_fields)}")
        
        if field not in self.allowed_fields:
            logger.error(f"Field '{field}' not in allowed fields: {sorted(self.allowed_fields)}")
            raise ValueError(f"Invalid field '{field}' in filters. Allowed: {sorted(self.allowed_fields)}")
        if op not in self.allowed_ops:
            logger.error(f"Operator '{op}' not in allowed operators: {sorted(self.allowed_ops)}")
            raise ValueError(f"Invalid operator '{op}' for field '{field}'. Allowed: {sorted(self.allowed_ops)}")
        
        if op in {"IS NULL", "IS NOT NULL"}:
            return f"{field} {op}"
        elif op in {"IN", "NOT IN"}:
            if not isinstance(value, (list, tuple)) or len(value) == 0:
                raise ValueError(f"Operator '{op}' requires a non-empty list value for field '{field}'")
            placeholders = []
            for v in value:
                placeholders.append(self._next_placeholder(params_out))
                params_out.append(v)
            ph_str = ", ".join(placeholders)
            return f"{field} {op} ({ph_str})"
        elif op == "BETWEEN":
            if not isinstance(value, (list, tuple)) or len(value) != 2:
                raise ValueError(f"Operator 'BETWEEN' requires a list of two values for field '{field}'")
            ph1 = self._next_placeholder(params_out)
            ph2 = self._next_placeholder(params_out)
            
            # Handle date fields specially for Oracle BETWEEN
            if self._is_date_field(field):
                val1, val2 = value[0], value[1]
                if isinstance(val1, str):
                    val1 = self._format_date_for_oracle(val1)
                if isinstance(val2, str):
                    val2 = self._format_date_for_oracle(val2)
                params_out.append(val1)
                params_out.append(val2)
                return f"{field} BETWEEN TO_DATE({ph1}, 'YYYY-MM-DD') AND TO_DATE({ph2}, 'YYYY-MM-DD')"
            else:
                params_out.append(value[0])
                params_out.append(value[1])
                return f"{field} BETWEEN {ph1} AND {ph2}"
        else:
            # Standard binary operators: =, !=, >, >=, <, <=, LIKE, NOT LIKE
            ph = self._next_placeholder(params_out)
            
            # Handle date fields specially for Oracle
            if self._is_date_field(field) and isinstance(value, str):
                # Try to format the date for Oracle
                formatted_value = self._format_date_for_oracle(value)
                if formatted_value != value:
                    # Use TO_DATE function for proper date conversion
                    return f"{field} {op} TO_DATE({ph}, 'YYYY-MM-DD')"
                    
            params_out.append(value)
            return f"{field} {op} {ph}"
    
    def _is_date_field(self, field: str) -> bool:
        """Check if a field is a date field based on its name."""
        date_field_patterns = ['DATE', 'TIME', '_DT', '_DATE']
        field_upper = field.upper()
        return any(pattern in field_upper for pattern in date_field_patterns)
    
    def _format_date_for_oracle(self, date_str: str) -> str:
        """Format date string for Oracle compatibility."""
        import re
        from datetime import datetime
        
        # If it's already in YYYY-MM-DD format, return as is
        if re.match(r'^\d{4}-\d{2}-\d{2}$', date_str):
            return date_str
            
        # Try to parse common date formats and convert to YYYY-MM-DD
        common_formats = [
            '%Y/%m/%d', '%m/%d/%Y', '%d/%m/%Y',
            '%Y-%m-%d', '%m-%d-%Y', '%d-%m-%Y',
            '%Y.%m.%d', '%m.%d.%Y', '%d.%m.%Y'
        ]
        
        for fmt in common_formats:
            try:
                parsed_date = datetime.strptime(date_str, fmt)
                return parsed_date.strftime('%Y-%m-%d')
            except ValueError:
                continue
                
        # If we can't parse it, return as is and let Oracle handle it
        return date_str
    
    def _build_group_by_clause(self, group_by_str: str) -> str:
        """
        Build and validate GROUP BY clause.
        
        Args:
            group_by_str: Comma-separated string of field names
            
        Returns:
            Validated GROUP BY clause or empty string if invalid
        """
        if not group_by_str:
            return ""
        
        # Split by comma and clean up each field
        fields = [field.strip().upper() for field in group_by_str.split(',')]
        valid_fields = []
        
        for field in fields:
            if field and field in self.allowed_fields:
                valid_fields.append(field)
            elif field:
                # Log invalid field but continue with valid ones
                print(f"Warning: GROUP BY field '{field}' not in allowed fields: {sorted(self.allowed_fields)}")
        
        return ", ".join(valid_fields) if valid_fields else ""
    
    def _build_where_clause_recursive(self, node: Dict[str, Any], params_out: List[Any]) -> str:
        """
        Recursively build WHERE clause from filter tree.
        
        Args:
            node: Filter node (logical group or leaf condition)
            params_out: List to append parameter values to
            
        Returns:
            SQL WHERE clause string
            
        Raises:
            ValueError: If filter structure is invalid
        """
        op = node.get('op')
        
        if isinstance(op, str) and op.lower() in ("and", "or"):
            # Logical group node
            logic = op.upper()
            conditions = node.get('conditions', [])
            
            if not isinstance(conditions, list) or len(conditions) == 0:
                raise ValueError(f"Logical operator '{logic}' requires a non-empty 'conditions' list")
            
            parts = []
            for condition in conditions:
                sub_clause = self._build_where_clause_recursive(condition, params_out)
                parts.append(f"({sub_clause})")
            
            return f" {logic} ".join(parts)
        else:
            # Leaf condition node
            return self._build_leaf_condition(node, params_out)
    
    def build_where_clause(self, filters: str, params_out: List[Any]) -> str:
        """
        Build SQL WHERE clause from JSON filter string.
        
        Args:
            filters: JSON string or dict representing filter tree
            params_out: List to append parameter values to
            
        Returns:
            SQL WHERE clause string (without the 'WHERE' keyword)
            
        Raises:
            ValueError: If filters are invalid or malformed
        """
        if not filters:
            return ""
        
        # Use validation function for better error handling
        if isinstance(filters, str):
            is_valid, error_msg, filter_obj = validate_filter_json(filters)
            if not is_valid:
                # Enhanced error logging for debugging
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"JSON validation failed: {error_msg}")
                logger.error(f"Malformed JSON string: '{filters}'")
                logger.error(f"JSON length: {len(filters)}")
                if len(filters) > 0:
                    # Try to find the error position by parsing
                    try:
                        json.loads(filters)
                    except json.JSONDecodeError as e:
                        error_pos = getattr(e, 'pos', 0)
                        start = max(0, error_pos - 10)
                        end = min(len(filters), error_pos + 10)
                        context = filters[start:end]
                        logger.error(f"Context around error position {error_pos}: '{context}'")
                raise ValueError(error_msg)
        else:
            filter_obj = filters
        
        try:
            import logging
            logger = logging.getLogger(__name__)
            result = self._build_where_clause_recursive(filter_obj, params_out)
            logger.info(f"Successfully built WHERE clause: {result}")
            return result
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error building filter clause: {e}")
            raise ValueError(f"Error building filter clause: {e}")


def create_query_executor():
    """
    Create a simplified query executor that can handle any report with filters.
    
    Returns:
        Function that executes queries with filters for any allowed field set
    """
    
    def execute_query(filters: str, connection, logger, schema: str = '', query: str = '', 
                     allowed_fields: Set[str] = None, override_view_name: str = '', 
                     as_markdown: bool = False, as_json: bool = True, max_rows: int = 50000,
                     ordering_instructions: str = '', limit_instructions: str = ''):
        """
        Execute a query with optional filters on allowed fields.
        
        Args:
            filters: JSON filter string
            connection: Database connection with execute_query method
            logger: Logger instance
            schema: Optional schema name for query qualification
            query: The default SQL query to execute
            allowed_fields: Set of allowed fields for filtering
            override_view_name: Optional view name for schema qualification
            as_markdown: Whether to return results as markdown table
            as_json: Whether to return results as JSON array
            max_rows: Maximum rows to return in output
            ordering_instructions: JSON string with ordering instructions
            limit_instructions: JSON string with limit instructions
            
        Returns:
            Query results or error message
        """
        params = []
        logger.info(f"Executing report query with schema: {schema}")
        
        # Use the provided query as base
        base_query = (query or '').strip()
        if not base_query:
            logger.error("No query provided")
            return "Error: No query provided"
        
        # Qualify schema if needed
        if schema and override_view_name:
            vn = override_view_name.strip().strip('"')
            if vn:
                # Qualify quoted occurrences not already schema-qualified
                pattern_quoted = re.compile(rf'(?<!\.)"{re.escape(vn)}"')
                base_query = pattern_quoted.sub(f'{schema}."{vn}"', base_query)
                
                # Qualify unquoted occurrences not already schema-qualified
                pattern_unquoted = re.compile(rf'(?<!\.)\b{re.escape(vn)}\b')
                base_query = pattern_unquoted.sub(f'{schema}.{vn}', base_query)
        
        try:
            final_query = base_query
            
            # Apply filters if provided and allowed_fields is available
            if filters and allowed_fields:
                filter_builder = FilterBuilder(allowed_fields)
                where_clause = filter_builder.build_where_clause(filters, params)
                
                if where_clause:
                    # Insert WHERE/AND before GROUP BY / ORDER BY / HAVING if they exist
                    pattern = re.compile(r"\b(GROUP\s+BY|ORDER\s+BY|HAVING)\b", re.IGNORECASE)
                    match = pattern.search(final_query)
                    insert_pos = match.start() if match else len(final_query)
                    before = final_query[:insert_pos].rstrip()
                    after = final_query[insert_pos:]
                    
                    has_where = re.search(r"\bWHERE\b", before, re.IGNORECASE) is not None
                    connector = " AND " if has_where else " WHERE "
                    final_query = f"{before}{connector}{where_clause} {after}"
                    logger.info(f"Final query with WHERE clause: {final_query}")
                else:
                    logger.warning(f"WHERE clause is empty despite filters being provided")
            else:
                logger.warning(f"Filters not applied - filters: {filters}, allowed_fields: {allowed_fields}")
            
            # Apply ordering if provided and allowed_fields is available
            if ordering_instructions and allowed_fields:
                order_clause = parse_ordering_instructions(ordering_instructions, allowed_fields)
                if order_clause:
                    # Check if ORDER BY already exists in the query
                    existing_order_pattern = re.compile(r"\bORDER\s+BY\b", re.IGNORECASE)
                    if existing_order_pattern.search(final_query):
                        logger.warning("ORDER BY already exists in query, skipping ordering instructions")
                    else:
                        final_query = f"{final_query} {order_clause}"
                        logger.info(f"Added ORDER BY clause: {order_clause}")
                else:
                    logger.warning(f"Failed to parse ordering instructions: {ordering_instructions}")
            elif ordering_instructions:
                logger.warning(f"Ordering instructions provided but no allowed_fields available: {allowed_fields}")
            
            # Apply limiting if provided (AFTER ordering for correct Oracle FETCH FIRST syntax)
            if limit_instructions:
                limit_clause = parse_limit_instructions(limit_instructions)
                if limit_clause:
                    # Check if FETCH FIRST already exists in the query
                    existing_limit_pattern = re.compile(r"\bFETCH\s+FIRST\b", re.IGNORECASE)
                    if existing_limit_pattern.search(final_query):
                        logger.warning("FETCH FIRST already exists in query, skipping limit instructions")
                    else:
                        # Add FETCH FIRST clause at the end of the query
                        final_query = f"{final_query} {limit_clause}"
                        logger.info(f"Added Oracle FETCH FIRST clause: {limit_clause}")
                else:
                    logger.warning(f"Failed to parse limit instructions: {limit_instructions}")
            
            logger.info(f"Final query with ordering and limiting: {final_query}")
            
            result = connection.execute_query(final_query, tuple(params) if params else None)
            
            if isinstance(result, list):
                logger.info(f"Query returned {len(result)} rows")
                if as_json:
                    try:
                        json_result = json_from_rows(result, query=final_query, max_rows=max_rows)
                        return json_result
                    except Exception as e:
                        logger.error(f"Failed to render JSON: {e}")
                        return result
                elif as_markdown:
                    try:
                        md = markdown_table_from_rows(result, query=final_query, max_rows=max_rows)
                        logger.info(f"Markdown table generated: {md}")
                        return md
                    except Exception as e:
                        logger.error(f"Failed to render markdown table: {e}")
                        return result
            return result
            
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            return f"Error executing query: {e}"
    
    return execute_query


def markdown_table_from_rows(rows: List[Any], query: str, max_rows: int = None) -> str:
    """
    Convert database query output rows into a Markdown table string.

    Args:
        rows: List of row records. Each row can be a tuple/list/dict-like.
        query: The SQL query string used to fetch rows. Column headers are
               derived from the SELECT list (aliases or expressions).
        max_rows: Optional limit of rows to render. If provided and fewer than
                  total rows, a trailing note will indicate truncation.

    Returns:
        Markdown-formatted table string. Returns 'No results.' if rows is empty.
    """
    if not rows:
        return "No results."

    # Determine headers from the SELECT list of the query
    def _extract_select_headers(sql: str, fallback_cols: int) -> List[str]:
        # Find the SELECT ... FROM segment
        m = re.search(r"(?is)\bselect\b(.*?)\bfrom\b", sql)
        if not m:
            return [f"C{i+1}" for i in range(fallback_cols)]
        select_part = m.group(1)

        # Split by commas, respecting parentheses and quotes
        cols: List[str] = []
        current = []
        depth = 0
        in_squote = False
        in_dquote = False
        i = 0
        while i < len(select_part):
            ch = select_part[i]
            if ch == "'" and not in_dquote:
                in_squote = not in_squote
                current.append(ch)
                i += 1
                continue
            if ch == '"' and not in_squote:
                in_dquote = not in_dquote
                current.append(ch)
                i += 1
                continue
            if not in_squote and not in_dquote:
                if ch == '(':
                    depth += 1
                elif ch == ')':
                    depth = max(0, depth - 1)
                elif ch == ',' and depth == 0:
                    cols.append(''.join(current).strip())
                    current = []
                    i += 1
                    continue
            current.append(ch)
            i += 1
        if current:
            cols.append(''.join(current).strip())

        headers: List[str] = []
        for col in cols:
            # Prefer aliases: AS alias
            m_as = re.search(r'(?is)\bas\s+("[^"]+"|\w+)\s*$', col)
            if m_as:
                alias = m_as.group(1)
                headers.append(alias.strip('"'))
                continue
            # Otherwise, take last quoted identifier
            m_quoted = re.findall(r'"([^"]+)"', col)
            if m_quoted:
                headers.append(m_quoted[-1])
                continue
            # Otherwise, take last bare word
            tokens = re.findall(r"[A-Za-z0-9_]+", col)
            headers.append(tokens[-1] if tokens else "COL")
        # Fallback size alignment
        if not headers:
            return [f"C{i+1}" for i in range(fallback_cols)]
        return headers

    try:
        first = rows[0]
        try:
            fallback_cols = len(first) if not isinstance(first, dict) else len(first.keys())
        except Exception:
            fallback_cols = 1
        header_cells = _extract_select_headers(query, fallback_cols)
        num_cols = len(header_cells)
    except Exception:
        # Robust fallback
        try:
            num_cols = len(rows[0])
        except Exception:
            num_cols = 1
        header_cells = [f"C{i+1}" for i in range(num_cols)]

    def _escape(cell: Any) -> str:
        text = "" if cell is None else str(cell)
        return text.replace("|", "\\|")

    # Build rows
    body_rows: List[str] = []
    limit = max_rows if isinstance(max_rows, int) and max_rows > 0 else len(rows)
    emitted = 0
    for row in rows[:limit]:
        if isinstance(row, dict):
            values = [row.get(col, "") for col in header_cells]
        else:
            try:
                # sequence-based row
                values = list(row)
            except Exception:
                values = [row]
        # Pad or truncate to match header length
        if len(values) < num_cols:
            values = values + [""] * (num_cols - len(values))
        elif len(values) > num_cols:
            values = values[:num_cols]
        body_rows.append("| " + " | ".join(_escape(v) for v in values) + " |")
        emitted += 1

    # Header and separator
    header_line = "| " + " | ".join(_escape(h) for h in header_cells) + " |"
    sep_line = "| " + " | ".join(["---"] * num_cols) + " |"

    table = "\n".join([header_line, sep_line] + body_rows)
    if emitted < len(rows):
        table += f"\n\n> Showing {emitted} of {len(rows)} rows."
    return table


def json_from_rows(rows: List[Any], query: str, max_rows: int = None) -> str:
    """
    Convert database query output rows into a JSON array string.

    Args:
        rows: List of row records. Each row can be a tuple/list/dict-like.
        query: The SQL query string used to fetch rows. Column headers are
               derived from the SELECT list (aliases or expressions).
        max_rows: Optional limit of rows to render. If provided and fewer than
                  total rows, a trailing note will indicate truncation.

    Returns:
        JSON-formatted array string. Returns '[]' if rows is empty.
    """
    if not rows:
        return "[]"

    # Determine headers from the SELECT list of the query
    def _extract_select_headers(sql: str, fallback_cols: int) -> List[str]:
        # Find the SELECT ... FROM segment
        m = re.search(r"(?is)\bselect\b(.*?)\bfrom\b", sql)
        if not m:
            return [f"C{i+1}" for i in range(fallback_cols)]
        select_part = m.group(1)

        # Split by commas, respecting parentheses and quotes
        cols: List[str] = []
        current = []
        depth = 0
        in_squote = False
        in_dquote = False
        i = 0
        while i < len(select_part):
            ch = select_part[i]
            if ch == "'" and not in_dquote:
                in_squote = not in_squote
                current.append(ch)
                i += 1
                continue
            if ch == '"' and not in_squote:
                in_dquote = not in_dquote
                current.append(ch)
                i += 1
                continue
            if not in_squote and not in_dquote:
                if ch == '(':
                    depth += 1
                elif ch == ')':
                    depth = max(0, depth - 1)
                elif ch == ',' and depth == 0:
                    cols.append(''.join(current).strip())
                    current = []
                    i += 1
                    continue
            current.append(ch)
            i += 1
        if current:
            cols.append(''.join(current).strip())

        headers: List[str] = []
        for col in cols:
            # Prefer aliases: AS alias
            m_as = re.search(r'(?is)\bas\s+("[^"]+"|\w+)\s*$', col)
            if m_as:
                alias = m_as.group(1)
                headers.append(alias.strip('"'))
                continue
            # Otherwise, take last quoted identifier
            m_quoted = re.findall(r'"([^"]+)"', col)
            if m_quoted:
                headers.append(m_quoted[-1])
                continue
            # Otherwise, take last bare word
            tokens = re.findall(r"[A-Za-z0-9_]+", col)
            headers.append(tokens[-1] if tokens else "COL")
        # Fallback size alignment
        if not headers:
            return [f"C{i+1}" for i in range(fallback_cols)]
        return headers

    try:
        first = rows[0]
        try:
            fallback_cols = len(first) if not isinstance(first, dict) else len(first.keys())
        except Exception:
            fallback_cols = 1
        header_cells = _extract_select_headers(query, fallback_cols)
        num_cols = len(header_cells)
    except Exception:
        # Robust fallback
        try:
            num_cols = len(rows[0])
        except Exception:
            num_cols = 1
        header_cells = [f"C{i+1}" for i in range(num_cols)]

    # Build JSON array
    json_objects = []
    limit = max_rows if isinstance(max_rows, int) and max_rows > 0 else len(rows)
    emitted = 0
    
    for row in rows[:limit]:
        if isinstance(row, dict):
            # If row is already a dict, use it as is but ensure all headers are present
            json_obj = {}
            for col in header_cells:
                json_obj[col] = row.get(col, "")
        else:
            try:
                # Convert sequence-based row to dict
                values = list(row)
                json_obj = {}
                for i, col in enumerate(header_cells):
                    json_obj[col] = values[i] if i < len(values) else ""
            except Exception:
                # Single value case
                json_obj = {header_cells[0]: row}
        
        json_objects.append(json_obj)
        emitted += 1

    # Convert to JSON string (compact format to save tokens)
    json_str = json.dumps(json_objects, separators=(',', ':'), default=str)
    
    # Add truncation note if needed
    if emitted < len(rows):
        json_str += f" // Showing {emitted} of {len(rows)} rows."
    
    return json_str



