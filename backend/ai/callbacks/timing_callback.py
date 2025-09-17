from typing import Any, Dict, List, Union
import time
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult
from langchain_core.agents import AgentAction, AgentFinish
from backend.logging.logging_config import get_component_logger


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
            
            # Extract token usage information if available
            token_info = {}
            if hasattr(response, 'llm_output') and response.llm_output:
                usage = response.llm_output.get('token_usage', {})
                if usage:
                    token_info = {
                        "prompt_tokens": usage.get('prompt_tokens', 0),
                        "completion_tokens": usage.get('completion_tokens', 0),
                        "total_tokens": usage.get('total_tokens', 0)
                    }
            
            log_extra = {
                "workflow_step": "llm_end",
                "thread_id": self.thread_id,
                "execution_time_ms": elapsed_ms
            }
            
            if token_info:
                log_extra["token_usage"] = token_info
            
            self.logger.info("LLM thinking completed", extra=log_extra)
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
            # Check if this is an expected interrupt (not a real error)
            is_interrupt = (
                "GraphInterrupt" in str(type(error)) or 
                "interrupt" in str(type(error)).lower() or
                "interrupt" in str(error).lower() or
                self.current_tool_name == "human_clarification_tool"
            )
            
            # Still count the time even if there was an error
            elapsed_ms = 0
            if self.current_tool_start_time and self.current_tool_name in self.tool_details:
                elapsed = time.time() - self.current_tool_start_time
                elapsed_ms = int(elapsed * 1000)
                self.tool_details[self.current_tool_name]['total_time'] += elapsed
                self.tool_details[self.current_tool_name]['call_count'] += 1
            
            if is_interrupt:
                # Log as info for expected interrupts
                self.logger.info("Tool interrupt (expected)", extra={
                    "workflow_step": "tool_interrupt",
                    "thread_id": self.thread_id,
                    "tool_name": self.current_tool_name,
                    "execution_time_ms": elapsed_ms,
                    "interrupt_type": str(type(error))
                })
            else:
                # Log as error for actual failures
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