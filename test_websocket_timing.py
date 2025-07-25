#!/usr/bin/env python3

"""
WebSocket test to verify the 23-second delay fix by connecting to the WebSocket endpoint
and measuring response times with proper progress tracking.
"""

import asyncio
import websockets
import json
import time
import uuid
from datetime import datetime

async def test_websocket_timing():
    """Test WebSocket response timing after the cache fix."""
    print("🚀 Testing WebSocket Database Response Time")
    print("=" * 60)
    
    client_id = str(uuid.uuid4())[:8]
    uri = f"ws://localhost:8000/ws/chat/{client_id}"
    
    test_query = "What is the total revenue by attorney?"
    print(f"📤 Query: {test_query}")
    
    try:
        async with websockets.connect(uri, open_timeout=10) as websocket:
            print("✅ Connected to WebSocket")
            
            # Send the query
            message = {
                "message": test_query,
                "user_id": "test_user"
            }
            
            start_time = time.time()
            print(f"🕐 Start time: {datetime.now().isoformat()}")
            
            await websocket.send(json.dumps(message))
            print("📤 Query sent, waiting for response...")
            
            progress_messages = []
            first_progress_time = None
            database_node_start_time = None
            final_answer_time = None
            
            # Listen for messages
            timeout = 60  # 60 second timeout
            while True:
                try:
                    # Wait for message with timeout
                    message = await asyncio.wait_for(websocket.recv(), timeout=timeout)
                    current_time = time.time()
                    elapsed = current_time - start_time
                    
                    try:
                        data = json.loads(message)
                        
                        if "progress" in data:
                            progress_msg = data["progress"]
                            progress_messages.append((elapsed, progress_msg))
                            
                            if first_progress_time is None:
                                first_progress_time = elapsed
                            
                            # Look for database node start
                            if ("searching the database" in progress_msg.lower() or 
                                "database" in progress_msg.lower()):
                                if database_node_start_time is None:
                                    database_node_start_time = elapsed
                                    print(f"📊 [{elapsed:5.1f}s] Database operations started: {progress_msg}")
                            else:
                                print(f"📨 [{elapsed:5.1f}s] Progress: {progress_msg}")
                        
                        elif "answer" in data:
                            final_answer_time = elapsed
                            answer_preview = str(data["answer"])[:100]
                            print(f"🎯 [{elapsed:5.1f}s] Final Answer: {answer_preview}...")
                            break
                            
                    except json.JSONDecodeError:
                        print(f"📨 [{elapsed:5.1f}s] Raw message: {message}")
                        
                except asyncio.TimeoutError:
                    current_time = time.time()
                    elapsed = current_time - start_time
                    print(f"⏰ Timeout after {elapsed:.1f}s - no more messages")
                    break
                    
            # Analysis
            total_time = time.time() - start_time
            print(f"\n{'='*60}")
            print("TIMING ANALYSIS")
            print(f"{'='*60}")
            print(f"📊 Total messages received: {len(progress_messages)}")
            print(f"⏱️  Total time: {total_time:.2f}s")
            
            if first_progress_time:
                print(f"⚡ First progress message: {first_progress_time:.2f}s")
            
            if database_node_start_time:
                print(f"🗄️  Database operations started: {database_node_start_time:.2f}s")
                
            if final_answer_time:
                print(f"✅ Final answer received: {final_answer_time:.2f}s")
                
                if database_node_start_time:
                    db_execution_time = final_answer_time - database_node_start_time
                    print(f"📊 Database execution time: {db_execution_time:.2f}s")
                    
                    if db_execution_time < 10:
                        print("🎉 EXCELLENT! Database operations are now fast!")
                    elif db_execution_time < 20:
                        print("✅ GOOD! Significant improvement in database operations")
                    else:
                        print("⚠️  Still slow - may need further optimization")
            
            # Check overall performance
            if total_time < 15:
                print("🎉 OVERALL: Excellent performance!")
            elif total_time < 25:
                print("✅ OVERALL: Good improvement!")
            else:
                print("⚠️  OVERALL: Still needs optimization")
                
    except Exception as e:
        print(f"❌ WebSocket test failed: {str(e)}")

def main():
    """Run the WebSocket timing test."""
    asyncio.run(test_websocket_timing())

if __name__ == "__main__":
    main()
