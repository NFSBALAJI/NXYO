from typing import Any, Dict, List, Union
import time
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult
from langchain_core.agents import AgentAction, AgentFinish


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
            from backend.database.database_progress_system import progress_manager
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
        if self.check_if_report_tool(tool_name):
            self._send_progress(f"📈 Nyxo is checking report {tool_name}...")
        elif 'sql' in tool_name.lower():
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

    def get_report_tool_name_and_description(self, tool_name: str) -> str:
       from backend.ai.report_tools.reports_toolkit import ReportsToolkit
       toolkit = ReportsToolkit()
       tool = toolkit.get_tool_by_name(tool_name)
       return f"**{tool.name}** - {tool.description}"
    
    def check_if_report_tool(self, tool_name: str) -> bool:
       from backend.ai.report_tools.reports_toolkit import ReportsToolkit
       toolkit = ReportsToolkit()
       tool = toolkit.get_tool_by_name(tool_name)
       return tool is not None