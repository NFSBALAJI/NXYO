#!/usr/bin/env python3
"""
Test the WebSocketProgressCallbackHandler functionality
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.exploration import WebSocketProgressCallbackHandler, TimingCallbackHandler
from backend.database_progress_system import progress_manager
import time

def test_websocket_progress_callback():
    """Test the WebSocket progress callback handler"""
    print("🧪 Testing WebSocketProgressCallbackHandler")
    print("=" * 50)
    
    # Create a test callback to capture messages
    messages_received = []
    
    def test_callback(message):
        messages_received.append(message)
        print(f"📨 Received: {message}")
    
    # Register test callback with progress manager
    thread_id = "test-websocket-callback-123"
    progress_manager.register_progress_callback(thread_id, test_callback)
    
    # Create WebSocket progress callback handler
    websocket_callback = WebSocketProgressCallbackHandler(thread_id=thread_id)
    
    print(f"\n🚀 Testing WebSocket callback with thread_id: {thread_id}")
    
    # Simulate various callback events
    print("\n1. Testing LLM start/end...")
    websocket_callback.on_llm_start({}, ["test prompt"])
    time.sleep(0.5)
    websocket_callback.on_llm_end(None)
    time.sleep(0.5)
    
    print("\n2. Testing tool start/end...")
    websocket_callback.on_tool_start({"name": "sql_query_tool", "description": "Execute SQL queries"}, "SELECT * FROM test")
    time.sleep(0.5)
    websocket_callback.on_tool_end("Query results: 5 rows returned")
    time.sleep(0.5)
    
    print("\n3. Testing multiple LLM calls...")
    for i in range(3):
        websocket_callback.on_llm_start({}, [f"prompt {i+2}"])
        time.sleep(0.3)
        websocket_callback.on_llm_end(None)
        time.sleep(0.3)
    
    print("\n4. Testing agent actions...")
    from langchain_core.agents import AgentAction
    action = AgentAction(tool="query_executor", tool_input="test input", log="test log")
    websocket_callback.on_agent_action(action)
    time.sleep(0.5)
    
    from langchain_core.agents import AgentFinish
    finish = AgentFinish(return_values={"output": "test result"}, log="finished")
    websocket_callback.on_agent_finish(finish)
    
    # Cleanup
    progress_manager.unregister_progress_callback(thread_id)
    
    print(f"\n📊 Test Results:")
    print(f"   - Total messages received: {len(messages_received)}")
    print(f"   - WebSocket callback working: {'✅' if len(messages_received) > 0 else '❌'}")
    
    return len(messages_received) > 0

if __name__ == "__main__":
    success = test_websocket_progress_callback()
    if success:
        print("\n✅ WebSocketProgressCallbackHandler test PASSED")
    else:
        print("\n❌ WebSocketProgressCallbackHandler test FAILED")
