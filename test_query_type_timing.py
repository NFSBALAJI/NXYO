#!/usr/bin/env python3

"""
Test script to measure the timing of the make_query_type_decision function
to identify the source of the 23-second delay.
"""

import time
from datetime import datetime
from backend.state import State
from backend.category_decision import make_query_type_decision

def test_query_type_decision_timing():
    """Test the timing of query type decision making."""
    print("🔍 Testing Query Type Decision Timing")
    print("=" * 60)
    
    # Test queries that should go to DATABASE
    test_queries = [
        "What is the total revenue by attorney?",
        "Show me attorney performance metrics",
        "What are our top performing practice areas?",
        "Show case values by practice area for 2024"
    ]
    
    for i, query in enumerate(test_queries, 1):
        print(f"\nTest {i}: {query}")
        print(f"Time: {datetime.now().isoformat()}")
        
        # Create state
        state = State({'query': query})
        
        # Measure timing
        start_time = time.time()
        print(f"[{datetime.now().isoformat()}] Starting make_query_type_decision...")
        
        try:
            result = make_query_type_decision(state)
            end_time = time.time()
            elapsed = end_time - start_time
            
            print(f"[{datetime.now().isoformat()}] Completed make_query_type_decision")
            print(f"Result: {result}")
            print(f"⏱️  Time taken: {elapsed:.2f} seconds")
            
            if elapsed > 5:
                print("⚠️  WARNING: Query type decision took longer than expected!")
                
        except Exception as e:
            end_time = time.time()
            elapsed = end_time - start_time
            print(f"❌ Error: {str(e)}")
            print(f"⏱️  Time until error: {elapsed:.2f} seconds")
    
    print(f"\n{'='*60}")
    print("TIMING TEST COMPLETE")
    print(f"{'='*60}")

if __name__ == "__main__":
    test_query_type_decision_timing()
