"""
Hybrid Database Execution Node
Combines direct SQL execution with LLM-based result formatting for optimal performance and insights.
"""

from typing import Dict, Any, List, Tuple
from backend.state import State
from backend.oracle_db import OracleDB
from backend.llm_model import GroqLLM
from backend.utils import retry_on_rate_limit
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.prompts import PromptTemplate
import json


def hybrid_database_execution_node(state: State, model: str = None) -> dict:
    """
    Hybrid approach: Direct SQL execution + LLM-based result formatting.
    
    This combines the reliability and performance of direct database execution
    with the intelligence of LLM-based result interpretation and formatting.
    
    Args:
        state: Current state containing validated sql_query
        model: Optional model name for LLM inference
        
    Returns:
        dict: Contains formatted results with business insights
    """
    if not state.get('sql_query'):
        return {"complete_context": "Error: No SQL query available for execution"}
    
    sql_query = state['sql_query']
    question = state['query']
    
    try:
        # Step 1: Direct Database Execution (Fast & Reliable)
        raw_results, column_names, execution_info = execute_sql_directly(sql_query)
        
        # Step 2: LLM-based Result Formatting (Intelligent & Contextual)
        formatted_results = format_results_with_llm(
            raw_results, column_names, sql_query, question, model
        )
        
        return {"complete_context": formatted_results}
        
    except Exception as e:
        return {"complete_context": f"Error executing database query: {str(e)}"}


def execute_sql_directly(sql_query: str) -> Tuple[List[Tuple], List[str], Dict[str, Any]]:
    """
    Execute SQL query directly against the database using connection pool.
    
    Args:
        sql_query: SQL query to execute
        
    Returns:
        Tuple containing:
        - raw_results: List of result tuples
        - column_names: List of column names  
        - execution_info: Metadata about execution
    """
    from backend.connection_pool import get_pooled_oracle
    
    ora_db = get_pooled_oracle()
    
    try:
        ora_db.connect()
        
        # Execute query and get results
        cursor = ora_db.connection.cursor()
        cursor.execute(sql_query)
        
        # Get column names
        column_names = [desc[0] for desc in cursor.description] if cursor.description else []
        
        # Fetch all results
        raw_results = cursor.fetchall()
        
        # Execution metadata
        execution_info = {
            "row_count": len(raw_results),
            "column_count": len(column_names),
            "query_executed": sql_query.strip()
        }
        
        cursor.close()
        
        return raw_results, column_names, execution_info
        
    finally:
        ora_db.close()


def format_results_with_llm(
    raw_results: List[Tuple], 
    column_names: List[str], 
    sql_query: str, 
    original_question: str,
    model: str = None
) -> str:
    """
    Use LLM to format raw database results into business-friendly insights.
    
    Args:
        raw_results: Raw query results from database
        column_names: Column names from query
        sql_query: Original SQL query executed
        original_question: User's original question
        model: Optional model name
        
    Returns:
        str: Formatted markdown results with business insights
    """
    
    # Initialize LLM
    if not model:
        llm = GroqLLM().get_model()
    else:
        llm = GroqLLM(model).get_model()
    
    # Convert results to readable format
    results_summary = prepare_results_for_llm(raw_results, column_names)
    
    # Create formatting prompt
    formatting_prompt = PromptTemplate(
        template="""
You are a business intelligence analyst for a law firm. Format the following SQL query results into a clear, insightful business report.

**Original Question:** {question}

**SQL Query Executed:** 
```sql
{query}
```

**Query Results:**
{results}

**Instructions:**
1. Present results in clean markdown tables where appropriate
2. Add business insights and context (e.g., "Attorney B shows 40% higher realization")
3. Highlight key trends, patterns, or notable findings
4. Use professional, business-friendly language
5. Include relevant calculations or percentages where helpful
6. If results show financial data, format currency appropriately
7. Suggest actionable insights where relevant

**Format your response in markdown with:**
- Executive summary (2-3 sentences)
- Detailed results (tables/lists as appropriate)
- Key insights and recommendations
""",
        input_variables=["question", "query", "results"]
    )
    
    # Generate formatted response
    chain = formatting_prompt | llm
    
    try:
        response = retry_on_rate_limit(
            chain.invoke, 
            {
                "question": original_question,
                "query": sql_query,
                "results": results_summary
            }
        )
        
        return response.content
        
    except Exception as e:
        # Fallback to basic formatting if LLM fails
        return format_results_basic(raw_results, column_names, sql_query)


def prepare_results_for_llm(raw_results: List[Tuple], column_names: List[str]) -> str:
    """
    Convert raw database results into a format suitable for LLM processing.
    
    Args:
        raw_results: Raw query results
        column_names: Column names
        
    Returns:
        str: Formatted results string for LLM
    """
    if not raw_results:
        return "No results returned from the query."
    
    # Limit results for LLM context (prevent token overflow)
    max_rows = 50
    limited_results = raw_results[:max_rows]
    
    # Format results without pandas dependency
    try:
        # Format as table with basic statistics
        results_text = f"Query returned {len(raw_results)} total rows"
        if len(raw_results) > max_rows:
            results_text += f" (showing first {max_rows} rows)"
        
        results_text += f"\n\nColumns: {', '.join(column_names)}\n\n"
        
        # Create simple table format
        if column_names and limited_results:
            # Header
            results_text += "| " + " | ".join(column_names) + " |\n"
            results_text += "| " + " | ".join(["---"] * len(column_names)) + " |\n"
            
            # Data rows
            for row in limited_results:
                formatted_row = []
                for value in row:
                    if value is None:
                        formatted_row.append("NULL")
                    elif isinstance(value, (int, float)):
                        formatted_row.append(str(value))
                    else:
                        formatted_row.append(str(value)[:50])  # Truncate long strings
                results_text += "| " + " | ".join(formatted_row) + " |\n"
        
        # Add summary statistics for numeric columns
        numeric_stats = calculate_numeric_stats(limited_results, column_names)
        if numeric_stats:
            results_text += "\n\n**Summary Statistics:**\n"
            for col, stats in numeric_stats.items():
                results_text += f"- {col}: Min={stats['min']}, Max={stats['max']}, Mean={stats['mean']:.2f}\n"
        
        return results_text
        
    except Exception as e:
        # Fallback to simple formatting
        results_text = f"Query returned {len(raw_results)} rows\n"
        results_text += f"Columns: {', '.join(column_names)}\n\n"
        
        for i, row in enumerate(limited_results):
            row_data = dict(zip(column_names, row))
            results_text += f"Row {i+1}: {row_data}\n"
        
        return results_text


def calculate_numeric_stats(results: List[Tuple], column_names: List[str]) -> Dict[str, Dict[str, float]]:
    """
    Calculate basic statistics for numeric columns without pandas.
    
    Args:
        results: Raw query results
        column_names: Column names
        
    Returns:
        Dict containing statistics for numeric columns
    """
    if not results or not column_names:
        return {}
    
    stats = {}
    
    for col_idx, col_name in enumerate(column_names):
        numeric_values = []
        
        # Extract numeric values from this column
        for row in results:
            if col_idx < len(row) and isinstance(row[col_idx], (int, float)):
                numeric_values.append(float(row[col_idx]))
        
        # Calculate stats if we have numeric values
        if numeric_values:
            stats[col_name] = {
                'min': min(numeric_values),
                'max': max(numeric_values),
                'mean': sum(numeric_values) / len(numeric_values)
            }
    
    return stats


def format_results_basic(raw_results: List[Tuple], column_names: List[str], sql_query: str) -> str:
    """
    Basic fallback formatting without LLM (in case LLM fails).
    
    Args:
        raw_results: Raw query results
        column_names: Column names
        sql_query: SQL query
        
    Returns:
        str: Basic formatted results
    """
    if not raw_results:
        return "## Query Results\n\nNo results returned from the query."
    
    results = "## Query Results\n\n"
    results += f"**Query Executed:**\n```sql\n{sql_query}\n```\n\n"
    results += f"**Results:** {len(raw_results)} rows returned\n\n"
    
    # Create simple table
    if column_names:
        # Header
        results += "| " + " | ".join(column_names) + " |\n"
        results += "| " + " | ".join(["---"] * len(column_names)) + " |\n"
        
        # Data rows (limit to first 20 for readability)
        for row in raw_results[:20]:
            formatted_row = []
            for value in row:
                if value is None:
                    formatted_row.append("NULL")
                elif isinstance(value, (int, float)):
                    formatted_row.append(str(value))
                else:
                    formatted_row.append(str(value)[:50])  # Truncate long strings
            results += "| " + " | ".join(formatted_row) + " |\n"
        
        if len(raw_results) > 20:
            results += f"\n*Showing first 20 of {len(raw_results)} total rows*\n"
    
    return results


# Integration function for workflow
def get_hybrid_database_execution_node():
    """
    Factory function to get the hybrid database execution node.
    This can be used to replace the current database_execution_node in workflows.
    """
    return hybrid_database_execution_node


# Example usage and testing
if __name__ == "__main__":
    # Test with sample state
    test_state = State({
        'query': 'What is the total revenue by attorney?',
        'sql_query': 'SELECT attorney_name, SUM(revenue) as total_revenue FROM ezx_attorney_revenue_v GROUP BY attorney_name, matter_id'
    })
    
    result = hybrid_database_execution_node(test_state)
    print("Hybrid Execution Result:")
    print(result['complete_context'])
