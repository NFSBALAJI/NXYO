#!/usr/bin/env python3
"""
Test script to demonstrate the unified SQLite database functionality.
Shows how to use both chat history and LangGraph checkpointer features.
"""

from backend.unified_db_manager import create_database_manager
from backend.workflow import get_workflow
from backend.state import State
import uuid

def test_unified_database():
    """Test the unified database functionality"""
    print("🧪 Testing Unified SQLite Database\n")
    
    # Create database manager
    db_manager = create_database_manager()
    
    try:
        # Test 1: Chat History Operations
        print("1️⃣ Testing Chat History Operations")
        test_thread_id = f"test-thread-{uuid.uuid4().hex[:8]}"
        
        # Save a test chat message
        db_manager.save_chat_message(
            message="What is the revenue for Q1 2024?",
            response="Based on the data analysis, Q1 2024 revenue was $2.5M.",
            thread_id=test_thread_id,
            user_id="test_user"
        )
        print(f"✓ Saved chat message for thread: {test_thread_id}")
        
        # Retrieve chat history
        history = db_manager.get_chat_history(thread_id=test_thread_id)
        print(f"✓ Retrieved {len(history)} chat messages")
        
        # Test 2: Workflow with Checkpointer
        print("\n2️⃣ Testing Workflow with Checkpointer")
        
        # Get the workflow with checkpointer (for testing, let it create its own)
        workflow = get_workflow()
        
        # Create thread configuration
        thread_config = {
            "configurable": {
                "thread_id": test_thread_id,
            }
        }
        
        # Test a simple query (this will create checkpoints)
        test_state = {"query": "What is the current date?"}
        
        print(f"✓ Running workflow for thread: {test_thread_id}")
        
        # Stream the workflow execution
        try:
            for chunk in workflow.stream(test_state, config=thread_config):
                if chunk:
                    print(f"   Workflow step: {list(chunk.keys())}")
        except Exception as e:
            print(f"   Workflow execution note: {e}")
        
        # Test 3: Check Database Statistics
        print("\n3️⃣ Database Statistics")
        
        # Get thread statistics
        stats = db_manager.get_thread_statistics(test_thread_id)
        print(f"Thread Statistics for {test_thread_id}:")
        for key, value in stats.items():
            print(f"  {key}: {value}")
        
        # Test 4: List All Threads
        print("\n4️⃣ All Threads Overview")
        all_threads = db_manager.list_all_threads()
        print(f"Total threads in database: {len(all_threads)}")
        
        # Show a few examples
        for i, thread_stats in enumerate(all_threads[:5]):  # Show first 5
            print(f"  Thread {i+1}: {thread_stats['thread_id'][:20]}... "
                  f"(Chat: {thread_stats['chat_messages']}, "
                  f"Checkpoints: {thread_stats['workflow_checkpoints']})")
        
        # Test 5: Verify Database Integrity
        print("\n5️⃣ Database Integrity Check")
        
        connection = db_manager.connection
        cursor = connection.cursor()
        
        # Check that all required tables exist
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {row[0] for row in cursor.fetchall()}
        
        required_tables = {'chat_history', 'users', 'checkpoints', 'writes'}
        if required_tables.issubset(tables):
            print("✅ All required tables present")
        else:
            missing = required_tables - tables
            print(f"❌ Missing tables: {missing}")
        
        # Check data counts
        for table in required_tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            print(f"  {table}: {count} records")
        
        print("\n✅ Unified database test completed successfully!")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        return False
    
    finally:
        db_manager.close()

if __name__ == "__main__":
    test_unified_database()
