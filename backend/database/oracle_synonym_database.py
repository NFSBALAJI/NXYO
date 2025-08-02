"""
Custom Oracle SQLDatabase that can handle synonyms properly.
This extends LangChain's SQLDatabase to work with Oracle synonyms.
"""

from typing import Any, Dict, Iterable, List, Optional, Union
from sqlalchemy import MetaData, create_engine, text
from sqlalchemy.engine import Engine
from langchain_community.utilities.sql_database import SQLDatabase


class OracleSynonymSQLDatabase(SQLDatabase):
    """
    Extended SQLDatabase that can handle Oracle synonyms.
    Oracle synonyms don't appear in standard table reflection, so we need custom handling.
    """
    
    def __init__(
        self,
        engine: Engine,
        schema: Optional[str] = None,
        metadata: Optional[MetaData] = None,
        ignore_tables: Optional[List[str]] = None,
        include_tables: Optional[List[str]] = None,
        sample_rows_in_table_info: int = 3,
        indexes_in_table_info: bool = False,
        custom_table_info: Optional[dict] = None,
        view_support: bool = False,
        max_string_length: int = 300,
        lazy_table_reflection: bool = False,
        synonym_tables: Optional[List[str]] = None,  # NEW: explicit synonym list
    ):
        # Store synonym tables and initialize attributes before calling parent
        self._synonym_tables = synonym_tables or []
        self._include_tables = include_tables
        self._ignore_tables = ignore_tables
        self._verified_tables = []  # Initialize empty first
        
        # Filter out synonym tables from include_tables for parent constructor
        # since parent can't handle synonyms properly
        parent_include_tables = None
        if include_tables:
            # Use case-insensitive comparison for Oracle
            synonym_tables_upper = [t.upper() for t in self._synonym_tables]
            parent_include_tables = [t for t in include_tables if t.upper() not in synonym_tables_upper]
            if not parent_include_tables:  # If all tables are synonyms, don't pass include_tables
                parent_include_tables = None
        
        # Call parent constructor
        super().__init__(
            engine=engine,
            schema=schema,
            metadata=metadata,
            ignore_tables=ignore_tables,
            include_tables=parent_include_tables,  # Use filtered include_tables
            sample_rows_in_table_info=sample_rows_in_table_info,
            indexes_in_table_info=indexes_in_table_info,
            custom_table_info=custom_table_info,
            view_support=view_support,
            max_string_length=max_string_length,
            lazy_table_reflection=lazy_table_reflection,
        )
        
        # Now verify synonym tables after parent is initialized
        self._verified_tables = self._verify_synonym_tables()
    
    def _verify_synonym_tables(self) -> List[str]:
        """Verify that synonym tables actually exist and are accessible."""
        if not self._synonym_tables:
            return []
            
        verified = []
        with self._engine.connect() as conn:
            for table_name in self._synonym_tables:
                try:
                    # Test if we can access the synonym/table
                    result = conn.execute(text(f"SELECT 1 FROM {table_name} WHERE ROWNUM <= 1"))
                    result.fetchone()  # Try to fetch to confirm access
                    verified.append(table_name)
                    print(f"✓ Verified synonym/table: {table_name}")
                except Exception as e:
                    print(f"✗ Cannot access {table_name}: {e}")
                    
        return verified
    
    def get_usable_table_names(self) -> Iterable[str]:
        """Return table names, including verified synonyms."""
        # Get standard tables/views from parent
        standard_tables = list(super().get_usable_table_names())
        
        # Add verified synonym tables
        all_tables = standard_tables + self._verified_tables
        
        # Apply include/ignore filters with case-insensitive comparison for Oracle
        if self._include_tables:
            include_tables_upper = [t.upper() for t in self._include_tables]
            all_tables = [t for t in all_tables if t.upper() in include_tables_upper]
        
        if self._ignore_tables:
            ignore_tables_upper = [t.upper() for t in self._ignore_tables]
            all_tables = [t for t in all_tables if t.upper() not in ignore_tables_upper]
            
        return all_tables
    
    def get_table_info(self, table_names: Optional[List[str]] = None) -> str:
        """Get table info, handling synonyms specially."""
        if table_names is None:
            table_names = list(self.get_usable_table_names())
        
        table_info_parts = []
        
        for table_name in table_names:
            # Check if this is a synonym table (either in verified_tables or in synonym_tables list)
            # Use case-insensitive comparison for Oracle
            is_synonym = (table_name in self._verified_tables or 
                         table_name.upper() in [t.upper() for t in self._synonym_tables])
            
            if is_synonym:
                # Handle synonym table specially
                table_info_parts.append(self._get_synonym_table_info(table_name))
            else:
                # Use parent method for regular tables
                try:
                    info = super().get_table_info([table_name])
                    table_info_parts.append(info)
                except Exception as e:
                    print(f"Warning: Could not get info for {table_name}: {e}")
        
        return "\n\n".join(table_info_parts)
    
    def _get_synonym_table_info(self, table_name: str) -> str:
        """Get table info for a synonym by querying it directly."""
        try:
            with self._engine.connect() as conn:
                # Get column information - try multiple approaches
                columns = []
                unique_columns = {}
                
                # First, try to resolve the synonym to get the actual table/view
                try:
                    # Try original case first, then uppercase
                    resolve_query = f"""
                    SELECT table_owner, table_name 
                    FROM all_synonyms 
                    WHERE synonym_name = '{table_name}'
                    """
                    result = conn.execute(text(resolve_query))
                    synonym_info = result.fetchone()
                    
                    if not synonym_info:
                        # Try uppercase version
                        resolve_query = f"""
                        SELECT table_owner, table_name 
                        FROM all_synonyms 
                        WHERE UPPER(synonym_name) = '{table_name.upper()}'
                        """
                        result = conn.execute(text(resolve_query))
                        synonym_info = result.fetchone()
                    
                    if synonym_info:
                        actual_owner, actual_table = synonym_info
                        print(f"Resolved synonym {table_name} to {actual_owner}.{actual_table}")
                        
                        # Now get column info from the actual table
                        column_query = f"""
                        SELECT column_name, data_type, nullable
                        FROM all_tab_columns 
                        WHERE table_name = '{actual_table}'
                        AND owner = '{actual_owner}'
                        ORDER BY column_id
                        """
                        result = conn.execute(text(column_query))
                        columns = result.fetchall()
                        print(f"Found {len(columns)} columns for {table_name} (resolved from {actual_owner}.{actual_table})")
                    else:
                        print(f"Could not resolve synonym {table_name}")
                        
                except Exception as e:
                    print(f"Synonym resolution failed for {table_name}: {e}")
                
                # If synonym resolution failed, try direct approach
                if not columns:
                    try:
                        # Try to get columns directly from the synonym - try both cases
                        direct_query = f"""
                        SELECT column_name, data_type, nullable
                        FROM all_tab_columns 
                        WHERE table_name = '{table_name}'
                        AND owner IN (
                            SELECT table_owner FROM all_synonyms 
                            WHERE synonym_name = '{table_name}'
                            UNION
                            SELECT SYS_CONTEXT('USERENV', 'CURRENT_SCHEMA') FROM DUAL
                        )
                        ORDER BY column_name
                        """
                        result = conn.execute(text(direct_query))
                        columns = result.fetchall()
                        
                        if not columns:
                            # Try uppercase version
                            direct_query = f"""
                            SELECT column_name, data_type, nullable
                            FROM all_tab_columns 
                            WHERE UPPER(table_name) = '{table_name.upper()}'
                            AND owner IN (
                                SELECT table_owner FROM all_synonyms 
                                WHERE UPPER(synonym_name) = '{table_name.upper()}'
                                UNION
                                SELECT SYS_CONTEXT('USERENV', 'CURRENT_SCHEMA') FROM DUAL
                            )
                            ORDER BY column_name
                            """
                            result = conn.execute(text(direct_query))
                            columns = result.fetchall()
                        
                        print(f"Found {len(columns)} columns for {table_name} (direct approach)")
                    except Exception as e:
                        print(f"Direct column query failed for {table_name}: {e}")
                
                # If that failed, try using user_tab_columns (for objects in current schema)
                if not columns:
                    try:
                        user_query = f"""
                        SELECT column_name, data_type, nullable
                        FROM user_tab_columns 
                        WHERE table_name = '{table_name}'
                        ORDER BY column_name
                        """
                        result = conn.execute(text(user_query))
                        columns = result.fetchall()
                        print(f"Found {len(columns)} columns in user schema for {table_name}")
                    except Exception as e:
                        print(f"User schema query failed for {table_name}: {e}")
                
                # Build table info string
                info_parts = [f"Table: {table_name} (Oracle Synonym)"]
                
                if columns:
                    # Remove duplicates and ensure proper column info
                    unique_columns = {}
                    for col in columns:
                        col_name = col[0]
                        if col_name not in unique_columns:
                            unique_columns[col_name] = {
                                'type': col[1],
                                'nullable': col[2] if len(col) > 2 else 'Y'
                            }
                    
                    info_parts.append("Columns:")
                    for col_name, col_info in unique_columns.items():
                        null_str = "NULL" if col_info['nullable'] == 'Y' else "NOT NULL"
                        info_parts.append(f"  {col_name} ({col_info['type']}) {null_str}")
                else:
                    info_parts.append("Columns: Unable to retrieve column information")
                
                # Get sample rows
                if self._sample_rows_in_table_info > 0 and unique_columns:
                    try:
                        sample_query = f"SELECT * FROM {table_name} WHERE ROWNUM <= {self._sample_rows_in_table_info}"
                        result = conn.execute(text(sample_query))
                        rows = result.fetchall()
                        
                        if rows:
                            info_parts.append(f"\nSample rows ({len(rows)}):")
                            # Get column names in order
                            col_names = list(unique_columns.keys())
                            if col_names:
                                info_parts.append(" | ".join(col_names))
                                info_parts.append("-" * 50)
                                
                                for row in rows:
                                    # Ensure we don't exceed the number of columns
                                    row_values = []
                                    for i, col_name in enumerate(col_names):
                                        if i < len(row):
                                            val = str(row[i]) if row[i] is not None else 'None'
                                        else:
                                            val = 'N/A'
                                        row_values.append(val)
                                    
                                    row_str = " | ".join(row_values)
                                    if len(row_str) > self._max_string_length:
                                        row_str = row_str[:self._max_string_length] + "..."
                                    info_parts.append(row_str)
                    except Exception as e:
                        info_parts.append(f"Could not get sample rows: {e}")
                
                return "\n".join(info_parts)
                
        except Exception as e:
            return f"Table: {table_name} (Oracle Synonym - Error getting info: {e})"


def create_oracle_synonym_database(
    engine: Engine,
    schema: Optional[str] = None,
    synonym_tables: Optional[List[str]] = None,
    **kwargs
) -> OracleSynonymSQLDatabase:
    """
    Factory function to create an Oracle-compatible SQLDatabase with synonym support.
    
    Args:
        engine: SQLAlchemy engine
        schema: Oracle schema name
        synonym_tables: List of synonym names to include
        **kwargs: Additional arguments passed to OracleSynonymSQLDatabase
    
    Returns:
        OracleSynonymSQLDatabase instance
    """
    return OracleSynonymSQLDatabase(
        engine=engine,
        schema=schema,
        synonym_tables=synonym_tables,
        view_support=True,
        **kwargs
    )
