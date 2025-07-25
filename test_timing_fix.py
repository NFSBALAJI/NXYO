#!/usr/bin/env python3

"""
Quick test to verify the 23-second delay fix by making a direct HTTP request
to the backend API and measuring the response time.
"""

import time
import requests
import json
from datetime import datetime

def test_database_timing_fix():
    """Test if the database response time is now improved."""
    print("🚀 Testing Database Response Time After Cache Fix")
    print("=" * 60)
    
    # Test URL - using HTTP API directly
    url = "http://localhost:8000/chat"
    
    # Test query
    test_query = "What is the total revenue by attorney?"
    
    payload = {
        "message": test_query,
        "user_id": "test_user"
    }
    
    print(f"📤 Sending query: {test_query}")
    print(f"🕐 Start time: {datetime.now().isoformat()}")
    
    start_time = time.time()
    
    try:
        # Make the request with a reasonable timeout
        response = requests.post(url, json=payload, timeout=120)
        end_time = time.time()
        elapsed_time = end_time - start_time
        
        print(f"🕐 End time: {datetime.now().isoformat()}")
        print(f"⏱️  Total response time: {elapsed_time:.2f} seconds")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Request successful!")
            print(f"📝 Response preview: {str(result.get('answer', 'No answer'))[:100]}...")
            
            # Check if the response time is improved
            if elapsed_time < 15:
                print(f"🎉 SUCCESS! Response time is greatly improved ({elapsed_time:.2f}s < 15s)")
            elif elapsed_time < 25:
                print(f"⚠️  Moderate improvement ({elapsed_time:.2f}s < 25s but still room for optimization)")
            else:
                print(f"❌ Still slow ({elapsed_time:.2f}s >= 25s)")
        else:
            print(f"❌ Request failed with status {response.status_code}")
            print(f"📝 Error: {response.text}")
            
    except requests.exceptions.Timeout:
        end_time = time.time()
        elapsed_time = end_time - start_time
        print(f"⏰ Request timed out after {elapsed_time:.2f} seconds")
        
    except Exception as e:
        end_time = time.time()
        elapsed_time = end_time - start_time
        print(f"❌ Request failed after {elapsed_time:.2f} seconds: {str(e)}")
        
    print(f"\n{'='*60}")
    print("TIMING TEST COMPLETE")
    print(f"{'='*60}")

if __name__ == "__main__":
    test_database_timing_fix()
