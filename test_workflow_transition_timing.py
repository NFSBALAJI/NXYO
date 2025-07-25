#!/usr/bin/env python3
"""
Test to identify the exact source of the 17.6-second delay in workflow transitions.
This test will examine the transition between choose_query_type and database_node
with detailed timing of each step in the workflow execution.
"""

import time
import uuid
from backend.workflow import get_workflow
from langgraph.checkpoint.memory import MemorySaver

def detailed_workflow_transition_test():
    """
    Test workflow transitions with detailed timing to identify the delay.
    """
    print("🔍 DETAILED WORKFLOW TRANSITION TIMING TEST")
    print("=" * 60)
    
    # Create workflow with memory checkpointer
    checkpointer = MemorySaver()
    workflow = get_workflow(checkpointer=checkpointer)
    
    # Test query that triggers database routing
    test_query = "What is the total revenue for personal injury cases this year?"
    
    # Create thread configuration
    thread_config = {
        "configurable": {
            "thread_id": f"transition-test-{uuid.uuid4().hex[:8]}"
        }
    }
    
    print(f"🎯 Test Query: {test_query}")
    print(f"🧵 Thread ID: {thread_config['configurable']['thread_id']}")
    print()
    
    # Track timing for each node
    node_timings = {}
    execution_start = time.time()
    
    try:
        # Stream workflow execution with detailed timing
        for chunk in workflow.stream({"query": test_query}, config=thread_config):
            current_time = time.time()
            elapsed_from_start = current_time - execution_start
            
            if chunk:
                for node_name, node_output in chunk.items():
                    node_timings[node_name] = {
                        "start_time": elapsed_from_start,
                        "timestamp": current_time
                    }
                    
                    print(f"⏰ [{elapsed_from_start:6.2f}s] Starting: {node_name}")
                    
                    # Show relevant state information for key nodes
                    if node_name == "choose_query_type" and isinstance(node_output, dict):
                        query_type = node_output.get('query_type', 'NOT_SET')
                        print(f"   📊 Query Type Decision: {query_type}")
                    
                    elif node_name == "database_node":
                        print(f"   🗄️  Database Node Starting (FINALLY!)")
                        
                        # Check what took so long
                        if "choose_query_type" in node_timings:
                            choose_end_time = node_timings["choose_query_type"]["start_time"]
                            db_start_time = elapsed_from_start
                            gap_time = db_start_time - choose_end_time
                            print(f"   ⚠️  GAP IDENTIFIED: {gap_time:.2f}s between choose_query_type and database_node")
                    
                    # Add small delay to see timing more clearly
                    time.sleep(0.1)
                    
                    end_time = time.time()
                    node_execution_time = end_time - current_time
                    total_elapsed = end_time - execution_start
                    
                    node_timings[node_name]["end_time"] = total_elapsed
                    node_timings[node_name]["execution_time"] = node_execution_time
                    
                    print(f"   ✅ [{total_elapsed:6.2f}s] Completed: {node_name} (took {node_execution_time:.3f}s)")
                    print()
    
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return None
    
    total_execution_time = time.time() - execution_start
    
    print("=" * 60)
    print("📈 WORKFLOW TRANSITION ANALYSIS")
    print("=" * 60)
    
    # Analyze node timings
    sorted_nodes = sorted(node_timings.items(), key=lambda x: x[1]["start_time"])
    
    for i, (node_name, timing) in enumerate(sorted_nodes):
        start_time = timing["start_time"]
        execution_time = timing["execution_time"]
        
        print(f"{i+1:2d}. {node_name:25s} | Start: {start_time:6.2f}s | Duration: {execution_time:6.3f}s")
        
        # Check for gaps between nodes
        if i > 0:
            prev_node_name, prev_timing = sorted_nodes[i-1]
            prev_end_time = prev_timing["end_time"]
            current_start_time = start_time
            gap = current_start_time - prev_end_time
            
            if gap > 0.5:  # Flag gaps longer than 500ms
                print(f"    🚨 SIGNIFICANT GAP: {gap:.2f}s gap after {prev_node_name}")
    
    print()
    print(f"⏱️  Total Execution Time: {total_execution_time:.2f}s")
    
    # Identify the largest gap
    largest_gap = 0
    largest_gap_location = None
    
    for i in range(1, len(sorted_nodes)):
        prev_node_name, prev_timing = sorted_nodes[i-1]
        current_node_name, current_timing = sorted_nodes[i]
        
        gap = current_timing["start_time"] - prev_timing["end_time"]
        if gap > largest_gap:
            largest_gap = gap
            largest_gap_location = f"{prev_node_name} → {current_node_name}"
    
    if largest_gap_location:
        print(f"🎯 LARGEST GAP: {largest_gap:.2f}s between {largest_gap_location}")
        
        if largest_gap > 5:  # If gap is significant
            print("🔍 ROOT CAUSE ANALYSIS:")
            print("   This gap indicates a workflow state transition delay")
            print("   Possible causes:")
            print("   - Checkpointer serialization/deserialization")
            print("   - Conditional edge evaluation delay")
            print("   - LangGraph internal state management")
            print("   - Event loop scheduling issues")
    
    return node_timings


def test_conditional_edge_timing():
    """
    Test the conditional edge function directly to see if it's causing the delay.
    """
    print("\n🔍 CONDITIONAL EDGE FUNCTION TIMING TEST")
    print("=" * 60)
    
    from backend.utils import check_if_data_or_analysis
    
    # Test the conditional function directly
    test_state = {"query_type": "DATABASE"}
    
    start_time = time.time()
    result = check_if_data_or_analysis(test_state)
    end_time = time.time()
    
    execution_time = end_time - start_time
    
    print(f"🎯 Test State: {test_state}")
    print(f"📊 Conditional Result: {result}")
    print(f"⏱️  Function Execution Time: {execution_time:.6f}s")
    
    if execution_time < 0.001:
        print("✅ Conditional edge function is NOT the source of delay")
    else:
        print("⚠️  Conditional edge function may be contributing to delay")
    
    return execution_time


if __name__ == "__main__":
    print("🚀 Starting Workflow Transition Timing Analysis")
    print()
    
    # Test 1: Direct conditional edge timing
    edge_time = test_conditional_edge_timing()
    
    # Test 2: Full workflow transition timing
    workflow_timings = detailed_workflow_transition_test()
    
    print("\n" + "=" * 60)
    print("🎉 ANALYSIS COMPLETE")
    print("=" * 60)
    
    if workflow_timings:
        print("✅ Workflow timing data collected successfully")
        print("📋 Use this data to identify the exact source of the delay")
    else:
        print("❌ Failed to collect workflow timing data")
