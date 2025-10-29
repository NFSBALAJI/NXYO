from typing import Any, Dict, List
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult
from langchain_core.agents import AgentAction, AgentFinish
from backend.logging.logging_config import get_component_logger


class DebugCallbackHandler(BaseCallbackHandler):
    """Debug callback handler for development and troubleshooting"""
    def __init__(self, thread_id: str = None):
        self.thread_id = thread_id
        self.logger = get_component_logger("debug_callback", thread_id=thread_id)
        self.logger.debug("DebugCallbackHandler initialized", extra={
            "workflow_step": "debug_callback_init",
            "thread_id": self.thread_id
        })
    
    def on_chat_model_stream(self, chunk, **kwargs):
        # 'chunk' contains the reasoning token
        if hasattr(chunk, 'content'):
            print(f"REASONING: {chunk.content}", end="", flush=True)
        else:
            print(chunk, end="", flush=True)
    def on_text(self, text, **kwargs):
        self.logger.info(f"DEBUG: Thought output: {text}", extra={
            "workflow_step": "debug_text",
            "thread_id": self.thread_id
        })
    
    def on_llm_start(self, serialized: Dict[str, Any], prompts: List[str], **kwargs: Any) -> Any:
        self.logger.info("DEBUG: LLM start called", extra={
            "workflow_step": "debug_llm_start",
            "thread_id": self.thread_id
        })
    
    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> Any:
        self.logger.info("DEBUG: LLM end called", extra={
            "workflow_step": "debug_llm_end",
            "thread_id": self.thread_id
        })
    
    def on_tool_start(self, serialized: Dict[str, Any], input_str: str, **kwargs: Any) -> Any:
        tool_name = serialized.get('name', 'unknown')
        input_preview = input_str[:100] + "..." if len(input_str) > 100 else input_str
        self.logger.info("DEBUG: Tool start called", extra={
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
        self.logger.info("DEBUG: Tool end called", extra={
            "workflow_step": "debug_tool_end",
            "thread_id": self.thread_id,
            "details": {"output_preview": output_preview}
        })

    def on_agent_action(self, action: AgentAction, **kwargs: Any) -> Any:
        self.logger.info("DEBUG: Agent action", extra={
            "workflow_step": "debug_agent_action",
            "thread_id": self.thread_id,
            "tool_name": action.tool
        })

    def on_agent_finish(self, finish: AgentFinish, **kwargs: Any) -> Any:
        self.logger.info("DEBUG: Agent finished", extra={
            "workflow_step": "debug_agent_finish",
            "thread_id": self.thread_id,
            "details": {"return_values": str(finish.return_values)[:200]}
        }) 