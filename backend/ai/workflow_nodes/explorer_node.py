import uuid
from typing import Dict
from backend.ai.llm_model import GroqLLM
from backend.ai.Prompts import WORKER_PROMPT
from backend.streaming.state import WorkerState
from backend.logging.logging_config import get_component_logger
from langchain_tavily import TavilySearch
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.prebuilt import create_react_agent


def explorer_node(state: WorkerState, model: str = None) -> dict:
    """
    Explorer node that uses user-specific database connections and tools.
    Falls back to global pools if user_id is not available.
    """
    # Get thread_id for logging correlation
    thread_id = getattr(state, 'thread_id', None) or str(uuid.uuid4())
    logger = get_component_logger("explorer_node", thread_id=thread_id)
    
    logger.info("Entering explorer node", extra={
        "workflow_step": "explorer_node_start",
        "thread_id": thread_id
    })
    
    # Extract user_id from state if available (could be WorkerState or have user_id in context)
    user_id = None
    
    # Try to get user_id from state (different approaches for different state types)
    if hasattr(state, 'get'):
        user_id = state.get('user_id')
    elif isinstance(state, dict) and 'user_id' in state:
        user_id = state['user_id']
    
    # Check if step has any context that might contain user_id
    step = state['step']
    
    # Setup database connection and tools based on user_id availability
    if user_id:
        logger.info("Using user-specific pools for database connection", extra={
            "workflow_step": "explorer_node_user_pools",
            "thread_id": thread_id,
            "user_id": user_id
        })
        
        # Use user-specific pools for database schema isolation
        from backend.user_management.user_connection_pool import get_user_pooled_database, get_user_pooled_tools
        
        # Get cached database connection and tools for this specific user
        db = get_user_pooled_database(user_id)
        llm = GroqLLM(model).get_model() if model else GroqLLM().get_model()
        tools_from_pool = get_user_pooled_tools(user_id, llm)
        
        if not db or not tools_from_pool:
            logger.error("Failed to get user pools, falling back to global pools", extra={
                "workflow_step": "explorer_node_fallback",
                "thread_id": thread_id,
                "user_id": user_id
            })
            user_id = None  # Force fallback
        else:
            # Extract SQL tools from user pool
            sql_tools = [tool for tool in tools_from_pool if hasattr(tool, 'name') and 'sql' in tool.name.lower()]
            logger.info("Successfully initialized user-specific database tools", extra={
                "workflow_step": "explorer_node_user_tools_ready",
                "thread_id": thread_id,
                "user_id": user_id,
                "details": {"sql_tools_count": len(sql_tools)}
            })
    
    if not user_id:
        logger.info("No user_id available, using global database pools", extra={
            "workflow_step": "explorer_node_global_pools",
            "thread_id": thread_id
        })
        
        # Fallback to direct database connection (original logic)
        from sqlalchemy import create_engine
        from backend.database.oracle_db import OracleDB
        from langchain_community.utilities import SQLDatabase
        from langchain_community.agent_toolkits.sql.toolkit import SQLDatabaseToolkit
        
        ora_db = OracleDB(schema="AI_DEMO")  # TODO: Pass correct schema dynamically
        engine = create_engine(ora_db.get_conn_str())
        db = get_user_pooled_database(user_id)
        llm = GroqLLM(model).get_model() if model else GroqLLM().get_model()
        sql_toolkit = SQLDatabaseToolkit(db=db, llm=llm)
        sql_tools = sql_toolkit.get_tools()
        logger.info("Using global database connection", extra={
            "workflow_step": "explorer_node_global_connection",
            "thread_id": thread_id,
            "details": {"sql_tools_count": len(sql_tools)}
        })
    
    # Add Tavily search tool
    tavily_tool = TavilySearch(max_results=5, topic="general")
    tools = [tavily_tool]
    tools.extend(sql_tools)
    
    # Add human clarification tool for ambiguous queries
    from backend.ai.ai_tools import human_clarification_tool
    tools.append(human_clarification_tool)
    
    # Create React agent with the appropriate tools
    agent_exec = create_react_agent(llm, tools=tools, prompt=WORKER_PROMPT)
    
    query = (f"You are given a task to do the analysis based on context. Context is a one step of a plan to answer query for a law firm. "
             f"Make sure to make answer lawyer friendly."
             f"Given this context:\nDescription: {step.description} \n Analyze this information and provide relevant insights."
             f"When providing insights make sure to include relevant links. Also provide examples wherever possible. "
             f"If there are any industry standard practises include those as well. The analysis should be limited to 200 to 300 words. ")
    
    messages = [HumanMessage(content=query)]
    res = agent_exec.invoke({'messages': messages}, {'recursion_limit': 40})
    
    if isinstance(messages[-1], AIMessage):
        desc = messages[-1].content
    else:
        desc = "No Response"
    return {"completed_steps": [desc]} 