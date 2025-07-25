from typing import List, Any, Dict, Optional
from backend.ai_tools import InternalToolkit
from backend.llm_model import GroqLLM
from backend.Prompts import CREATE_REPORT_SECTIONS_PROMPT, DATA_BASE_NODE_PROMPT, THINGS_TOCONSIDER_FOR_DB, THINGS_TOCONSIDER_FOR_DB_OPTIMIZED, WORKER_PROMPT, FINAL_ANSWER_PROMPT, FINAL_ANSWER_DATABASE_PROMPT, CREATE_CHART_PROMPT, PLAN_AND_ANSWER_PROMPT, SUGGEST_FURTHER_QUESTIONS_PROMPT
from backend.state import Section, WorkerState, State
from backend.utils import get_description_from_role_json
from .db_tools import get_sql_toolkit
from langchain_tavily import TavilySearch
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.prebuilt import create_react_agent
from langchain.agents import AgentExecutor
from langgraph.types import Send
from langchain_core.output_parsers import JsonOutputParser
from backend.oracle_db import OracleDB
from sqlalchemy import create_engine
from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits.sql.base import create_sql_agent
from langchain.agents.agent_types import AgentType
from langchain_core.globals import set_verbose, set_debug
from langchain_core.callbacks import CallbackManager, StdOutCallbackHandler, BaseCallbackHandler
import time
from datetime import datetime
from typing import Any, Dict, List, Union
from langchain_core.messages import BaseMessage
from langchain_core.agents import AgentAction, AgentFinish
from langchain_core.outputs import LLMResult

set_verbose(True)

class TimingCallbackHandler(BaseCallbackHandler):
    def __init__(self):
        self.tool_details = {}  # Store tool name -> {description, total_time, call_count}
        self.llm_start_time = None
        self.llm_thinking_time = 0
        self.current_tool_start_time = None
        self.current_tool_name = None

    def on_llm_start(self, serialized: Dict[str, Any], prompts: List[str], **kwargs: Any) -> Any:
        """Run when LLM starts."""
        self.llm_start_time = time.time()
        print(f"[{datetime.now().isoformat()}] LLM thinking started...")

    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> Any:
        """Run when LLM ends."""
        if self.llm_start_time:
            llm_end_time = time.time()
            elapsed = llm_end_time - self.llm_start_time
            self.llm_thinking_time += elapsed
            print(f"[{datetime.now().isoformat()}] LLM thinking finished. Time taken: {elapsed:.2f} seconds.")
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
        
        print(f"[{datetime.now().isoformat()}] Starting tool: {tool_name}")

    def on_tool_end(self, output: str, **kwargs: Any) -> Any:
        """Run when tool ends."""
        if self.current_tool_start_time and self.current_tool_name:
            elapsed = time.time() - self.current_tool_start_time
            
            # Update tool details
            if self.current_tool_name in self.tool_details:
                self.tool_details[self.current_tool_name]['total_time'] += elapsed
                self.tool_details[self.current_tool_name]['call_count'] += 1
            
            print(f"[{datetime.now().isoformat()}] Tool '{self.current_tool_name}' finished. Time taken: {elapsed:.2f} seconds.")
            self.current_tool_start_time = None
            self.current_tool_name = None

    def on_tool_error(self, error: Union[Exception, KeyboardInterrupt], **kwargs: Any) -> Any:
        """Run when tool errors."""
        if self.current_tool_name:
            print(f"[{datetime.now().isoformat()}] Tool '{self.current_tool_name}' encountered an error: {error}")
            # Still count the time even if there was an error
            if self.current_tool_start_time and self.current_tool_name in self.tool_details:
                elapsed = time.time() - self.current_tool_start_time
                self.tool_details[self.current_tool_name]['total_time'] += elapsed
                self.tool_details[self.current_tool_name]['call_count'] += 1
            self.current_tool_start_time = None
            self.current_tool_name = None

    def on_agent_action(self, action: AgentAction, **kwargs: Any) -> Any:
        """Run on agent action."""
        tool_name = action.tool
        print(f"[{datetime.now().isoformat()}] Agent action: {tool_name} with input: {action.tool_input}")

    def on_agent_finish(self, finish: AgentFinish, **kwargs: Any) -> Any:
        """Run on agent finish."""
        print(f"[{datetime.now().isoformat()}] Agent finished.")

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
    """Simple debug callback handler to test if callbacks are working"""
    def __init__(self):
        print(f"[{datetime.now().isoformat()}] DebugCallbackHandler initialized")
    
    def on_llm_start(self, serialized: Dict[str, Any], prompts: List[str], **kwargs: Any) -> Any:
        print(f"[{datetime.now().isoformat()}] DEBUG: LLM start called")
    
    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> Any:
        print(f"[{datetime.now().isoformat()}] DEBUG: LLM end called")
    
    def on_tool_start(self, serialized: Dict[str, Any], input_str: str, **kwargs: Any) -> Any:
        tool_name = serialized.get('name', 'unknown')
        print(f"[{datetime.now().isoformat()}] DEBUG: Tool start called: {tool_name}")
        print(f"[{datetime.now().isoformat()}] DEBUG: Tool input: {input_str[:100]}..." if len(input_str) > 100 else f"[{datetime.now().isoformat()}] DEBUG: Tool input: {input_str}")
    
    def on_tool_end(self, output: str, **kwargs: Any) -> Any:
        # Handle both string output and ToolMessage object
        if hasattr(output, 'content'):
            # It's a ToolMessage object
            output_str = str(output.content) if output.content else str(output)
        else:
            # It's a string
            output_str = str(output)
        
        output_preview = output_str[:100] + "..." if len(output_str) > 100 else output_str
        print(f"[{datetime.now().isoformat()}] DEBUG: Tool end called with output: {output_preview}")

    def on_agent_action(self, action: AgentAction, **kwargs: Any) -> Any:
        print(f"[{datetime.now().isoformat()}] DEBUG: Agent action - Tool: {action.tool}")

    def on_agent_finish(self, finish: AgentFinish, **kwargs: Any) -> Any:
        print(f"[{datetime.now().isoformat()}] DEBUG: Agent finished with: {finish.return_values}")

def explorer_node(state: WorkerState, model: str = None) -> dict:
    from sqlalchemy import create_engine
    from backend.oracle_db import OracleDB
    from langchain_community.utilities import SQLDatabase
    from langchain_community.agent_toolkits.sql.toolkit import SQLDatabaseToolkit
    ora_db = OracleDB()
    engine = create_engine(ora_db.get_conn_str())
    db = SQLDatabase(engine)
    step = state['step']
    llm = GroqLLM(model).get_model() if model else GroqLLM().get_model()
    sql_toolkit = SQLDatabaseToolkit(db=db, llm=llm)
    tavily_tool = TavilySearch(max_results=5,topic="general")
    tools = [tavily_tool]
    tools.extend(sql_toolkit.get_tools())
    agent_exec = create_react_agent(llm,tools=tools,prompt=WORKER_PROMPT)
    query = (f"You are given a task to do the analysis based on context. Context is a one step of a plan to answer query for a law firm. "
             f"Make sure to make answer lawyer friendly."
             f"Given this context:\nDescription: {step.description} \n Analyze this information and provide relevant insights."
             f"When providing insights make sure to include relevant links. Also provide examples wherever possible. "
             f"If there are any industry standard practises include those as well. The analysis should be limited to 200 to 300 words. ")
    messages = [HumanMessage(content=query)]
    res = agent_exec.invoke({'messages':messages},{'recursion_limit': 40})
    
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
    response = chain.invoke({"context": state['complete_context'],"role": state['role'], "description": get_description_from_role_json(state["role"])})
    return {"answer": response.content}

def final_answer_node_data_base(state: State) -> dict:
    llm = GroqLLM().get_model()
    prompt = PromptTemplate(
        template=FINAL_ANSWER_DATABASE_PROMPT,
        input_variables=["context","question", "role", "description"],
    )
    chain = prompt | llm
    response = chain.invoke({"question": state['query'],"context": state['complete_context'],"role": state['role'], "description": get_description_from_role_json(state["role"])})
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
    Reverted from async implementation for better stability.
    """
    # Use connection pool to avoid expensive database setup
    from backend.connection_pool import get_pooled_tools
    
    llm = GroqLLM().get_model()
    tavily_tool = TavilySearch(max_results=8, topic="general", country="us")
    
    # Get tools from connection pool (includes SQL toolkit and internal toolkit)
    pooled_tools = get_pooled_tools(llm)
    tools = [tavily_tool]
    tools.extend(pooled_tools)
    
    from .utils import get_description_from_role_json, retry_on_rate_limit
    
    # Use agent pool to get cached React agent
    from backend.agent_pool import get_pooled_planned_answer_agent
    agent_exec = get_pooled_planned_answer_agent(tools, state.get('role', 'default'))
    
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
        for msg in messages:
            print(msg)
            
        if isinstance(messages[-1], AIMessage):
            final_answer = messages[-1].content
        else:
            final_answer = "No Response"
        
        # Send completion message
        if websocket_progress_callback.progress_manager and thread_id:
            websocket_progress_callback._send_progress("✅ Analysis planning complete! Preparing detailed insights...")
        
        # Log messages for debugging
        if final_answer and isinstance(final_answer, list) and 'text' in final_answer[0]:
            text_content = final_answer[0]['text']
            print(text_content)
        
        return {"answer": text_content}
        
    except Exception as e:
        print(f"Error in create_planned_answer_node: {str(e)}")
        
        # Send error recovery message
        if 'websocket_progress_callback' in locals() and websocket_progress_callback.progress_manager and thread_id:
            websocket_progress_callback._send_progress("⚠️ Nyxo encountered an issue during analysis - working on alternative approach...")
        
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
    # Use connection pool to avoid expensive database setup
    from backend.connection_pool import get_pooled_tools
    
    llm = GroqLLM().get_model()
    pooled_tools = get_pooled_tools(llm)
    
    # Use agent pool to get cached React agent
    from backend.agent_pool import get_pooled_sections_agent
    agent_exec = get_pooled_sections_agent(pooled_tools)
    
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
    Synchronous database node that executes SQL queries and returns complete_context.
    """
    print(f"[{datetime.now().isoformat()}] Entering database_node...")
    total_start_time = time.time()

    # Use connection pool to avoid expensive setup
    from backend.connection_pool import get_pooled_database, get_pooled_tools
    from backend.llm_model import GroqLLM
    from .utils import retry_on_rate_limit
    
    print(f"[{datetime.now().isoformat()}] Using connection pool for database access...")
    infrastructure_start = time.time()
    
    # Get cached database connection and tools
    db = get_pooled_database()
    llm = GroqLLM().get_model()
    tools = get_pooled_tools(llm)
    
    infrastructure_time = time.time() - infrastructure_start
    print(f"[{datetime.now().isoformat()}] Infrastructure setup completed in {infrastructure_time:.2f}s")

    question = state['query']

    # Use agent pool to get cached React agent
    from backend.agent_pool import get_pooled_database_agent
    sql_agent = get_pooled_database_agent(tools, db.dialect)

    try:
        message = HumanMessage(content=question)
        
        # Get thread_id from state for WebSocket progress updates
        thread_id = getattr(state, '_thread_id', None) or state.get('thread_id')
        print(f"[DATABASE NODE DEBUG] Thread ID extracted from state: {thread_id}")
        print(f"[DATABASE NODE DEBUG] State type: {type(state)}")
        print(f"[DATABASE NODE DEBUG] State keys: {list(state.keys()) if hasattr(state, 'keys') else 'Not a dict'}")
        
        # Create a custom progress callback that sends messages directly (if available)
        # This will be used for immediate progress updates during database operations
        def send_db_progress(message: str):
            """Send database progress message"""
            print(f"[DB PROGRESS] {message}")
            # Note: Direct WebSocket sending is handled by the main workflow loop
            # This is just for logging during database operations
        
        # Initialize callback handlers
        timing_callback = TimingCallbackHandler()
        debug_callback = DebugCallbackHandler()
        websocket_progress_callback = WebSocketProgressCallbackHandler(thread_id=thread_id)
        print(f"[DATABASE NODE DEBUG] WebSocket callback initialized with thread_id: {websocket_progress_callback.thread_id}")
        print(f"[DATABASE NODE DEBUG] Progress manager available: {websocket_progress_callback.progress_manager is not None}")
        
        config = {
            'recursion_limit': 40,
            'callbacks': [timing_callback, debug_callback, websocket_progress_callback]
        }

        # Send progress updates during database operations
        send_db_progress("🧠 Nyxo is analyzing your database query requirements...")

        # Use retry mechanism for rate limit handling
        print(f"[{datetime.now().isoformat()}] Invoking SQL agent to generate and execute query...")
        print(f"[{datetime.now().isoformat()}] Callback handlers initialized: timing={timing_callback}, debug={debug_callback}, websocket={websocket_progress_callback}")
        agent_start_time = time.time()
        
        send_db_progress("🔍 Nyxo is planning the optimal SQL query strategy...")
        
        res = retry_on_rate_limit(
            sql_agent.invoke, 
            {'messages': [message]}, 
            config
        )
        agent_end_time = time.time()
        agent_elapsed = agent_end_time - agent_start_time
        print(f"[{datetime.now().isoformat()}] SQL agent invocation finished. Total agent time: {agent_elapsed:.2f} seconds.")
        print(f"[{datetime.now().isoformat()}] Callback handler after execution - LLM thinking time: {timing_callback.llm_thinking_time:.2f}s")
        print(f"[{datetime.now().isoformat()}] Callback handler after execution - Total tools executed: {len(timing_callback.tool_details)}")

        messages = res['messages']
        
        send_db_progress("✅ Database analysis complete! Preparing comprehensive results...")
        
        if isinstance(messages[-1], AIMessage):
            final_answer = messages[-1].content
        else:
            final_answer = "No Response"
        
        # Log messages for debugging
        print("#############################\n", final_answer, "\n#############################")
        
        # Display comprehensive timing summary
        print(timing_callback.get_timing_summary())

        total_end_time = time.time()
        total_elapsed = total_end_time - total_start_time
        print(f"[{datetime.now().isoformat()}] Exiting database_node. Total time taken: {total_elapsed:.2f} seconds.")

        return {"complete_context": final_answer}
        
    except Exception as e:
        print(f"Error in database_node: {str(e)}")
        
        total_end_time = time.time()
        total_elapsed = total_end_time - total_start_time
        print(f"[{datetime.now().isoformat()}] Exiting database_node with error. Total time taken: {total_elapsed:.2f} seconds.")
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