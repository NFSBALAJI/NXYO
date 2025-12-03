import uuid
from backend.ai.ai_tools import calculate, human_clarification_tool, todays_date_tool, write_todos
from backend.ai.llm_model import GroqLLM
from backend.ai.report_tools.reports_toolkit import get_report_description
from backend.ai.workflow_nodes.report_based_answer_node import report_based_answer_subagent
from backend.streaming.state import State
from backend.logging.logging_config import get_component_logger
from backend.logging.logger_utils import log_error_with_context
from backend.core.utils import get_description_from_role_json
from backend.ai.callbacks import TimingCallbackHandler, WebSocketProgressCallbackHandler, TokenTrackingCallbackHandler
from backend.ai.utils.token_utils import create_state_token_updater
from langchain_tavily import TavilySearch
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.prebuilt.chat_agent_executor import AgentState
from dotenv import load_dotenv
import os
load_dotenv()

class PlannedAnswerAgentState(AgentState):
    user_id: str
    thread_id: str
    schema: str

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
    from backend.user_management.user_agent_pool import get_user_pooled_planned_answer_agent
    from backend.ai.report_tools.reports_toolkit import reports_toolkit
    
    llm = GroqLLM().get_model()
    tavily_tool = TavilySearch(max_results=8, topic="general", country="United States")
    
    # Get tools from the reports toolkit
    report_tools = reports_toolkit.get_tools()
    
    if not report_tools:
        logger.error("Failed to get report tools", extra={
            "workflow_step": "planned_answer_node_error",
            "thread_id": thread_id,
            "user_id": user_id
        })
        return {"answer": "Error: Unable to initialize report tools"}
    
    tools = [tavily_tool]
    tools.extend(report_tools)
    tools.append(report_based_answer_subagent)
    tools.append(get_report_description)
    tools.append(todays_date_tool)
    tools.append(human_clarification_tool)
    tools.append(write_todos)
    tools.append(calculate)

    
    # Use user-specific agent pool to get cached React agent (role-specific for this user)
    agent_exec = get_user_pooled_planned_answer_agent(user_id, tools, state_schema=PlannedAnswerAgentState) 
    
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
        
        # Initialize callback handlers including WebSocket progress and token tracking
        timing_callback = TimingCallbackHandler(thread_id=thread_id)
        websocket_progress_callback = WebSocketProgressCallbackHandler(thread_id=thread_id)
        
        # Create state updater for token tracking
        state_updater = create_state_token_updater(state)
        token_tracking_callback = TokenTrackingCallbackHandler(
            thread_id=thread_id, 
            user_id=user_id, 
            state_update_callback=state_updater
        )
        
        config = {
            'recursion_limit': 100,
            'callbacks': [timing_callback, websocket_progress_callback, token_tracking_callback]
        }
        
        # Send initial progress message for analysis
        if websocket_progress_callback.progress_manager and thread_id:
            websocket_progress_callback._send_progress("🔬 Nyxo is starting comprehensive analysis planning...")
        
        # Use synchronous invoke with progress callbacks
        agent_input = {
            "messages": [message],
            "user_id": state['user_id'],
            "thread_id": state['thread_id'],
            "schema": state.get('schema')
        }
        output = agent_exec.invoke(agent_input, config)
        final_answer = GroqLLM().fetch_llm_response_gpt5(output, logger)
        messages = output['messages']
        logger.debug("Agent execution messages received", extra={
            "workflow_step": "planned_answer_messages",
            "thread_id": thread_id,
            "message_count": len(messages)
        })
        
        return {"answer": final_answer}
        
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
    
    finally:
        # Log token usage summary at the end of the request (only once)
        if 'token_tracking_callback' in locals():
            try:
                token_tracking_callback.log_request_summary()
            except Exception as summary_error:
                logger.warning(f"Failed to log token summary: {summary_error}") 