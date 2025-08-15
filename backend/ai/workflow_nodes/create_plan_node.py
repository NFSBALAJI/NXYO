import uuid
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.prebuilt import create_react_agent
from backend.ai.Prompts import CREATE_PLAN_PROMPT
from backend.ai.llm_model import GroqLLM
from backend.logging.logging_config import get_component_logger
from backend.streaming.state import State
from backend.user_management.user_connection_pool import get_user_pooled_database, get_user_pooled_tools
from backend.user_management.user_agent_pool import get_user_pooled_database_agent

def create_plan(state:State) -> State:
    thread_id = getattr(state, '_thread_id', None) or state.get('thread_id') or str(uuid.uuid4())
    user_id = state.get('user_id')
    if not user_id:
        print("No user_id found in state")
        return {"complete_context": "Error: User authentication required for database access"}
    
    logger = get_component_logger("create_plan_node", thread_id=thread_id, user_id=user_id)
    
    try:
        logger.info("Starting create_plan_node execution", extra={
            "workflow_step": "create_plan_node_start",
            "thread_id": thread_id,
            "user_id": user_id,
            "state_keys": list(state.keys()) if hasattr(state, 'keys') else "no_keys"
        })

        # Step 1: Initialize LLM
        logger.info("Initializing LLM", extra={
            "workflow_step": "create_plan_node_llm_init",
            "thread_id": thread_id,
            "user_id": user_id
        })
        llm = GroqLLM().get_o4mini_ai_model()
        
        # Step 2: Get user tools
        logger.info("Getting user pooled tools", extra={
            "workflow_step": "create_plan_node_get_tools",
            "thread_id": thread_id,
            "user_id": user_id
        })
        tools = get_user_pooled_tools(user_id, llm)
        
        if not tools:
            logger.error("Failed to get user tools", extra={
                "workflow_step": "create_plan_node_tools_error",
                "thread_id": thread_id,
                "user_id": user_id
            })
            return {"complete_context": f"Error: Unable to initialize tools for user {user_id}"}
        
        logger.info(f"Successfully got {len(tools)} tools", extra={
            "workflow_step": "create_plan_node_tools_ready",
            "thread_id": thread_id,
            "user_id": user_id,
            "tools_count": len(tools)
        })
        
        # Step 3: Prepare prompt and message
        logger.info("Preparing prompt and message", extra={
            "workflow_step": "create_plan_node_prepare_prompt",
            "thread_id": thread_id,
            "user_id": user_id,
            "query_type": state.get("query_type", "unknown")
        })
        
        prompt = CREATE_PLAN_PROMPT.format(plan_type=state.get("query_type", "DATABASE"))
        message = HumanMessage(content=state.get("enhanced_query", state.get("query", "")))
        
        if not message.content:
            logger.error("No query content found in state", extra={
                "workflow_step": "create_plan_node_no_query",
                "thread_id": thread_id,
                "user_id": user_id
            })
            return {"complete_context": "Error: No query content found in state"}
        
        # Step 4: Create agent
        logger.info("Creating React agent", extra={
            "workflow_step": "create_plan_node_create_agent",
            "thread_id": thread_id,
            "user_id": user_id
        })
        agent_executor = create_react_agent(llm, prompt=prompt, tools=tools)
        
        # Step 5: Execute agent
        logger.info("Executing agent", extra={
            "workflow_step": "create_plan_node_execute_agent",
            "thread_id": thread_id,
            "user_id": user_id,
            "query_length": len(message.content)
        })
        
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
                if any(sql_keyword in tool_name.lower() for sql_keyword in ['sql', 'query', 'database','sql_db_query']):
                    print(f"[SQL_LOGGING_CALLBACK] SQL tool detected: {tool_name}")
                    self.logger.info(f"LLM-generated SQL query: {input_str}", extra={
                        "workflow_step": "create_plan_node_sql_query",
                        "thread_id": self.thread_id,
                        "user_id": self.user_id,
                        "tool_name": tool_name,
                        "sql_query": input_str
                    })
                else:
                    print(f"[SQL_LOGGING_CALLBACK] Non-SQL tool: {tool_name}")
        
        sql_logging_callback = SQLQueryLoggingCallback(logger, thread_id, user_id)
        config = {'callbacks': [sql_logging_callback]}
        
        output = agent_executor.invoke({"messages": [message]}, config)
        messages = output['messages']
        
        logger.info("Agent execution completed", extra={
            "workflow_step": "create_plan_node_agent_complete",
            "thread_id": thread_id,
            "user_id": user_id,
            "messages_count": len(messages) if messages else 0
        })

        # Step 6: Process response
        if isinstance(messages[-1], AIMessage):
            final_answer = messages[-1].content
            logger.info(f"Final answer extracted: {len(final_answer)} characters", extra={
                "workflow_step": "create_plan_node_answer_extracted",
                "thread_id": thread_id,
                "user_id": user_id,
                "content_length": len(final_answer)
            })
        else:
            final_answer = "No Response"
            logger.error("No response from agent", extra={
                "workflow_step": "create_plan_node_no_response",
                "thread_id": thread_id,
                "user_id": user_id
            })

        # Step 7: Process final answer
        if final_answer and isinstance(final_answer, list) and len(final_answer) > 0 and 'text' in final_answer[0]:
            text_content = final_answer[0]['text']
            logger.info(f"Created plan: {text_content}", extra={
                "workflow_step": "create_plan_node_plan_created",
                "thread_id": thread_id,
                "user_id": user_id,
                "content_length": len(text_content)
            })
            state["simple_plan"] = text_content
        else:
            # Handle case where final_answer is a string
            if isinstance(final_answer, str) and final_answer != "No Response":
                logger.info(f"Created plan (string format): {len(final_answer)} characters", extra={
                    "workflow_step": "create_plan_node_plan_created_string",
                    "thread_id": thread_id,
                    "user_id": user_id,
                    "content_length": len(final_answer)
                })
                state["simple_plan"] = final_answer
            else:
                logger.error("Invalid final answer format", extra={
                    "workflow_step": "create_plan_node_invalid_answer",
                    "thread_id": thread_id,
                    "user_id": user_id,
                    "answer_type": type(final_answer).__name__,
                    "answer_content": str(final_answer)[:200] if final_answer else "None"
                })
                state["simple_plan"] = "Error: Unable to create plan"

        logger.info("create_plan_node completed successfully", extra={
            "workflow_step": "create_plan_node_complete",
            "thread_id": thread_id,
            "user_id": user_id
        })
        
        return state
        
    except Exception as e:
        # Check if this is a GraphInterrupt - if so, re-raise it immediately
        if "GraphInterrupt" in str(type(e)) or "interrupt" in str(type(e)).lower():
            logger.info(f"GraphInterrupt detected in create_plan_node for thread {thread_id}, re-raising")
            raise e
        
        logger.error(f"Error in create_plan_node: {str(e)}", extra={
            "workflow_step": "create_plan_node_exception",
            "thread_id": thread_id,
            "user_id": user_id,
            "error_type": type(e).__name__,
            "error_message": str(e)
        }, exc_info=True)
        
        # Return error state
        return {"complete_context": f"Error in create_plan_node: {str(e)}"}