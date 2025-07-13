"""
Workflow methods for the LangGraph workflow nodes.
Contains various utility functions and decision nodes for the workflow.
"""

from backend.ai_tools import InternalToolkit
from backend.state import State
from backend.llm_model import GroqLLM
from backend.db_tools import get_sql_toolkit
from backend.Prompts import THINGS_TOCONSIDER_FOR_DB
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.prebuilt import create_react_agent


def check_database_considerations(state: State, model: str = None) -> dict:
    """
    Check if the generated SQL query takes all database considerations into account.
    
    This function uses an LLM agent with database schema tools to analyze whether 
    a generated SQL query properly follows database-specific requirements and 
    constraints for law firm data analysis.
    
    Args:
        state: The current state containing the SQL query to validate (from state['sql_query'])
        model: Optional model name to use for LLM inference
        
    Returns:
        dict: Contains 'database_considerations_met' boolean and 'validation_reason' 
              string explaining why validation failed (if applicable)
    """
    
    # Check if SQL query exists in state
    sql_query = state.get('sql_query', '')
    if not sql_query:
        return {
            "database_considerations_met": False,
            "validation_reason": "No SQL query found in state to validate"
        }
    
    prompt_template = """
    You are an expert SQL query validator for a law firm database system with access to database schema tools. 
    Your PRIMARY GOAL is to VALIDATE if the given SQL query properly follows database requirements - DO NOT execute the query.
    
    IMPORTANT: Use schema tools (list_tables, describe_table, get_sample_data) ONLY to understand database structure for validation. 
    DO NOT run the actual SQL query or retrieve data - your job is SQL query validation, not data retrieval.

    Database Considerations to Validate Against:
    {database_considerations}
    
    CASE VALUE INTERPRETATION RULE:
    When validating queries where users mention "case value", verify that the query uses collection time amount (billed time amount) unless the context clearly indicates a different amount type is needed. This is critical for accurate financial analysis as "case value" typically refers to the monetary value collected from the case.
    
    SQL Query to Validate: 
    {sql_query}
    
    VALIDATION PROCESS:
    1. Use schema tools to understand the table structures referenced in the query
    2. Validate the SQL query against these specific considerations:
       - Proper column selection (not SELECT *)
       - CRITICAL: For ezx_attorney_revenue_v table queries, MUST group by matter_id (either alone or with other columns). 
         The revenue table contains transaction-level data, so grouping by matter is MANDATORY to get meaningful results.
         Valid: GROUP BY matter_id OR GROUP BY matter_id, practice_area OR GROUP BY practice_area, matter_id
         Invalid: GROUP BY practice_area (without matter_id)
       - Correct JOIN conditions if multiple tables used
       - Proper filtering for financial activities
       - Appropriate aggregation functions (SUM/COUNT instead of AVG where specified)
       - Correct handling of billing methods and closed matters
       - Percentage calculations instead of floats for rates
    
    CRITICAL: Focus on SQL query structure validation against the database considerations, not data execution.
    
    After your analysis, provide a final assessment:
    - If the query follows ALL database considerations, respond with: "VALIDATION_RESULT: TRUE"
    - If the query violates any considerations, respond with: "VALIDATION_RESULT: FALSE - [specific reason for failure]"
    
    Make your final assessment clear and specific about which rules were violated.
    """
    
    # Initialize LLM
    if not model:
        llm = GroqLLM().get_model()
    else:
        llm = GroqLLM(model).get_model()
    
    # Get SQL toolkit for schema access
    sql_toolkit = get_sql_toolkit(llm)
    tools = sql_toolkit.get_tools()

    internal_toolkit = InternalToolkit()
    tools.extend(internal_toolkit.get_tools())
    
    # Create agent with database tools
    agent_exec = create_react_agent(
        llm, 
        tools=tools, 
        prompt=prompt_template.format(
            database_considerations=THINGS_TOCONSIDER_FOR_DB,
            sql_query=sql_query
        )
    )
    
    # Execute validation
    message = HumanMessage(content=f"Validate this SQL query for database considerations: {sql_query}")
    output = agent_exec.invoke({"messages": [message]})
    messages = output['messages']
    
    if isinstance(messages[-1], AIMessage):
        content = messages[-1].content
    else:
        content = "No Response"
    
    # Parse response - look for VALIDATION_RESULT pattern
    response_content = content.strip()
    
    if "VALIDATION_RESULT: TRUE" in response_content.upper():
        return {
            "database_considerations_met": True,
            "validation_reason": "SQL query follows all database considerations"
        }
    elif "VALIDATION_RESULT: FALSE" in response_content.upper():
        # Extract the reason after "FALSE - "
        false_index = response_content.upper().find("VALIDATION_RESULT: FALSE")
        if false_index != -1:
            reason_part = response_content[false_index + len("VALIDATION_RESULT: FALSE"):].strip()
            if reason_part.startswith(" - "):
                reason = reason_part[3:].strip()
            elif reason_part.startswith("-"):
                reason = reason_part[1:].strip()
            else:
                reason = reason_part.strip() if reason_part else "Database considerations not met"
        else:
            reason = "Database considerations not met"
        
        return {
            "database_considerations_met": False,
            "validation_reason": reason
        }
    else:
        # Fallback parsing for older response format
        response_upper = response_content.upper()
        considerations_met = "TRUE" in response_upper and "FALSE" not in response_upper.split("TRUE")[-1]
        
        if considerations_met:
            return {
                "database_considerations_met": True,
                "validation_reason": "SQL query follows all database considerations"
            }
        else:
            return {
                "database_considerations_met": False,
                "validation_reason": "Database considerations not met - see validation details"
            }


def db_query_node(state: State, model: str = None) -> dict:
    """
    Generate SQL query based on database considerations without executing it.
    
    This function creates an SQL query for the user's question while following
    database-specific requirements and constraints for law firm data analysis.
    It also learns from previous validation failures to improve the query.
    
    Args:
        state: The current state containing the user query and any validation feedback
        model: Optional model name to use for LLM inference
        
    Returns:
        dict: Contains 'sql_query' string with the generated SQL query
    """
    from backend.oracle_db import OracleDB
    from sqlalchemy import create_engine
    from langchain_community.utilities import SQLDatabase
    from backend.ai_tools import InternalToolkit
    from backend.utils import retry_on_rate_limit
    from backend.Prompts import DATA_BASE_NODE_PROMPT
    
    # Setup database connection for schema access
    ora_db = OracleDB()
    engine = create_engine(ora_db.get_conn_str())
    db = SQLDatabase(engine)
    question = state['query']
    
    # Get validation feedback from previous attempts
    validation_reason = state.get('validation_reason', '')
    retry_count = state.get('validation_retry_count', 0)
    previous_query = state.get('sql_query', '')
    
    # Initialize LLM
    if not model:
        llm = GroqLLM().get_model()
    else:
        llm = GroqLLM(model).get_model()
    
    # Setup tools for database schema access
    internal_toolkit = InternalToolkit()
    tools = internal_toolkit.get_tools()
    tools.extend(get_sql_toolkit(llm).get_tools())
    
    # Build validation feedback section
    feedback_section = ""
    if retry_count > 0 and validation_reason:
        feedback_section = f"""
    
    PREVIOUS VALIDATION FEEDBACK:
    Attempt #{retry_count}: The previous query failed validation with this feedback:
    "{validation_reason}"
    
    Previous Query: {previous_query}
    
    IMPORTANT: Fix the specific issues mentioned in the validation feedback above.
    Learn from the validation failure and generate a corrected query that addresses these specific problems.
    
    CASE VALUE REMINDER: If the query involves "case value", ensure you're using collection time amount (billed time amount) unless explicitly stated otherwise.
    """
    
    # Create specialized prompt for SQL query generation with feedback
    query_generation_prompt = f"""
    You are an expert SQL query generator for a law firm database system.
    Your PRIMARY GOAL is to GENERATE a SQL query that answers the user's question while following database considerations.
    
    IMPORTANT: Use schema tools to understand database structure, but DO NOT execute the final query - only generate it.
    
    Database Considerations to Follow:
    {THINGS_TOCONSIDER_FOR_DB}
    
    CASE VALUE INTERPRETATION GUIDANCE:
    When user mentions "case value" in their query, interpret this as collection time amount (billed time amount from revenue) unless the context explicitly indicates they need a different amount type. Examples:
    - "What's the average case value?" → Use collection time amount (billed time amount)
    - "Show case values by practice area" → Use collection time amount (billed time amount)  
    - "Case value vs billing amount comparison" → Context suggests different amounts, clarify or use both
    This ensures accurate financial reporting that reflects actual collected revenue.
    
    Database Dialect: {db.dialect}
    
    CRITICAL REQUIREMENTS:
    1. For ezx_attorney_revenue_v table queries, MUST group by matter_id (either alone or with other columns)
    2. Use specific column names, never SELECT *
    3. Consider only closed matters for averages unless specified otherwise
    4. Use SUM/COUNT instead of AVG for proper calculations when dealing with matter-level data
    5. Use percentage calculations instead of floats for rates
    6. Filter out matters without financial activities unless explicitly requested
    {feedback_section}
    
    Your response should end with:
    GENERATED_SQL_QUERY:
    [Your SQL query here]
    
    Make sure the generated query follows all database considerations and answers the user's question effectively.
    """
    
    # Create agent for SQL query generation
    sql_agent = create_react_agent(
        llm, 
        tools=tools, 
        prompt=query_generation_prompt
    )
    
    # Generate SQL query using retry mechanism
    message = HumanMessage(content=f"Generate a SQL query to answer: {question}")
    
    try:
        res = retry_on_rate_limit(
            sql_agent.invoke, 
            {'messages': [message]}, 
            {'recursion_limit': 40}
        )
        messages = res['messages']
        
        if isinstance(messages[-1], AIMessage):
            content = messages[-1].content
        else:
            content = "No Response"
        
        # Extract SQL query from response
        sql_query = extract_sql_from_response(content)
        
        return {"sql_query": sql_query}
        
    except Exception as e:
        print(f"Error in db_query_node: {e}")
        return {"sql_query": ""}


def extract_sql_from_response(response_content: str) -> str:
    """
    Extract SQL query from agent response.
    
    Args:
        response_content: The agent's response content
        
    Returns:
        str: Extracted SQL query or empty string if not found
    """
    # Look for SQL query after GENERATED_SQL_QUERY marker
    if "GENERATED_SQL_QUERY:" in response_content:
        sql_start = response_content.find("GENERATED_SQL_QUERY:") + len("GENERATED_SQL_QUERY:")
        sql_query = response_content[sql_start:].strip()
        
        # Clean up common formatting
        sql_query = sql_query.replace("```sql", "").replace("```", "").strip()
        
        return sql_query
    
    # Fallback: look for SQL patterns in the response
    import re
    
    # Look for SELECT statements
    select_pattern = r'SELECT[\s\S]*?(?=\n\n|\Z|GENERATED_SQL_QUERY|$)'
    matches = re.findall(select_pattern, response_content, re.IGNORECASE | re.MULTILINE)
    
    if matches:
        # Return the last (most complete) SELECT statement
        return matches[-1].strip()
    
    return ""


def database_execution_node(state: State, model: str = None) -> dict:
    """
    Execute the validated SQL query against the database and return results.
    
    This function takes a validated SQL query from state and executes it,
    returning the results and formatted answer.
    
    Args:
        state: The current state containing the validated sql_query
        model: Optional model name to use for LLM inference
        
    Returns:
        dict: Contains 'complete_context' with formatted results and answer
    """
    from backend.oracle_db import OracleDB
    from sqlalchemy import create_engine
    from langchain_community.utilities import SQLDatabase
    from backend.ai_tools import InternalToolkit
    from backend.utils import retry_on_rate_limit
    from backend.Prompts import DATA_BASE_NODE_PROMPT
    from backend.llm_model import GroqLLM
    from langgraph.prebuilt import create_react_agent
    from langchain_core.messages import HumanMessage, AIMessage
    
    # Check if we have a validated SQL query
    if not state.get('sql_query'):
        return {"complete_context": "Error: No SQL query available for execution"}
    
    # Setup database connection
    ora_db = OracleDB()
    engine = create_engine(ora_db.get_conn_str())
    db = SQLDatabase(engine)
    
    # Initialize LLM
    if not model:
        llm = GroqLLM().get_model()
    else:
        llm = GroqLLM(model).get_model()
    
    # Setup tools for database access
    internal_toolkit = InternalToolkit()
    tools = internal_toolkit.get_tools()
    tools.extend(get_sql_toolkit(llm).get_tools())
    
    # Create execution prompt that uses the pre-generated query
    execution_prompt = f"""
    You are an expert SQL execution agent for a law firm database system.
    A SQL query has already been generated and validated. Your job is to execute it and provide a formatted answer.
    
    Database Dialect: {db.dialect}
    
    Pre-validated SQL Query: {state['sql_query']}
    
    INSTRUCTIONS:
    1. Execute the provided SQL query exactly as given (it has already been validated)
    2. Format the results in a clear, business-friendly manner
    3. Include relevant context and insights from the data
    4. Add contextual notes where appropriate (e.g., "Attorney B shows 40% higher realization")
    5. Format your final response in markdown
    
    Original Question: {state['query']}
    
    Execute the query and provide a comprehensive answer based on the results.
    """
    
    # Create agent for SQL execution
    sql_agent = create_react_agent(
        llm, 
        tools=tools, 
        prompt=execution_prompt
    )
    
    # Execute the query
    message = HumanMessage(content=f"Execute this validated SQL query and provide analysis: {state['sql_query']}")
    
    try:
        res = retry_on_rate_limit(
            sql_agent.invoke, 
            {'messages': [message]}, 
            {'recursion_limit': 40}
        )
        messages = res['messages']
        
        if isinstance(messages[-1], AIMessage):
            content = messages[-1].content
        else:
            content = "No Response"
        
        print("#############################\n", content, "\n#############################")
        return {"complete_context": content}
        
    except Exception as e:
        print(f"Error in database_execution_node: {e}")
        return {"complete_context": f"Error executing database query: {str(e)}"}


def check_database_validation_result(state: State) -> str:
    """
    Check the validation result of the database considerations.
    
    This function analyzes the state to determine if the database validation
    was successful or if there were issues that need to be addressed.
    
    Args:
        state: The current state containing the validation result
        
    Returns:
        str: Summary of the validation result and next steps
    """
    validation_met = state.get("database_considerations_met", False)
    reason = state.get("validation_reason", "")
    
    if validation_met:
        return "Database considerations met. You can proceed with the analysis."
    else:
        return f"Database considerations not met: {reason}. Please revise the query."


def check_database_validation_result(state: State) -> str:
    """
    Conditional edge function to route based on database validation results.
    
    Args:
        state: Current state containing database_considerations_met
        
    Returns:
        str: Next node to execute based on validation result
    """
    if state.get('database_considerations_met', False):
        return "db_execution"
    else:
        return "db_query_generation"  # Regenerate query if validation failed



