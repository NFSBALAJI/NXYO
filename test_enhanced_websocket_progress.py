#!/usr/bin/env python3
"""
Test the new WebSocket progress functionality with real database operations
"""
import asyncio
import websockets
import json
import time
from datetime import datetime

async def test_database_progress_messages():
    uri = "ws://localhost:5001/ws/chat/progress-test-client"
    
    try:
        print("🔌 Connecting to WebSocket...")
        async with websockets.connect(uri, open_timeout=15) as websocket:
            print("✅ Connected to WebSocket")
            
            # Send a test message that should trigger database operations
            test_message = {
                "message": "What is the average attorney utilization rate for our top performing practice areas?",
                "user_id": "test-progress-user"
            }
            
            print(f"📤 Sending database query: {test_message['message']}")
            await websocket.send(json.dumps(test_message))
            
            print("👂 Listening for progress messages...")
            message_count = 0
            progress_messages = []
            start_time = time.time()
            
            while True:
                try:
                    # Wait for message with longer timeout for database operations
                    message = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                    data = json.loads(message)
                    
                    message_count += 1
                    elapsed = time.time() - start_time
                    
                    if "progress" in data:
                        progress_msg = data['progress']
                        progress_messages.append(progress_msg)
                        print(f"📨 [{elapsed:6.1f}s] Progress: {progress_msg}")
                        
                        # Look for our new WebSocket callback messages
                        if any(indicator in progress_msg for indicator in ['🧠', '🗄️', '💡', '✅', '🚀', '🔍', '⚙️']):
                            print(f"    🎯 NEW CALLBACK MESSAGE DETECTED!")
                            
                    elif "answer" in data:
                        print(f"🎯 [{elapsed:.1f}s] Final Answer Received!")
                        print(f"📝 Answer preview: {data['answer'][:150]}...")
                        break
                    elif "clarification_needed" in data:
                        print(f"❓ [{elapsed:.1f}s] Clarification Needed: {data.get('question', 'N/A')}")
                        break
                    elif "error" in data:
                        print(f"❌ [{elapsed:.1f}s] Error: {data['error']}")
                        break
                    else:
                        print(f"📥 [{elapsed:.1f}s] Other: {list(data.keys())}")
                        
                except asyncio.TimeoutError:
                    print(f"⏰ Timeout waiting for message (got {message_count} messages so far)")
                    if message_count == 0:
                        print("❌ No messages received - connection may have failed")
                        break
                    continue
                except websockets.exceptions.ConnectionClosed:
                    print("🔌 Connection closed")
                    break
            
            print(f"\n📊 Test Summary:")
            print(f"   - Total messages received: {message_count}")
            print(f"   - Progress messages: {len(progress_messages)}")
            print(f"   - Total elapsed time: {time.time() - start_time:.1f}s")
            
            # Analyze progress messages for new callback patterns
            callback_messages = [msg for msg in progress_messages if any(indicator in msg for indicator in ['🧠', '🗄️', '💡', '✅', '🚀', '🔍', '⚙️'])]
            print(f"   - New callback messages: {len(callback_messages)}")
            
            if callback_messages:
                print(f"\n🎯 WebSocket Callback Messages Found:")
                for i, msg in enumerate(callback_messages, 1):
                    print(f"   {i:2d}. {msg}")
            
            return len(progress_messages) > 5  # Expect multiple progress messages
            
    except Exception as e:
        print(f"❌ WebSocket test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_analysis_progress_messages():
    uri = "ws://localhost:5001/ws/chat/analysis-test-client"
    
    try:
        print("\n" + "="*60)
        print("🔬 Testing Analysis Progress Messages")
        print("="*60)
        
        async with websockets.connect(uri, open_timeout=15) as websocket:
            print("✅ Connected to WebSocket for analysis test")
            
            # Send a test message that should trigger analysis workflow
            test_message = {
                "message": "Provide a comprehensive analysis of law firm billing trends and their impact on profitability",
                "user_id": "test-analysis-user"
            }
            
            print(f"📤 Sending analysis query: {test_message['message']}")
            await websocket.send(json.dumps(test_message))
            
            print("👂 Listening for analysis progress messages...")
            analysis_progress = []
            start_time = time.time()
            
            while True:
                try:
                    message = await asyncio.wait_for(websocket.recv(), timeout=8.0)
                    data = json.loads(message)
                    elapsed = time.time() - start_time
                    
                    if "progress" in data:
                        progress_msg = data['progress']
                        analysis_progress.append(progress_msg)
                        print(f"📨 [{elapsed:6.1f}s] Progress: {progress_msg}")
                        
                    elif "answer" in data:
                        print(f"🎯 [{elapsed:.1f}s] Analysis Complete!")
                        break
                    elif "clarification_needed" in data:
                        print(f"❓ [{elapsed:.1f}s] Clarification needed")
                        break
                    elif "error" in data:
                        print(f"❌ [{elapsed:.1f}s] Error: {data['error']}")
                        break
                        
                except asyncio.TimeoutError:
                    print(f"⏰ Analysis timeout (got {len(analysis_progress)} messages)")
                    break
                except websockets.exceptions.ConnectionClosed:
                    break
            
            print(f"\n📊 Analysis Test Summary:")
            print(f"   - Analysis progress messages: {len(analysis_progress)}")
            
            return len(analysis_progress) > 0
            
    except Exception as e:
        print(f"❌ Analysis test failed: {e}")
        return False

def main():
    print("🧪 Testing Enhanced WebSocket Progress Messages")
    print("=" * 60)
    print("This test validates that the new WebSocketProgressCallbackHandler")
    print("is working during actual database and analysis operations.")
    print("=" * 60)
    
    async def run_tests():
        # Test database progress messages
        db_success = await test_database_progress_messages()
        
        # Wait a bit between tests
        await asyncio.sleep(2)
        
        # Test analysis progress messages  
        analysis_success = await test_analysis_progress_messages()
        
        print("\n" + "=" * 60)
        print("🏁 FINAL RESULTS")
        print("=" * 60)
        print(f"Database Progress Test: {'✅ PASSED' if db_success else '❌ FAILED'}")
        print(f"Analysis Progress Test: {'✅ PASSED' if analysis_success else '❌ FAILED'}")
        
        if db_success and analysis_success:
            print("\n🎉 ALL TESTS PASSED! WebSocket progress callbacks are working!")
        else:
            print("\n⚠️  Some tests failed. Check the output above for details.")
            
        return db_success and analysis_success
    
    return asyncio.run(run_tests())

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
