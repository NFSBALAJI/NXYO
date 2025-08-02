from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits.sql.toolkit import SQLDatabaseToolkit
from sqlalchemy import create_engine

def get_sql_toolkit(llm, user_id: str = None):
    """
    Get SQL toolkit using user-specific database connection.
    
    Args:
        llm: Language model instance
        user_id: User ID for user-specific database connection (required)
        
    Returns:
        SQLDatabaseToolkit: Database toolkit instance
        
    Raises:
        ValueError: If user_id is not provided or user database cannot be accessed
    """
    if user_id:
        print(f"[DB_TOOLS] Getting SQL toolkit for user {user_id}")
        from backend.user_management.user_connection_pool import get_user_pooled_database
        
        db = get_user_pooled_database(user_id)
        if db:
            return SQLDatabaseToolkit(db=db, llm=llm)
        else:
            print(f"[DB_TOOLS] Failed to get user-specific database for user {user_id}")
            raise ValueError(f"Unable to initialize database connection for user {user_id}")
    
    # No fallback - user_id is required
    print(f"[DB_TOOLS] ERROR: No user_id provided - user authentication required")
    raise ValueError("User authentication required for database access")

def get_db_dialect(user_id: str = None):
    """
    Get database dialect using user-specific or global database connection.
    
    Args:
        user_id: Optional user ID for user-specific database connection
        
    Returns:
        Database dialect
    """
    if user_id:
        from backend.user_management.user_connection_pool import get_user_pooled_database
        
        db = get_user_pooled_database(user_id)
        if db:
            return db.dialect
        else:
            print(f"[DB_TOOLS] Failed to get user-specific database for dialect")
            raise ValueError(f"Unable to get database dialect for user {user_id}")
    
    # No fallback - user_id is required
    print(f"[DB_TOOLS] ERROR: No user_id provided for get_db_dialect")
    raise ValueError("User authentication required for database access")

def get_info_from_db(state, model: str = None, user_id: str = None):
    """
    Get information from database using user-specific database connection.
    
    Args:
        state: Current state containing query
        model: Optional model name for LLM
        user_id: User ID for user-specific database connection (required)
        
    Returns:
        dict: Contains database query results or error message
    """
    from backend.ai.Prompts import GET_INFO_FROM_DB_PROMPT
    from langchain_core.messages import HumanMessage, AIMessage
    from langgraph.prebuilt import create_react_agent
    
    # Extract user_id from state if not provided directly
    if not user_id and hasattr(state, 'get'):
        user_id = state.get('user_id')
    
    # Require user authentication - no fallback to global pools
    if not user_id:
        print(f"[DB_TOOLS] ERROR: No user_id provided for database access")
        return {'complete_context': "Error: User authentication required for database access"}
    
    # Setup database connection and tools using user-specific pools
    print(f"[DB_TOOLS] Using user-specific database for user {user_id}")
    from backend.user_management.user_connection_pool import get_user_pooled_database
    
    # Get user-specific database and tools
    db = get_user_pooled_database(user_id)
    if not db:
        print(f"[DB_TOOLS] Failed to get user-specific database for user {user_id}")
        return {'complete_context': f"Error: Unable to initialize database connection for user {user_id}"}
    
    if not model:
        from backend.ai.llm_model import GroqLLM
        llm = GroqLLM().get_model()
    else:
        from backend.ai.llm_model import GroqLLM
        llm = GroqLLM(model).get_model()
    
    toolkit = SQLDatabaseToolkit(db=db, llm=llm)
    dialect = db.dialect
    
    agent_exec = create_react_agent(llm,
                                    prompt=GET_INFO_FROM_DB_PROMPT.format(dialect=dialect, tok_k=100),
                                    tools=toolkit.get_tools())
    
    message = HumanMessage(content=state['query'])
    output = agent_exec.invoke({"messages": [message]})
    messages = output['messages']
    if isinstance(messages[-1], AIMessage):
        content = messages[-1].content
    else:
        content = "No Response"
    return {'complete_context': content}
