from typing import Any, Dict, List, Union, Optional
import time
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult
from langchain_core.agents import AgentAction, AgentFinish
from backend.logging.logging_config import get_component_logger
from backend.logging.logger_utils import log_llm_interaction


class TokenTrackingCallbackHandler(BaseCallbackHandler):
    """
    Comprehensive token tracking callback handler that monitors and logs token usage 
    for all LLM interactions in a request workflow.
    """
    
    def __init__(self, thread_id: str = None, user_id: str = None, state_update_callback: callable = None):
        self.thread_id = thread_id
        self.user_id = user_id
        self.state_update_callback = state_update_callback  # Optional callback to update workflow state
        self.logger = get_component_logger("token_tracking", thread_id=thread_id, user_id=user_id)
        
        # Token tracking per LLM call
        self.llm_calls = []  # List of individual LLM call token data
        
        # Cumulative token tracking for the entire request
        self.total_prompt_tokens = 0
        self.total_completion_tokens = 0
        self.total_tokens = 0
        
        # Model-specific token tracking
        self.model_usage = {}  # model_name -> {prompt_tokens, completion_tokens, total_tokens, call_count}
        
        # Current LLM call tracking
        self.current_llm_start_time = None
        self.current_llm_model = None
        self.current_llm_call_id = None
        
        self.logger.debug("Token tracking initialized", extra={
            "workflow_step": "token_tracking_init",
            "thread_id": self.thread_id,
            "user_id": self.user_id
        })

    def on_llm_start(self, serialized: Dict[str, Any], prompts: List[str], **kwargs: Any) -> Any:
        """Run when LLM starts - prepare for token tracking."""
        self.current_llm_start_time = time.time()
        self.current_llm_call_id = len(self.llm_calls) + 1
        
        # Extract model information
        self.current_llm_model = self._extract_model_name(serialized)
        
        # Store prompts for potential token estimation fallback
        self.current_prompts = prompts
        
        # Calculate input token estimate (rough approximation)
        input_text = ' '.join(prompts) if prompts else ''
        estimated_prompt_tokens = self._estimate_tokens_from_text(input_text)
        
        self.logger.debug("LLM call started", extra={
            "workflow_step": "llm_token_start",
            "thread_id": self.thread_id,
            "user_id": self.user_id,
            "call_id": self.current_llm_call_id,
            "model": self.current_llm_model,
            "estimated_prompt_tokens": int(estimated_prompt_tokens),
            "prompt_length": len(input_text)
        })

    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> Any:
        """Run when LLM ends - extract and log token usage."""
        if not self.current_llm_start_time:
            return
            
        # Calculate execution time
        execution_time = time.time() - self.current_llm_start_time
        execution_time_ms = int(execution_time * 1000)
        
        # Extract token usage from LLMResult
        token_usage = self._extract_token_usage(response)
        
        # If we couldn't extract tokens from the response, estimate them
        if token_usage['total_tokens'] == 0:
            token_usage = self._estimate_token_usage_fallback(response)
        
        # Record this LLM call
        llm_call_data = {
            'call_id': self.current_llm_call_id,
            'model': self.current_llm_model,
            'execution_time_ms': execution_time_ms,
            'prompt_tokens': token_usage.get('prompt_tokens', 0),
            'completion_tokens': token_usage.get('completion_tokens', 0),
            'total_tokens': token_usage.get('total_tokens', 0),
            'timestamp': time.time()
        }
        
        self.llm_calls.append(llm_call_data)
        
        # Update cumulative totals
        self.total_prompt_tokens += token_usage.get('prompt_tokens', 0)
        self.total_completion_tokens += token_usage.get('completion_tokens', 0)
        self.total_tokens += token_usage.get('total_tokens', 0)
        
        # Update model-specific usage
        model_name = self.current_llm_model
        if model_name not in self.model_usage:
            self.model_usage[model_name] = {
                'prompt_tokens': 0,
                'completion_tokens': 0,
                'total_tokens': 0,
                'call_count': 0
            }
        
        self.model_usage[model_name]['prompt_tokens'] += token_usage.get('prompt_tokens', 0)
        self.model_usage[model_name]['completion_tokens'] += token_usage.get('completion_tokens', 0)
        self.model_usage[model_name]['total_tokens'] += token_usage.get('total_tokens', 0)
        self.model_usage[model_name]['call_count'] += 1
        
        # Log this individual LLM interaction using existing logger utility
        log_llm_interaction(
            logger=self.logger,
            model=model_name,
            prompt_tokens=token_usage.get('prompt_tokens'),
            completion_tokens=token_usage.get('completion_tokens'),
            total_tokens=token_usage.get('total_tokens'),
            thread_id=self.thread_id,
            user_id=self.user_id,
            execution_time_ms=execution_time_ms
        )
        
        # Update workflow state if callback is provided
        if self.state_update_callback:
            try:
                summary_data = self.get_request_token_summary()
                self.state_update_callback(summary_data)
            except Exception as state_error:
                self.logger.warning(f"Failed to update state with token data: {state_error}")
        
        # Log detailed token tracking information
        self.logger.info("LLM call completed with token usage", extra={
            "workflow_step": "llm_token_end",
            "thread_id": self.thread_id,
            "user_id": self.user_id,
            "call_id": self.current_llm_call_id,
            "model": model_name,
            "execution_time_ms": execution_time_ms,
            "token_usage": token_usage,
            "cumulative_tokens": {
                "total_prompt_tokens": self.total_prompt_tokens,
                "total_completion_tokens": self.total_completion_tokens,
                "total_tokens": self.total_tokens
            }
        })
        
        # Reset current call tracking
        self.current_llm_start_time = None
        self.current_llm_model = None
        self.current_llm_call_id = None

    def _extract_model_name(self, serialized: Dict[str, Any]) -> str:
        """Extract model name from serialized LLM information."""
        # Try different common locations for model name
        model_name = (
            serialized.get('kwargs', {}).get('model_name') or
            serialized.get('kwargs', {}).get('model') or
            serialized.get('model_name') or
            serialized.get('model') or
            serialized.get('id', [])[-1] if serialized.get('id') else 'unknown'
        )
        return str(model_name)

    def _extract_token_usage(self, response: LLMResult) -> Dict[str, int]:
        """Extract token usage information from LLMResult."""
        token_usage = {
            'prompt_tokens': 0,
            'completion_tokens': 0, 
            'total_tokens': 0
        }
        
        # Debug logging to understand the response structure
        self.logger.debug("Extracting token usage from LLMResult", extra={
            "workflow_step": "token_extraction_debug",
            "thread_id": self.thread_id,
            "has_llm_output": hasattr(response, 'llm_output'),
            "llm_output_keys": list(response.llm_output.keys()) if hasattr(response, 'llm_output') and response.llm_output else [],
            "has_generations": hasattr(response, 'generations'),
            "generations_count": len(response.generations) if hasattr(response, 'generations') else 0
        })
        
        # Method 1: Check llm_output for token_usage (most common location)
        if hasattr(response, 'llm_output') and response.llm_output:
            usage = response.llm_output.get('token_usage', {})
            if usage:
                token_usage['prompt_tokens'] = usage.get('prompt_tokens', 0)
                token_usage['completion_tokens'] = usage.get('completion_tokens', 0)
                token_usage['total_tokens'] = usage.get('total_tokens', 0)
                
                self.logger.debug("Found token usage in llm_output", extra={
                    "workflow_step": "token_extraction_found",
                    "thread_id": self.thread_id,
                    "source": "llm_output",
                    "token_usage": token_usage
                })
        
        # Method 2: Check generations for token usage (alternative location)
        if (token_usage['total_tokens'] == 0 and 
            hasattr(response, 'generations') and response.generations):
            
            for i, generation_list in enumerate(response.generations):
                for j, generation in enumerate(generation_list):
                    if hasattr(generation, 'generation_info') and generation.generation_info:
                        # Check for token_usage in generation_info
                        usage = generation.generation_info.get('token_usage', {})
                        if usage:
                            token_usage['prompt_tokens'] = max(token_usage['prompt_tokens'], usage.get('prompt_tokens', 0))
                            token_usage['completion_tokens'] = max(token_usage['completion_tokens'], usage.get('completion_tokens', 0))
                            token_usage['total_tokens'] = max(token_usage['total_tokens'], usage.get('total_tokens', 0))
                            
                            self.logger.debug("Found token usage in generations", extra={
                                "workflow_step": "token_extraction_found",
                                "thread_id": self.thread_id,
                                "source": f"generations[{i}][{j}]",
                                "token_usage": token_usage
                            })
                        
                        # Check for usage stats in different keys
                        for usage_key in ['usage', 'usage_metadata', 'finish_reason_info']:
                            alt_usage = generation.generation_info.get(usage_key, {})
                            if isinstance(alt_usage, dict) and any(k in alt_usage for k in ['prompt_tokens', 'completion_tokens', 'total_tokens']):
                                token_usage['prompt_tokens'] = max(token_usage['prompt_tokens'], alt_usage.get('prompt_tokens', 0))
                                token_usage['completion_tokens'] = max(token_usage['completion_tokens'], alt_usage.get('completion_tokens', 0))
                                token_usage['total_tokens'] = max(token_usage['total_tokens'], alt_usage.get('total_tokens', 0))
                                
                                self.logger.debug("Found token usage in alternative key", extra={
                                    "workflow_step": "token_extraction_found",
                                    "thread_id": self.thread_id,
                                    "source": f"generations[{i}][{j}].{usage_key}",
                                    "token_usage": token_usage
                                })
        
        # Method 3: Check if response itself has usage information (some providers)
        if token_usage['total_tokens'] == 0:
            for usage_attr in ['usage', 'token_usage', 'usage_metadata']:
                if hasattr(response, usage_attr):
                    usage = getattr(response, usage_attr)
                    if isinstance(usage, dict) and any(k in usage for k in ['prompt_tokens', 'completion_tokens', 'total_tokens']):
                        token_usage['prompt_tokens'] = max(token_usage['prompt_tokens'], usage.get('prompt_tokens', 0))
                        token_usage['completion_tokens'] = max(token_usage['completion_tokens'], usage.get('completion_tokens', 0))
                        token_usage['total_tokens'] = max(token_usage['total_tokens'], usage.get('total_tokens', 0))
                        
                        self.logger.debug("Found token usage in response attribute", extra={
                            "workflow_step": "token_extraction_found",
                            "thread_id": self.thread_id,
                            "source": f"response.{usage_attr}",
                            "token_usage": token_usage
                        })
        
        # Method 4: Deep inspection of response structure for debugging
        if token_usage['total_tokens'] == 0:
            self.logger.debug("No token usage found, inspecting response structure", extra={
                "workflow_step": "token_extraction_deep_debug",
                "thread_id": self.thread_id,
                "response_type": type(response).__name__,
                "response_dict": str(response.__dict__)[:500] if hasattr(response, '__dict__') else "No __dict__",
                "response_dir": [attr for attr in dir(response) if not attr.startswith('_')][:20]
            })
        
        # If total_tokens is not provided but we have prompt and completion, calculate it
        if (token_usage['total_tokens'] == 0 and 
            token_usage['prompt_tokens'] > 0 and token_usage['completion_tokens'] > 0):
            token_usage['total_tokens'] = token_usage['prompt_tokens'] + token_usage['completion_tokens']
        
        # Log final result
        self.logger.debug("Token extraction completed", extra={
            "workflow_step": "token_extraction_complete",
            "thread_id": self.thread_id,
            "final_token_usage": token_usage
        })
        
        return token_usage

    def _estimate_tokens_from_text(self, text: str) -> int:
        """Estimate token count from text using a simple heuristic."""
        if not text:
            return 0
        
        # Simple estimation: 1 token ≈ 0.75 words for English text
        # This is a rough approximation and varies by model and language
        word_count = len(text.split())
        estimated_tokens = int(word_count * 1.3)
        
        return estimated_tokens

    def _estimate_token_usage_fallback(self, response: LLMResult) -> Dict[str, int]:
        """Fallback method to estimate token usage when not available in response."""
        self.logger.info("Using fallback token estimation", extra={
            "workflow_step": "token_estimation_fallback",
            "thread_id": self.thread_id,
            "model": self.current_llm_model
        })
        
        # Estimate prompt tokens from stored prompts
        prompt_text = ' '.join(self.current_prompts) if self.current_prompts else ''
        estimated_prompt_tokens = self._estimate_tokens_from_text(prompt_text)
        
        # Estimate completion tokens from response content
        completion_text = ''
        if hasattr(response, 'generations') and response.generations:
            for generation_list in response.generations:
                for generation in generation_list:
                    if hasattr(generation, 'text'):
                        completion_text += generation.text
                    elif hasattr(generation, 'message') and hasattr(generation.message, 'content'):
                        completion_text += generation.message.content
        
        estimated_completion_tokens = self._estimate_tokens_from_text(completion_text)
        estimated_total_tokens = estimated_prompt_tokens + estimated_completion_tokens
        
        self.logger.info("Token estimation completed", extra={
            "workflow_step": "token_estimation_complete",
            "thread_id": self.thread_id,
            "estimated_prompt_tokens": estimated_prompt_tokens,
            "estimated_completion_tokens": estimated_completion_tokens,
            "estimated_total_tokens": estimated_total_tokens,
            "prompt_chars": len(prompt_text),
            "completion_chars": len(completion_text)
        })
        
        return {
            'prompt_tokens': estimated_prompt_tokens,
            'completion_tokens': estimated_completion_tokens,
            'total_tokens': estimated_total_tokens
        }

    def get_request_token_summary(self) -> Dict[str, Any]:
        """Generate a comprehensive token usage summary for the entire request."""
        return {
            'total_llm_calls': len(self.llm_calls),
            'total_prompt_tokens': self.total_prompt_tokens,
            'total_completion_tokens': self.total_completion_tokens,
            'total_tokens': self.total_tokens,
            'model_usage': self.model_usage.copy(),
            'individual_calls': self.llm_calls.copy(),
            'thread_id': self.thread_id,
            'user_id': self.user_id
        }

    def get_token_summary_formatted(self) -> str:
        """Generate a formatted string summary of token usage."""
        if not self.llm_calls:
            return "No LLM calls tracked."
        
        summary = "\n" + "="*80 + "\n"
        summary += "TOKEN USAGE SUMMARY\n"
        summary += "="*80 + "\n"
        
        # Overall summary
        summary += f"Total LLM Calls: {len(self.llm_calls)}\n"
        summary += f"Total Prompt Tokens: {self.total_prompt_tokens:,}\n"
        summary += f"Total Completion Tokens: {self.total_completion_tokens:,}\n"
        summary += f"Total Tokens: {self.total_tokens:,}\n"
        summary += "-"*80 + "\n"
        
        # Model breakdown
        summary += "MODEL BREAKDOWN:\n"
        for model, usage in self.model_usage.items():
            summary += f"  {model}:\n"
            summary += f"    Calls: {usage['call_count']}\n"
            summary += f"    Prompt Tokens: {usage['prompt_tokens']:,}\n"
            summary += f"    Completion Tokens: {usage['completion_tokens']:,}\n"
            summary += f"    Total Tokens: {usage['total_tokens']:,}\n"
        
        summary += "-"*80 + "\n"
        
        # Individual call details
        summary += "INDIVIDUAL CALLS:\n"
        summary += f"{'Call':<4} | {'Model':<25} | {'Prompt':<8} | {'Completion':<10} | {'Total':<8} | {'Time(ms)':<8}\n"
        summary += "-"*80 + "\n"
        
        for call in self.llm_calls:
            model_short = call['model'][:24] if len(call['model']) > 24 else call['model']
            summary += f"{call['call_id']:<4} | {model_short:<25} | {call['prompt_tokens']:<8} | {call['completion_tokens']:<10} | {call['total_tokens']:<8} | {call['execution_time_ms']:<8}\n"
        
        summary += "="*80 + "\n"
        
        return summary

    def log_request_summary(self):
        """Log the final token usage summary for this request."""
        summary_data = self.get_request_token_summary()
        
        self.logger.info("Request token usage summary", extra={
            "workflow_step": "token_tracking_summary",
            "thread_id": self.thread_id,
            "user_id": self.user_id,
            "token_summary": summary_data
        })
        
        # Also log formatted summary for easy reading
        formatted_summary = self.get_token_summary_formatted()
        self.logger.info(f"Formatted token summary:\n{formatted_summary}")
        
        return summary_data
