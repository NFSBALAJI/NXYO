import uuid
from backend.ai.llm_model import GroqLLM
from backend.streaming.state import State
from backend.logging.logging_config import get_component_logger
from backend.logging.logger_utils import log_error_with_context
from backend.core.utils import get_description_from_role_json, retry_on_rate_limit
from backend.ai.callbacks import TimingCallbackHandler, WebSocketProgressCallbackHandler
from langchain_tavily import TavilySearch
from langchain_core.messages import HumanMessage, AIMessage


def create_planned_answer_node(state: State) -> dict:
    """
    Synchronous planning node that creates analysis using agent execution.
    Uses user-specific connection and agent pools for role-based and schema isolation.
    """
    # Get user_id from state for user-specific pool access
    user_id = state.get('user_id')
    thread_id = getattr(state, 'thread_id', None) or str(uuid.uuid4())
    logger = get_component_logger("create_planned_answer_node", thread_id=thread_id, user_id=user_id)
    
    # DEBUG: Log state contents at entry
    logger.info(f"State keys at entry: {list(state.keys())}")
    logger.info(f"State['role'] at entry: {state.get('role')}")
    
    if not user_id:
        logger.error("No user_id found in state", extra={
            "workflow_step": "planned_answer_node_error",
            "thread_id": thread_id
        })
        return {"answer": "Error: User authentication required for database access"}
        
    logger.info("Using user-specific pools for analysis", extra={
        "workflow_step": "planned_answer_node_start",
        "thread_id": thread_id,
        "user_id": user_id
    })
    # Use user-specific pools for role-based and schema isolation
    from backend.user_management.user_connection_pool import get_user_pooled_tools
    from backend.user_management.user_agent_pool import get_user_pooled_planned_answer_agent
    
    llm = GroqLLM().get_model()
    tavily_tool = TavilySearch(max_results=8, topic="general", country="United States")
    
    # Get tools from user connection pool (includes SQL toolkit and internal toolkit with user's schema)
    pooled_tools = get_user_pooled_tools(user_id, llm)
    
    if not pooled_tools:
        logger.error("Failed to get user tools", extra={
            "workflow_step": "planned_answer_node_error",
            "thread_id": thread_id,
            "user_id": user_id
        })
        return {"answer": f"Error: Unable to initialize tools for user {user_id}"}
    
    tools = [tavily_tool]
    tools.extend(pooled_tools)
    
    # Get role from state - no default fallback, role must be set by choose_role_to_answer_query
    role = state.get('role')
    logger.info(f"Role for planned answer node: {role}", extra={
            "workflow_step": "planned_answer_node_error",
            "thread_id": thread_id,
            "user_id": user_id
        })
    if not role:
        logger.error("No role found in state - role must be set by choose_role_to_answer_query node", extra={
            "workflow_step": "planned_answer_node_missing_role",
            "thread_id": thread_id,
            "user_id": user_id,
            "state_keys": list(state.keys())
        })
        return {"answer": "Error: Role not specified. The choose_role_to_answer_query node must be executed first to determine the appropriate role for answering this query."}
    
    # Use user-specific agent pool to get cached React agent (role-specific for this user)
    agent_exec = get_user_pooled_planned_answer_agent(user_id, tools, role) 
    
    if not agent_exec:
        logger.error("Failed to get planned answer agent", extra={
            "workflow_step": "planned_answer_node_error",
            "thread_id": thread_id,
            "user_id": user_id
        })
        return {"answer": f"Error: Unable to initialize agent for user {user_id}"}
    
    try:
        message = HumanMessage(content=state['query'])
        
        # Get thread_id for WebSocket progress updates
        thread_id = state.get('thread_id')
        
        # Initialize callback handlers including WebSocket progress
        timing_callback = TimingCallbackHandler()
        websocket_progress_callback = WebSocketProgressCallbackHandler(thread_id=thread_id)
        
        config = {
            'recursion_limit': 40,
            'callbacks': [timing_callback, websocket_progress_callback]
        }
        
        # Send initial progress message for analysis
        if websocket_progress_callback.progress_manager and thread_id:
            websocket_progress_callback._send_progress("🔬 Nyxo is starting comprehensive analysis planning...")
        
        # Use synchronous invoke with retry logic and progress callbacks
        output = retry_on_rate_limit(
            agent_exec.invoke,
            {"messages": [message]},
            config
        )
        
        messages = output['messages']
        logger.debug("Agent execution messages received", extra={
            "workflow_step": "planned_answer_messages",
            "thread_id": thread_id,
            "message_count": len(messages)
        })
            
        if isinstance(messages[-1], AIMessage):
            final_answer = messages[-1].content
        else:
            final_answer = "No Response"
        
        # Send completion message
        if websocket_progress_callback.progress_manager and thread_id:
            websocket_progress_callback._send_progress("✅ Analysis planning complete! Preparing detailed insights...")
        
        # Log final answer for debugging (extract text content if available)
        if final_answer and isinstance(final_answer, list) and 'text' in final_answer[0]:
            text_content = final_answer[0]['text']
            logger.debug("Analysis text content extracted", extra={
                "workflow_step": "planned_answer_text_extracted",
                "thread_id": thread_id,
                "content_length": len(text_content)
            })
        
        return {"answer": text_content}
        
    except Exception as e:
        # Send error recovery message
        if 'websocket_progress_callback' in locals() and websocket_progress_callback.progress_manager and thread_id:
            websocket_progress_callback._send_progress("⚠️ Nyxo encountered an issue during analysis - working on alternative approach...")
        
        # Check if this is a GraphInterrupt - if so, re-raise it immediately
        if "GraphInterrupt" in str(type(e)) or "interrupt" in str(type(e)).lower():
            logger.info(f"GraphInterrupt detected in planned_answer_node for thread {thread_id}, re-raising")
            raise e
        
        log_error_with_context(logger, e, thread_id, {
            "workflow_step": "planned_answer_node_error",
            "user_id": user_id
        })
        
        return {"complete_context": f"Error processing analysis query: {str(e)}"} 