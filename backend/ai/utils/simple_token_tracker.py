"""
Simple utility functions to calculate token consumption for a request.
This provides direct access to token information from the workflow state.
"""

from typing import Dict, Any, Optional
from backend.streaming.state import State
from backend.ai.utils.token_utils import get_total_tokens_consumed, get_tokens_by_model, get_request_token_summary_from_state


def calculate_total_tokens_consumed(state_or_thread_id) -> int:
    """
    Calculate total tokens consumed for a request.
    
    Args:
        state_or_thread_id: Either a State object or thread_id string
        
    Returns:
        Total number of tokens consumed (prompt + completion)
    """
    if isinstance(state_or_thread_id, dict):
        # It's a state object
        return get_total_tokens_consumed(state_or_thread_id)
    elif isinstance(state_or_thread_id, str):
        # It's a thread_id - we'd need to look up the state from somewhere
        # For now, return 0 and log that we need the full state
        print(f"Warning: Cannot calculate tokens from thread_id alone. Need full state object.")
        return 0
    else:
        return 0


def get_token_breakdown(state: State) -> Dict[str, Any]:
    """
    Get a complete breakdown of token usage for a request.
    
    Args:
        state: The workflow state object
        
    Returns:
        Dictionary with token breakdown by model and totals
    """
    return get_request_token_summary_from_state(state)


def get_simple_token_summary(state: State) -> str:
    """
    Get a simple, human-readable token summary.
    
    Args:
        state: The workflow state object
        
    Returns:
        String with basic token usage information
    """
    total_tokens = get_total_tokens_consumed(state)
    model_breakdown = get_tokens_by_model(state)
    
    if total_tokens == 0:
        return "No token usage data available yet."
    
    summary = f"Total tokens consumed: {total_tokens:,}\n"
    
    if model_breakdown:
        summary += "Breakdown by model:\n"
        for model, usage in model_breakdown.items():
            summary += f"  - {model}: {usage.get('total_tokens', 0):,} tokens ({usage.get('call_count', 0)} calls)\n"
    
    return summary


# Convenience function for direct usage
def tokens_consumed(state: State) -> int:
    """
    Quick function to get total tokens consumed.
    
    Usage:
        from backend.ai.utils.simple_token_tracker import tokens_consumed
        total = tokens_consumed(state)
    """
    return get_total_tokens_consumed(state)


# Example usage function
def print_token_usage(state: State) -> None:
    """
    Print token usage information to console.
    Useful for debugging or monitoring.
    """
    summary = get_simple_token_summary(state)
    print("\n" + "="*50)
    print("TOKEN USAGE SUMMARY")
    print("="*50)
    print(summary)
    print("="*50 + "\n")
