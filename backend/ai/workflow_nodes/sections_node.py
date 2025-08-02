import uuid
from backend.ai.llm_model import GroqLLM
from backend.streaming.state import State
from backend.logging.logging_config import get_component_logger
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.output_parsers import JsonOutputParser


def create_sections_node(state: State) -> dict:
    """
    Creates report sections using user-specific connection and agent pools.
    Uses user's schema for database access and role for agent configuration.
    """
    # Get user_id from state for user-specific pool access
    user_id = state.get('user_id')
    thread_id = getattr(state, 'thread_id', None) or str(uuid.uuid4())
    logger = get_component_logger("create_sections_node", thread_id=thread_id, user_id=user_id)
    
    if not user_id:
        logger.error("No user_id found in state", extra={
            "workflow_step": "sections_node_error",
            "thread_id": thread_id
        })
        return {"sections": "Error: User authentication required for database access"}
        
    logger.info("Using user-specific pools for sections", extra={
        "workflow_step": "sections_node_start",
        "thread_id": thread_id,
        "user_id": user_id
    })
    # Use user-specific pools for schema isolation
    from backend.user_management.user_connection_pool import get_user_pooled_tools
    from backend.user_management.user_agent_pool import get_user_pooled_sections_agent
    
    llm = GroqLLM().get_model()
    pooled_tools = get_user_pooled_tools(user_id, llm)
    
    if not pooled_tools:
        logger.error("Failed to get user tools for sections", extra={
            "workflow_step": "sections_node_error",
            "thread_id": thread_id,
            "user_id": user_id
        })
        return {"sections": f"Error: Unable to initialize tools for user {user_id}"}
    
    # Use user-specific agent pool to get cached React agent
    agent_exec = get_user_pooled_sections_agent(user_id, pooled_tools)
    
    if not agent_exec:
        logger.error("Failed to get sections agent", extra={
            "workflow_step": "sections_node_error",
            "thread_id": thread_id,
            "user_id": user_id
        })
        return {"sections": f"Error: Unable to initialize sections agent for user {user_id}"}
    
    response = agent_exec.invoke({"messages": [HumanMessage(content=state['query'])]})
    messages = response['messages']
    parser = JsonOutputParser()
    if isinstance(messages[-1], AIMessage):
        content = messages[-1].content
    else:
        content = "No Response"
    return {"sections": parser.parse(content)} 