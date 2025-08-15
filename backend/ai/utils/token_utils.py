"""
Utility functions for token tracking and management within the workflow.
"""
from typing import Dict, Any, Optional
import time
from backend.streaming.state import State, TokenUsageSummary


def create_state_token_updater(state: State) -> callable:
    """
    Create a callback function that updates the workflow state with token usage data.
    
    Args:
        state: The workflow state object to update
        
    Returns:
        Callable function that can be passed to TokenTrackingCallbackHandler
    """
    def update_token_state(token_summary: Dict[str, Any]) -> None:
        """Update the state with current token usage information."""
        try:
            token_usage = TokenUsageSummary(
                total_llm_calls=token_summary.get('total_llm_calls', 0),
                total_prompt_tokens=token_summary.get('total_prompt_tokens', 0),
                total_completion_tokens=token_summary.get('total_completion_tokens', 0),
                total_tokens=token_summary.get('total_tokens', 0),
                model_usage=token_summary.get('model_usage', {}),
                last_updated=time.time()
            )
            state['token_usage'] = token_usage
        except Exception as e:
            print(f"Warning: Failed to update state with token data: {e}")
    
    return update_token_state


def get_total_tokens_consumed(state: State) -> int:
    """
    Get the total number of tokens consumed for a request from the state.
    
    Args:
        state: The workflow state containing token usage data
        
    Returns:
        Total tokens consumed (prompt + completion)
    """
    if 'token_usage' not in state or not state['token_usage']:
        return 0
    
    token_usage = state['token_usage']
    if isinstance(token_usage, dict):
        return token_usage.get('total_tokens', 0)
    elif hasattr(token_usage, 'total_tokens'):
        return token_usage.total_tokens
    
    return 0


def get_tokens_by_model(state: State) -> Dict[str, Dict[str, int]]:
    """
    Get token usage breakdown by model from the state.
    
    Args:
        state: The workflow state containing token usage data
        
    Returns:
        Dictionary mapping model names to their token usage
    """
    if 'token_usage' not in state or not state['token_usage']:
        return {}
    
    token_usage = state['token_usage']
    if isinstance(token_usage, dict):
        return token_usage.get('model_usage', {})
    elif hasattr(token_usage, 'model_usage'):
        return token_usage.model_usage
    
    return {}


def get_request_token_summary_from_state(state: State) -> Dict[str, Any]:
    """
    Extract a complete token usage summary from the workflow state.
    
    Args:
        state: The workflow state containing token usage data
        
    Returns:
        Dictionary containing complete token usage information
    """
    if 'token_usage' not in state or not state['token_usage']:
        return {
            'total_llm_calls': 0,
            'total_prompt_tokens': 0,
            'total_completion_tokens': 0,
            'total_tokens': 0,
            'model_usage': {},
            'thread_id': state.get('thread_id'),
            'user_id': state.get('user_id'),
            'last_updated': None
        }
    
    token_usage = state['token_usage']
    
    if isinstance(token_usage, dict):
        return {
            'total_llm_calls': token_usage.get('total_llm_calls', 0),
            'total_prompt_tokens': token_usage.get('total_prompt_tokens', 0),
            'total_completion_tokens': token_usage.get('total_completion_tokens', 0),
            'total_tokens': token_usage.get('total_tokens', 0),
            'model_usage': token_usage.get('model_usage', {}),
            'thread_id': state.get('thread_id'),
            'user_id': state.get('user_id'),
            'last_updated': token_usage.get('last_updated')
        }
    elif hasattr(token_usage, '__dict__'):
        return {
            'total_llm_calls': getattr(token_usage, 'total_llm_calls', 0),
            'total_prompt_tokens': getattr(token_usage, 'total_prompt_tokens', 0),
            'total_completion_tokens': getattr(token_usage, 'total_completion_tokens', 0),
            'total_tokens': getattr(token_usage, 'total_tokens', 0),
            'model_usage': getattr(token_usage, 'model_usage', {}),
            'thread_id': state.get('thread_id'),
            'user_id': state.get('user_id'),
            'last_updated': getattr(token_usage, 'last_updated', None)
        }
    
    return {
        'total_llm_calls': 0,
        'total_prompt_tokens': 0,
        'total_completion_tokens': 0,
        'total_tokens': 0,
        'model_usage': {},
        'thread_id': state.get('thread_id'),
        'user_id': state.get('user_id'),
        'last_updated': None
    }


def format_token_usage_for_display(state: State) -> str:
    """
    Format token usage information for display or logging.
    
    Args:
        state: The workflow state containing token usage data
        
    Returns:
        Formatted string showing token usage summary
    """
    summary = get_request_token_summary_from_state(state)
    
    if summary['total_tokens'] == 0:
        return "No token usage data available."
    
    output = f"""
Token Usage Summary:
===================
Total Tokens: {summary['total_tokens']:,}
  - Prompt Tokens: {summary['total_prompt_tokens']:,}
  - Completion Tokens: {summary['total_completion_tokens']:,}
Total LLM Calls: {summary['total_llm_calls']}

Model Breakdown:
"""
    
    for model, usage in summary['model_usage'].items():
        output += f"  {model}:\n"
        output += f"    Calls: {usage.get('call_count', 0)}\n"
        output += f"    Tokens: {usage.get('total_tokens', 0):,}\n"
    
    return output


def estimate_cost_from_tokens(state: State, pricing_per_1k_tokens: Optional[Dict[str, float]] = None) -> Dict[str, float]:
    """
    Estimate the cost of the request based on token usage and optional pricing.
    
    Args:
        state: The workflow state containing token usage data
        pricing_per_1k_tokens: Optional dict mapping model names to cost per 1K tokens
        
    Returns:
        Dictionary with cost estimates per model and total
    """
    if pricing_per_1k_tokens is None:
        # Default pricing estimates (in USD per 1K tokens) - these are rough estimates
        pricing_per_1k_tokens = {
            'gpt-4': 0.03,
            'gpt-4-turbo': 0.01,
            'gpt-4o': 0.005,
            'gpt-3.5-turbo': 0.002,
            'claude-3': 0.015,
            'llama': 0.001,  # Typically much cheaper or free
            'mixtral': 0.001,  # Typically much cheaper or free
        }
    
    model_usage = get_tokens_by_model(state)
    cost_breakdown = {}
    total_cost = 0.0
    
    for model, usage in model_usage.items():
        total_tokens = usage.get('total_tokens', 0)
        
        # Find matching pricing (handle partial model name matches)
        model_price = 0.0
        for price_model, price in pricing_per_1k_tokens.items():
            if price_model.lower() in model.lower():
                model_price = price
                break
        
        model_cost = (total_tokens / 1000) * model_price
        cost_breakdown[model] = model_cost
        total_cost += model_cost
    
    cost_breakdown['total'] = total_cost
    return cost_breakdown
