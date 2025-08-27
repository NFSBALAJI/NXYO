#!/usr/bin/env python3
"""
Example script demonstrating how to use the token tracking functionality.

This script shows different ways to calculate and access token consumption
for requests in the Nyxo system.
"""

import sys
import os

# Add the backend directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from backend.streaming.state import State, TokenUsageSummary
from backend.ai.utils.token_utils import (
    get_total_tokens_consumed,
    get_tokens_by_model,
    get_request_token_summary_from_state,
    format_token_usage_for_display,
    estimate_cost_from_tokens
)
from backend.ai.callbacks import TokenTrackingCallbackHandler


def demonstrate_state_token_access():
    """Demonstrate how to access token usage from workflow state."""
    print("=" * 60)
    print("ACCESSING TOKEN USAGE FROM WORKFLOW STATE")
    print("=" * 60)
    
    # Example state with token usage data
    state = {
        'thread_id': 'example-thread-123',
        'user_id': 'user-456',
        'query': 'Show me revenue data for Q1',
        'token_usage': TokenUsageSummary(
            total_llm_calls=5,
            total_prompt_tokens=1250,
            total_completion_tokens=800,
            total_tokens=2050,
            model_usage={
                'gpt-4.1-2025-04-14': {
                    'prompt_tokens': 800,
                    'completion_tokens': 500,
                    'total_tokens': 1300,
                    'call_count': 3
                },
                'gpt-5-2025-08-07': {
                    'prompt_tokens': 450,
                    'completion_tokens': 300,
                    'total_tokens': 750,
                    'call_count': 2
                }
            }
        )
    }
    
    # Method 1: Get total tokens consumed
    total_tokens = get_total_tokens_consumed(state)
    print(f"Total tokens consumed: {total_tokens:,}")
    
    # Method 2: Get tokens by model
    model_breakdown = get_tokens_by_model(state)
    print(f"\nTokens by model:")
    for model, usage in model_breakdown.items():
        print(f"  {model}: {usage['total_tokens']:,} tokens ({usage['call_count']} calls)")
    
    # Method 3: Get complete summary
    summary = get_request_token_summary_from_state(state)
    print(f"\nComplete summary:")
    print(f"  Thread ID: {summary['thread_id']}")
    print(f"  User ID: {summary['user_id']}")
    print(f"  Total LLM calls: {summary['total_llm_calls']}")
    print(f"  Total tokens: {summary['total_tokens']:,}")
    
    # Method 4: Formatted display
    print("\n" + format_token_usage_for_display(state))
    
    # Method 5: Cost estimation
    cost_estimate = estimate_cost_from_tokens(state)
    print("Cost estimate (USD):")
    for model, cost in cost_estimate.items():
        if model != 'total':
            print(f"  {model}: ${cost:.4f}")
    print(f"  Total: ${cost_estimate['total']:.4f}")


def demonstrate_callback_usage():
    """Demonstrate how to use the TokenTrackingCallbackHandler directly."""
    print("\n" + "=" * 60)
    print("USING TOKEN TRACKING CALLBACK HANDLER")
    print("=" * 60)
    
    # Create a token tracking callback
    token_callback = TokenTrackingCallbackHandler(
        thread_id='demo-thread-789',
        user_id='demo-user-101'
    )
    
    # Simulate some token usage (this would normally be done by LangChain)
    print("Simulating LLM interactions...")
    
    # You would normally use this callback with LangChain like this:
    # config = {
    #     'callbacks': [token_callback, other_callbacks...]
    # }
    # response = agent.invoke(message, config=config)
    
    # For demonstration, let's manually show what the callback tracks
    print(f"Thread ID: {token_callback.thread_id}")
    print(f"User ID: {token_callback.user_id}")
    print(f"Total prompt tokens tracked: {token_callback.total_prompt_tokens}")
    print(f"Total completion tokens tracked: {token_callback.total_completion_tokens}")
    print(f"Total tokens tracked: {token_callback.total_tokens}")
    print(f"LLM calls made: {len(token_callback.llm_calls)}")
    
    # Get summary
    summary = token_callback.get_request_token_summary()
    print(f"\nRequest summary: {summary}")
    
    # Get formatted summary
    formatted = token_callback.get_token_summary_formatted()
    print(f"\nFormatted summary:\n{formatted}")


def demonstrate_integration_patterns():
    """Show common integration patterns for token tracking."""
    print("\n" + "=" * 60)
    print("INTEGRATION PATTERNS")
    print("=" * 60)
    
    print("1. In workflow nodes:")
    print("""
    from backend.ai.callbacks import TokenTrackingCallbackHandler
    from backend.ai.utils.token_utils import create_state_token_updater
    
    def my_workflow_node(state: State) -> dict:
        # Create state updater
        state_updater = create_state_token_updater(state)
        
        # Initialize token tracking
        token_callback = TokenTrackingCallbackHandler(
            thread_id=state.get('thread_id'),
            user_id=state.get('user_id'),
            state_update_callback=state_updater
        )
        
        # Use in agent config
        config = {
            'callbacks': [token_callback, other_callbacks...]
        }
        
        # Execute agent
        response = agent.invoke(message, config=config)
        
        # Token usage is automatically tracked and logged
        token_callback.log_request_summary()
        
        return {"answer": response.content}
    """)
    
    print("\n2. In API endpoints:")
    print("""
    @app.post("/api/chat")
    async def chat_endpoint(request: ChatRequest):
        # Initialize state with token tracking
        state = {
            'thread_id': request.thread_id,
            'user_id': request.user_id,
            'query': request.message
        }
        
        # Execute workflow (token tracking happens automatically)
        result = await workflow.ainvoke(state)
        
        # Get final token usage
        total_tokens = get_total_tokens_consumed(result)
        
        return {
            "answer": result['answer'],
            "tokens_used": total_tokens,
            "token_breakdown": get_tokens_by_model(result)
        }
    """)
    
    print("\n3. For monitoring and analytics:")
    print("""
    def log_request_metrics(state: State):
        summary = get_request_token_summary_from_state(state)
        cost_estimate = estimate_cost_from_tokens(state)
        
        # Log to your analytics system
        analytics.track('llm_request_completed', {
            'user_id': summary['user_id'],
            'thread_id': summary['thread_id'],
            'total_tokens': summary['total_tokens'],
            'estimated_cost': cost_estimate['total'],
            'model_breakdown': summary['model_usage']
        })
    """)


if __name__ == "__main__":
    print("NYXO TOKEN TRACKING DEMONSTRATION")
    print("=" * 60)
    
    demonstrate_state_token_access()
    demonstrate_callback_usage()
    demonstrate_integration_patterns()
    
    print("\n" + "=" * 60)
    print("KEY TAKEAWAYS:")
    print("=" * 60)
    print("""
1. Token tracking is automatically integrated into workflow nodes
2. Use get_total_tokens_consumed(state) to get total tokens for a request
3. Use get_tokens_by_model(state) to get per-model breakdown
4. Token usage is logged automatically with detailed summaries
5. State is updated in real-time during LLM calls
6. Cost estimation is available with estimate_cost_from_tokens()
7. All token data is available in logs for analytics and monitoring
    """)
