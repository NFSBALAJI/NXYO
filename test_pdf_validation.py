#!/usr/bin/env python3
"""
Test script to debug PDF export validation issues
"""

import requests
import json

def test_pdf_validation():
    """Test different request formats to identify validation issues"""
    
    # Test 1: Minimal request
    data1 = {
        "question": "Test question",
        "answer": "Test answer"
    }
    
    # Test 2: With chartData as None
    data2 = {
        "question": "Test question",
        "answer": "Test answer",
        "chartData": None
    }
    
    # Test 3: With chartData as empty dict
    data3 = {
        "question": "Test question",
        "answer": "Test answer",
        "chartData": {}
    }
    
    # Test 4: With lawfirm_id
    data4 = {
        "question": "Test question",
        "answer": "Test answer",
        "chartData": None,
        "lawfirm_id": 1
    }
    
    test_cases = [
        ("Minimal request", data1),
        ("With chartData None", data2),
        ("With chartData empty dict", data3),
        ("With lawfirm_id", data4)
    ]
    
    for test_name, data in test_cases:
        print(f"\nTesting: {test_name}")
        print(f"Data: {json.dumps(data, indent=2)}")
        
        try:
            response = requests.post(
                "http://localhost:8000/api/pdf/export",
                json=data,
                headers={"Content-Type": "application/json"}
            )
            
            print(f"Status: {response.status_code}")
            if response.status_code != 200:
                print(f"Response: {response.text}")
            else:
                print("✅ Success!")
                
        except Exception as e:
            print(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    test_pdf_validation() 