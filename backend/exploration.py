from typing import List, Any, Dict
import uuid
from backend.llm_model import GroqLLM
from backend.Prompts import CREATE_REPORT_SECTIONS_PROMPT, DATA_BASE_NODE_PROMPT, THINGS_TOCONSIDER_FOR_DB, THINGS_TOCONSIDER_FOR_DB_OPTIMIZED, WORKER_PROMPT, FINAL_ANSWER_PROMPT, FINAL_ANSWER_DATABASE_PROMPT, CREATE_CHART_PROMPT, PLAN_AND_ANSWER_PROMPT, SUGGEST_FURTHER_QUESTIONS_PROMPT
from backend.state import WorkerState, State
from backend.utils import get_description_from_role_json
from backend.logging_config import get_component_logger, log_workflow_start, log_workflow_end
from backend.logger_utils import log_llm_interaction, log_database_query, PerformanceMonitor, log_error_with_context
from langchain_tavily import TavilySearch
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.prebuilt import create_react_agent
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.globals import set_verbose, set_debug
from langchain_core.callbacks import BaseCallbackHandler
import time
from datetime import datetime
from typing import Any, Dict, List, Union
from langchain_core.agents import AgentAction, AgentFinish
from langchain_core.outputs import LLMResult

set_verbose(True)

# Initialize logger for exploration module
exploration_logger = get_component_logger("exploration")

class TimingCallbackHandler(BaseCallbackHandler):
    def __init__(self, thread_id: str = None):
        self.tool_details = {}  # Store tool name -> {description, total_time, call_count}
        self.llm_start_time = None
        self.llm_thinking_time = 0
        self.current_tool_start_time = None
        self.current_tool_name = None
        self.thread_id = thread_id
        self.logger = get_component_logger("timing_callback", thread_id=thread_id)

    def on_llm_start(self, serialized: Dict[str, Any], prompts: List[str], **kwargs: Any) -> Any:
        """Run when LLM starts."""
        self.llm_start_time = time.time()
        self.logger.debug("LLM thinking started", extra={
            "workflow_step": "llm_start",
            "thread_id": self.thread_id
        })

    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> Any:
        """Run when LLM ends."""
        if self.llm_start_time:
            llm_end_time = time.time()
            elapsed = llm_end_time - self.llm_start_time
            self.llm_thinking_time += elapsed
            elapsed_ms = int(elapsed * 1000)
            
            self.logger.info("LLM thinking completed", extra={
                "workflow_step": "llm_end",
                "thread_id": self.thread_id,
                "execution_time_ms": elapsed_ms
            })
            self.llm_start_time = None

    def on_tool_start(self, serialized: Dict[str, Any], input_str: str, **kwargs: Any) -> Any:
        """Run when tool starts."""
        tool_name = serialized.get('name', 'unknown_tool')
        tool_description = serialized.get('description', 'No description available')
        self.current_tool_name = tool_name
        self.current_tool_start_time = time.time()
        
        # Initialize tool details if not exists
        if tool_name not in self.tool_details:
            self.tool_details[tool_name] = {
                'description': tool_description,
                'total_time': 0,
                'call_count': 0
            }
        
        self.logger.debug("Tool execution started", extra={
            "workflow_step": "tool_start",
            "thread_id": self.thread_id,
            "tool_name": tool_name,
            "details": {"tool_description": tool_description}
        })

    def on_tool_end(self, output: str, **kwargs: Any) -> Any:
        """Run when tool ends."""
        if self.current_tool_start_time and self.current_tool_name:
            elapsed = time.time() - self.current_tool_start_time
            elapsed_ms = int(elapsed * 1000)
            
            # Update tool details
            if self.current_tool_name in self.tool_details:
                self.tool_details[self.current_tool_name]['total_time'] += elapsed
                self.tool_details[self.current_tool_name]['call_count'] += 1
            
            self.logger.info("Tool execution completed", extra={
                "workflow_step": "tool_end",
                "thread_id": self.thread_id,
                "tool_name": self.current_tool_name,
                "execution_time_ms": elapsed_ms
            })
            self.current_tool_start_time = None
            self.current_tool_name = None

    def on_tool_error(self, error: Union[Exception, KeyboardInterrupt], **kwargs: Any) -> Any:
        """Run when tool errors."""
        if self.current_tool_name:
            # Still count the time even if there was an error
            elapsed_ms = 0
            if self.current_tool_start_time and self.current_tool_name in self.tool_details:
                elapsed = time.time() - self.current_tool_start_time
                elapsed_ms = int(elapsed * 1000)
                self.tool_details[self.current_tool_name]['total_time'] += elapsed
                self.tool_details[self.current_tool_name]['call_count'] += 1
                
            self.logger.error("Tool execution failed", extra={
                "workflow_step": "tool_error",
                "thread_id": self.thread_id,
                "tool_name": self.current_tool_name,
                "execution_time_ms": elapsed_ms,
                "error": str(error)
            })
            self.current_tool_start_time = None
            self.current_tool_name = None

    def on_agent_action(self, action: AgentAction, **kwargs: Any) -> Any:
        """Run on agent action."""
        tool_name = action.tool
        self.logger.debug("Agent action initiated", extra={
            "workflow_step": "agent_action",
            "thread_id": self.thread_id,
            "tool_name": tool_name,
            "details": {"tool_input": str(action.tool_input)[:200]}
        })

    def on_agent_finish(self, finish: AgentFinish, **kwargs: Any) -> Any:
        """Run on agent finish."""
        self.logger.info("Agent workflow finished", extra={
            "workflow_step": "agent_finish",
            "thread_id": self.thread_id
        })

    def get_timing_summary(self) -> str:
        """Generate a formatted timing summary table."""
        if not self.tool_details:
            return "No tools were executed."
        
        # Create table header
        summary = "\n" + "="*100 + "\n"
        summary += "TOOL EXECUTION SUMMARY\n"
        summary += "="*100 + "\n"
        summary += f"{'Tool Name':<25} | {'Calls':<5} | {'Total Time':<11} | {'Avg Time':<10} | {'Description':<40}\n"
        summary += "-"*100 + "\n"
        
        # Sort tools by total time (descending)
        sorted_tools = sorted(self.tool_details.items(), key=lambda x: x[1]['total_time'], reverse=True)
        
        for tool_name, details in sorted_tools:
            avg_time = details['total_time'] / details['call_count'] if details['call_count'] > 0 else 0
            description = details['description'][:40] + "..." if len(details['description']) > 40 else details['description']
            
            summary += f"{tool_name:<25} | {details['call_count']:<5} | {details['total_time']:<11.2f} | {avg_time:<10.2f} | {description:<40}\n"
        
        summary += "-"*100 + "\n"
        summary += f"{'TOTAL TOOL TIME':<25} | {sum(d['call_count'] for d in self.tool_details.values()):<5} | {sum(d['total_time'] for d in self.tool_details.values()):<11.2f} | {'N/A':<10} | {'All tools combined':<40}\n"
        summary += f"{'LLM THINKING TIME':<25} | {'N/A':<5} | {self.llm_thinking_time:<11.2f} | {'N/A':<10} | {'Time spent in LLM reasoning':<40}\n"
        summary += "="*100 + "\n"
        
        return summary

class DebugCallbackHandler(BaseCallbackHandler):
    """Debug callback handler for development and troubleshooting"""
    def __init__(self, thread_id: str = None):
        self.thread_id = thread_id
        self.logger = get_component_logger("debug_callback", thread_id=thread_id)
        self.logger.debug("DebugCallbackHandler initialized", extra={
            "workflow_step": "debug_callback_init",
            "thread_id": self.thread_id
        })
    
    def on_llm_start(self, serialized: Dict[str, Any], prompts: List[str], **kwargs: Any) -> Any:
        self.logger.debug("DEBUG: LLM start called", extra={
            "workflow_step": "debug_llm_start",
            "thread_id": self.thread_id
        })
    
    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> Any:
        self.logger.debug("DEBUG: LLM end called", extra={
            "workflow_step": "debug_llm_end",
            "thread_id": self.thread_id
        })
    
    def on_tool_start(self, serialized: Dict[str, Any], input_str: str, **kwargs: Any) -> Any:
        tool_name = serialized.get('name', 'unknown')
        input_preview = input_str[:100] + "..." if len(input_str) > 100 else input_str
        self.logger.debug("DEBUG: Tool start called", extra={
            "workflow_step": "debug_tool_start",
            "thread_id": self.thread_id,
            "tool_name": tool_name,
            "details": {"input_preview": input_preview}
        })
    
    def on_tool_end(self, output: str, **kwargs: Any) -> Any:
        # Handle both string output and ToolMessage object
        if hasattr(output, 'content'):
            # It's a ToolMessage object
            output_str = str(output.content) if output.content else str(output)
        else:
            # It's a string
            output_str = str(output)
        
        output_preview = output_str[:100] + "..." if len(output_str) > 100 else output_str
        self.logger.debug("DEBUG: Tool end called", extra={
            "workflow_step": "debug_tool_end",
            "thread_id": self.thread_id,
            "details": {"output_preview": output_preview}
        })

    def on_agent_action(self, action: AgentAction, **kwargs: Any) -> Any:
        self.logger.debug("DEBUG: Agent action", extra={
            "workflow_step": "debug_agent_action",
            "thread_id": self.thread_id,
            "tool_name": action.tool
        })

    def on_agent_finish(self, finish: AgentFinish, **kwargs: Any) -> Any:
        self.logger.debug("DEBUG: Agent finished", extra={
            "workflow_step": "debug_agent_finish",
            "thread_id": self.thread_id,
            "details": {"return_values": str(finish.return_values)[:200]}
        })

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
        from backend.user_connection_pool import get_user_pooled_database, get_user_pooled_tools
        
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
        from backend.oracle_db import OracleDB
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

def assign_steps_node(state :State):
    from langgraph.types import Send
    return [Send("explorer_node",{'step' : s }) for s in state['plan'].steps]

def synthesizer_node(state: State) -> dict:
    completed_context = "\n".join(state["completed_steps"])
    return {"complete_context": completed_context}

def final_answer_node(state: State) -> dict:
    llm = GroqLLM().get_model()
    prompt = PromptTemplate(
        template=FINAL_ANSWER_PROMPT,
        input_variables=["context","role", "description"],
    )
    from .utils import get_description_from_role_json
    chain = prompt | llm
    
    # Get role with safe access - should be set by choose_role_to_answer_query
    role = state.get('role')
    if not role:
        return {"answer": "Error: Role not specified. The choose_role_to_answer_query node must be executed first."}
    
    response = chain.invoke({"context": state['complete_context'],"role": role, "description": get_description_from_role_json(role)})
    return {"answer": response.content}

def final_answer_node_data_base(state: State) -> dict:
    llm = GroqLLM().get_model()
    prompt = PromptTemplate(
        template=FINAL_ANSWER_DATABASE_PROMPT,
        input_variables=["context","question", "role", "description"],
    )
    chain = prompt | llm
    
    # Get role with safe access - should be set by choose_role_to_answer_query
    role = state.get('role')
    if not role:
        return {"answer": "Error: Role not specified. The choose_role_to_answer_query node must be executed first."}
    
    response = chain.invoke({"question": state['query'],"context": state['complete_context'],"role": role, "description": get_description_from_role_json(role)})
    return {"answer": response.content}

def create_grpah_node(state: State):
    llm = GroqLLM().get_model()
    prompt = PromptTemplate(
        template=CREATE_CHART_PROMPT,
        input_variables=["context"]
    )
    chain = prompt | llm
    response = chain.invoke({"context": state['complete_context']})
    return {"graph": response.content}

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
    from backend.user_connection_pool import get_user_pooled_tools
    from backend.user_agent_pool import get_user_pooled_planned_answer_agent
    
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
    
    from .utils import get_description_from_role_json, retry_on_rate_limit
    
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
        
        log_error_with_context(logger, e, thread_id, {
            "workflow_step": "planned_answer_node_error",
            "user_id": user_id
        })
        
        return {"complete_context": f"Error processing analysis query: {str(e)}"}

def further_questions_node(state: State) -> dict:
    llm = GroqLLM().get_model()
    prompt = PromptTemplate(
        template=SUGGEST_FURTHER_QUESTIONS_PROMPT,
        input_variables=["question", "answer"]
    )
    chain = prompt | llm
    response = chain.invoke({"question": state['query'], "answer": state['answer']})
    return {"further_questions": response.content}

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
    from backend.user_connection_pool import get_user_pooled_tools
    from backend.user_agent_pool import get_user_pooled_sections_agent
    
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



"""TODO: customer_contacts table has PII information.
matter_activities exclude flag y or n.
"""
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
    from backend.user_connection_pool import get_user_pooled_database, get_user_pooled_tools
    from backend.user_agent_pool import get_user_pooled_database_agent
    from backend.llm_model import GroqLLM
    from .utils import retry_on_rate_limit
    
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

    question = state['query']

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
        
        logger.debug("WebSocket callback initialized", extra={
            "workflow_step": "database_node_callbacks",
            "thread_id": thread_id,
            "callback_thread_id": websocket_progress_callback.thread_id
        })
        print(f"[DATABASE NODE DEBUG] Progress manager available: {websocket_progress_callback.progress_manager is not None}")
        
        config = {
            'recursion_limit': 40,
            'callbacks': [timing_callback, debug_callback, websocket_progress_callback]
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
        
        res = retry_on_rate_limit(
            sql_agent.invoke, 
            {'messages': [message]}, 
            config
        )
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
        
        log_error_with_context(logger, e, thread_id, {
            "workflow_step": "database_node_error",
            "execution_time_ms": total_elapsed_ms,
            "user_id": user_id
        })
        
        return {"complete_context": f"Error processing database query: {str(e)}"}

def answer_query_with_search_context(state: dict) -> dict:
    """
    Uses Tavily search results as context to generate a response using LLM.
    Args:
        state (State): Current state containing the query
    Returns:
        dict: Updated state with search results and response
    """
    from backend.llm_model import GroqLLM
    from tavily import TavilyClient
    from langchain_core.prompts import PromptTemplate
    import os
    TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
    llm = GroqLLM().get_model()
    client = TavilyClient(api_key=TAVILY_API_KEY)
    search_results = client.search(state['query'])
    context = search_results["results"]
    prompt = PromptTemplate(
        template="Use the following context to answer the query:\nContext: {context}\nQuery: {query}",
        input_variables=["query", "context"]
    )
    chain = prompt | llm
    response = chain.invoke({"query": state['query'], "context": context})
    return {"answer": response.content}

class WebSocketProgressCallbackHandler(BaseCallbackHandler):
    """Callback handler that sends real-time progress updates to WebSocket clients during database operations"""
    
    def __init__(self, thread_id=None):
        self.thread_id = thread_id
        self.tool_call_count = 0
        self.llm_call_count = 0
        self.current_phase = "initialization"
        self.start_time = time.time()
        
        # Re-enable progress manager - the ordering issue was caused by double systems
        try:
            from backend.database_progress_system import progress_manager
            self.progress_manager = progress_manager
            print(f"[WebSocketProgress] Progress manager enabled for thread_id: {thread_id}")
        except ImportError:
            self.progress_manager = None
            print("[WebSocket Progress] Warning: Could not import progress_manager")
    
    def _send_progress(self, message: str):
        """Send progress message via the progress manager"""
        print(f"[WebSocketProgress] _send_progress called with message: {message}")
        print(f"[WebSocketProgress] thread_id: {self.thread_id}, progress_manager: {self.progress_manager}")
        
        if self.progress_manager and self.thread_id:
            try:
                # The progress_manager.emit_progress expects a raw message string
                # The database_progress_callback will format it as {"progress": message}
                self.progress_manager.emit_progress(self.thread_id, message)
                print(f"[WebSocketProgress] Successfully sent message via progress_manager")
            except Exception as e:
                print(f"[WebSocket Progress] Error sending message: {e}")
        else:
            print(f"[WebSocket Progress] Cannot send - missing progress_manager or thread_id")
            print(f"[WebSocket Progress] {message}")
    
    def on_llm_start(self, serialized: Dict[str, Any], prompts: List[str], **kwargs: Any) -> Any:
        """Run when LLM starts - send progress update"""
        self.llm_call_count += 1
        print(f"[WebSocketProgress] LLM START called - count: {self.llm_call_count}, thread_id: {self.thread_id}")
        
        # Send contextual progress messages based on LLM call count
        if self.llm_call_count == 1:
            self._send_progress("🧠 Nyxo is analyzing your database query requirements...")
        elif self.llm_call_count == 2:
            self._send_progress("🔍 Nyxo is planning the optimal SQL query strategy...")
        elif self.llm_call_count == 3:
            self._send_progress("⚙️ Nyxo is generating SQL queries for your law firm data...")
        else:
            self._send_progress(f"🔄 Nyxo is processing step {self.llm_call_count} of the analysis...")
    
    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> Any:
        """Run when LLM ends - send completion update"""
        elapsed = time.time() - self.start_time
        
        if self.llm_call_count == 1:
            self._send_progress("✅ Query analysis complete - proceeding with data retrieval...")
        elif self.llm_call_count == 2:
            self._send_progress("✅ SQL strategy finalized - executing database queries...")
        else:
            self._send_progress(f"✅ Analysis step {self.llm_call_count} completed in {elapsed:.1f}s...")
    
    def on_tool_start(self, serialized: Dict[str, Any], input_str: str, **kwargs: Any) -> Any:
        """Run when tool starts - send tool-specific progress"""
        tool_name = serialized.get('name', 'unknown_tool')
        self.tool_call_count += 1
        print(f"[WebSocketProgress] TOOL START called - tool: {tool_name}, count: {self.tool_call_count}, thread_id: {self.thread_id}")
        
        # Send specific messages based on tool type
        if 'sql' in tool_name.lower():
            self._send_progress(f"🗄️ Nyxo is querying the law firm database...")
        elif 'schema' in tool_name.lower():
            self._send_progress(f"📋 Nyxo is examining database structure...")
        elif 'list' in tool_name.lower():
            self._send_progress(f"📊 Nyxo is exploring available data tables...")
        else:
            self._send_progress(f"🔧 Nyxo is using {tool_name} to gather information...")
    
    def on_tool_end(self, output: str, **kwargs: Any) -> Any:
        """Run when tool ends - send completion update"""
        # Handle both string output and ToolMessage object
        if hasattr(output, 'content'):
            output_str = str(output.content) if output.content else str(output)
        else:
            output_str = str(output)
        
        # Determine if we got meaningful data
        if len(output_str) > 100:  # Substantial output
            self._send_progress("📈 Nyxo found relevant data - analyzing results...")
        elif "error" in output_str.lower() or "exception" in output_str.lower():
            self._send_progress("⚠️ Nyxo is adjusting the query approach...")
        else:
            self._send_progress("✅ Data retrieval step completed...")
    
    def on_tool_error(self, error: Union[Exception, KeyboardInterrupt], **kwargs: Any) -> Any:
        """Run when tool errors - send recovery message"""
        self._send_progress("🔄 Nyxo is trying an alternative approach...")
    
    def on_agent_action(self, action: AgentAction, **kwargs: Any) -> Any:
        """Run on agent action - send action-specific progress"""
        tool_name = action.tool
        
        if 'query' in tool_name.lower():
            self._send_progress("💡 Nyxo is crafting the perfect SQL query for your request...")
        elif 'schema' in tool_name.lower():
            self._send_progress("🔍 Nyxo is understanding your database structure...")
        elif 'execute' in tool_name.lower():
            self._send_progress("⚡ Nyxo is executing the query against your law firm data...")
    
    def on_agent_finish(self, finish: AgentFinish, **kwargs: Any) -> Any:
        """Run on agent finish - send final completion message"""
        total_elapsed = time.time() - self.start_time
        self._send_progress(f"🎯 Analysis complete! Nyxo processed {self.tool_call_count} data operations in {total_elapsed:.1f}s")