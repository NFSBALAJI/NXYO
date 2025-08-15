import uuid
import time
from datetime import datetime
from typing import Dict
from backend.ai.llm_model import GroqLLM
from backend.streaming.state import State
from backend.logging.logging_config import get_component_logger
from backend.logging.logger_utils import log_error_with_context
from backend.core.utils import retry_on_rate_limit
from backend.ai.callbacks import TimingCallbackHandler, DebugCallbackHandler, WebSocketProgressCallbackHandler, TokenTrackingCallbackHandler
from backend.ai.utils.token_utils import create_state_token_updater
from langchain_core.messages import HumanMessage, AIMessage


def database_node(state) -> dict:
    """
    Database node that uses user-specific database connections and tools.
    """
    # Get thread_id and user_id for logging correlation
    thread_id = getattr(state, '_thread_id', None) or state.get('thread_id') or str(uuid.uuid4())
    user_id = state.get('user_id')
    logger = get_component_logger("database_node", thread_id=thread_id, user_id=user_id)
    
    logger.info("Entering database node", extra={
        "workflow_step": "database_node_start",
        "thread_id": thread_id,
        "user_id": user_id
    })
    """
    Synchronous database node that executes SQL queries and returns complete_context.
    Uses user-specific connection and agent pools for database schema isolation.
    """
    print(f"[{datetime.now().isoformat()}] Entering database_node...")
    total_start_time = time.time()    # Get user_id from state for user-specific pool access
    user_id = state.get('user_id')
    if not user_id:
        print("[DATABASE NODE ERROR] No user_id found in state")
        return {"complete_context": "Error: User authentication required for database access"}
        
    print(f"[{datetime.now().isoformat()}] Using user-specific pools for user {user_id}...")
    # Use user-specific pools for database schema isolation
    from backend.user_management.user_connection_pool import get_user_pooled_database, get_user_pooled_tools
    from backend.user_management.user_agent_pool import get_user_pooled_database_agent
    from backend.ai.llm_model import GroqLLM
    from backend.core.utils import retry_on_rate_limit
    
    print(f"[{datetime.now().isoformat()}] Using user connection pool for database access...")
    infrastructure_start = time.time()
    
    # Get cached database connection and tools for this specific user
    db = get_user_pooled_database(user_id)
    llm = GroqLLM().get_model()
    tools = get_user_pooled_tools(user_id, llm)
    
    if not db or not tools:
        logger.error("Failed to get user pools", extra={
            "workflow_step": "database_node_error",
            "thread_id": thread_id,
            "user_id": user_id
        })
        return {"complete_context": f"Error: Unable to initialize database connection for user {user_id}"}
    
    infrastructure_time = time.time() - infrastructure_start
    logger.info("User-specific infrastructure setup completed", extra={
        "workflow_step": "database_infrastructure_ready",
        "thread_id": thread_id,
        "user_id": user_id,
        "execution_time_ms": int(infrastructure_time * 1000)
    })

    # Use user-specific agent pool to get cached React agent
    sql_agent = get_user_pooled_database_agent(user_id, tools, db.dialect)
    
    if not sql_agent:
        logger.error("Failed to get database agent", extra={
            "workflow_step": "database_node_error",
            "thread_id": thread_id,
            "user_id": user_id
        })
        return {"complete_context": f"Error: Unable to initialize database agent for user {user_id}"}

    question = state['enhanced_query'] if 'enhanced_query' in state and len(state['enhanced_query']) > 0 else state['query']
    logger.info(f"Question: {question}", extra={
        "workflow_step": "database_node_question",
        "thread_id": thread_id,
        "user_id": user_id,
        "question": question
    })
    try:
        message = HumanMessage(content=question)
        
        logger.debug("Database node debug info", extra={
            "workflow_step": "database_node_debug",
            "thread_id": thread_id,
            "details": {
                "state_type": str(type(state)),
                "state_keys": list(state.keys()) if hasattr(state, 'keys') else 'Not a dict'
            }
        })
        
        # Create a custom progress callback that sends messages directly (if available)
        # This will be used for immediate progress updates during database operations
        def send_db_progress(message: str):
            """Send database progress message"""
            logger.info("Database progress", extra={
                "workflow_step": "database_progress",
                "thread_id": thread_id,
                "progress_message": message
            })
            # Note: Direct WebSocket sending is handled by the main workflow loop
            # This is just for logging during database operations
        
        # Initialize callback handlers
        timing_callback = TimingCallbackHandler(thread_id=thread_id)
        debug_callback = DebugCallbackHandler(thread_id=thread_id)
        websocket_progress_callback = WebSocketProgressCallbackHandler(thread_id=thread_id)
        
        # Create state updater for token tracking
        state_updater = create_state_token_updater(state)
        token_tracking_callback = TokenTrackingCallbackHandler(
            thread_id=thread_id, 
            user_id=user_id, 
            state_update_callback=state_updater
        )
        
        # Create SQL query logging callback to capture LLM-generated queries
        from langchain_core.callbacks import BaseCallbackHandler
        
        class SQLQueryLoggingCallback(BaseCallbackHandler):
            def __init__(self, logger, thread_id, user_id):
                super().__init__()
                self.logger = logger
                self.thread_id = thread_id
                self.user_id = user_id
            
            def on_tool_start(self, serialized, input_str, **kwargs):
                tool_name = serialized.get('name', 'unknown')
                print(f"[SQL_LOGGING_CALLBACK] Tool started: {tool_name} - Input: {input_str[:100]}...")
                
                # Log SQL queries when SQL-related tools are called
                if any(sql_keyword in tool_name.lower() for sql_keyword in ['sql', 'query', 'database', 'sql_db_query']):
                    print(f"[SQL_LOGGING_CALLBACK] SQL tool detected: {tool_name}")
                    self.logger.info(f"LLM-generated SQL query: {input_str}", extra={
                        "workflow_step": "database_node_sql_query",
                        "thread_id": self.thread_id,
                        "user_id": self.user_id,
                        "tool_name": tool_name,
                        "sql_query": input_str
                    })
                else:
                    print(f"[SQL_LOGGING_CALLBACK] Non-SQL tool: {tool_name}")
        
        sql_logging_callback = SQLQueryLoggingCallback(logger, thread_id, user_id)
        
        logger.debug("WebSocket callback initialized", extra={
            "workflow_step": "database_node_callbacks",
            "thread_id": thread_id,
            "callback_thread_id": websocket_progress_callback.thread_id
        })
        print(f"[DATABASE NODE DEBUG] Progress manager available: {websocket_progress_callback.progress_manager is not None}")
        
        config = {
            'recursion_limit': 40,
            'callbacks': [timing_callback, debug_callback, websocket_progress_callback, token_tracking_callback, sql_logging_callback]
        }

        # Send progress updates during database operations
        send_db_progress("🧠 Nyxo is analyzing your database query requirements...")

        # Use retry mechanism for rate limit handling
        logger.info("Invoking SQL agent to generate and execute query", extra={
            "workflow_step": "database_sql_agent_start",
            "thread_id": thread_id,
            "details": {
                "callbacks_initialized": f"timing={bool(timing_callback)}, debug={bool(debug_callback)}, websocket={bool(websocket_progress_callback)}"
            }
        })
        agent_start_time = time.time()
        
        send_db_progress("🔍 Nyxo is planning the optimal SQL query strategy...")
        
        try:
            res = retry_on_rate_limit(
                sql_agent.invoke, 
                {'messages': [message]}, 
                config
            )
        except Exception as agent_error:
            # Check if this is a GraphInterrupt - if so, re-raise it immediately
            if "GraphInterrupt" in str(type(agent_error)) or "interrupt" in str(type(agent_error)).lower():
                logger.info(f"GraphInterrupt detected in database_node SQL agent for thread {thread_id}, re-raising")
                raise agent_error
            
            logger.error(f"SQL agent invocation failed for thread {thread_id}: {str(agent_error)}", exc_info=True)
            return {"complete_context": f"Error during database analysis: {str(agent_error)}. Please try rephrasing your question or contact support if the issue persists."}
        agent_end_time = time.time()
        agent_elapsed = agent_end_time - agent_start_time
        agent_elapsed_ms = int(agent_elapsed * 1000)
        
        logger.info("SQL agent invocation completed", extra={
            "workflow_step": "database_sql_agent_complete",
            "thread_id": thread_id,
            "execution_time_ms": agent_elapsed_ms,
            "details": {
                "llm_thinking_time_ms": int(timing_callback.llm_thinking_time * 1000),
                "total_tools_executed": len(timing_callback.tool_details)
            }
        })

        messages = res['messages']
        
        send_db_progress("✅ Database analysis complete! Preparing comprehensive results...")
        
        if isinstance(messages[-1], AIMessage):
            final_answer = messages[-1].content
        else:
            final_answer = "No Response"
        
        # Log final answer for debugging (truncated for security)
        logger.debug("Database query final answer generated", extra={
            "workflow_step": "database_final_answer",
            "thread_id": thread_id,
            "details": {
                "answer_length": len(final_answer),
                "answer_preview": final_answer[:100] + "..." if len(final_answer) > 100 else final_answer
            }
        })
        
        # Display comprehensive timing summary
        timing_summary = timing_callback.get_timing_summary()
        logger.info("Database node timing summary", extra={
            "workflow_step": "database_timing_summary",
            "thread_id": thread_id,
            "details": {"timing_summary": timing_summary[:500] + "..." if len(timing_summary) > 500 else timing_summary}
        })

        total_end_time = time.time()
        total_elapsed = total_end_time - total_start_time
        total_elapsed_ms = int(total_elapsed * 1000)
        
        logger.info("Exiting database node successfully", extra={
            "workflow_step": "database_node_complete",
            "thread_id": thread_id,
            "execution_time_ms": total_elapsed_ms
        })

        return {"complete_context": final_answer}
        
    except Exception as e:
        total_end_time = time.time()
        total_elapsed = total_end_time - total_start_time
        total_elapsed_ms = int(total_elapsed * 1000)
        
        # Check if this is a GraphInterrupt - if so, re-raise it immediately
        if "GraphInterrupt" in str(type(e)) or "interrupt" in str(type(e)).lower():
            logger.info(f"GraphInterrupt detected in database_node for thread {thread_id}, re-raising")
            raise e
        
        log_error_with_context(logger, e, thread_id, {
            "workflow_step": "database_node_error",
            "execution_time_ms": total_elapsed_ms,
            "user_id": user_id
        })
        
        return {"complete_context": f"Error processing database query: {str(e)}"}
    
    finally:
        # Log token usage summary at the end of the request
        if 'token_tracking_callback' in locals():
            try:
                token_tracking_callback.log_request_summary()
            except Exception as summary_error:
                logger.warning(f"Failed to log token summary: {summary_error}") 