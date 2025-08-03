#!/usr/bin/env python3
"""
Test script to make actual login API call and check response
"""

import sys
import os
import requests
import json
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from backend.logging.logging_config import get_component_logger

logger = get_component_logger("test_actual_login")

def test_actual_login():
    """Test actual login API call"""
    
    try:
        # Test login API endpoint
        login_url = "http://localhost:8000/api/auth/login"
        login_data = {
            "username": "ashwind112",
            "password": "password123"
        }
        
        logger.info("Making actual login API call...")
        logger.info(f"URL: {login_url}")
        logger.info(f"Data: {login_data}")
        
        response = requests.post(login_url, json=login_data)
        
        logger.info(f"Response status: {response.status_code}")
        
        if response.status_code == 200:
            response_data = response.json()
            logger.info("Login successful!")
            logger.info("Response data:")
            for key, value in response_data.items():
                logger.info(f"  {key}: {value}")
            
            # Check if lawfirm fields are present
            if 'lawfirm_id' in response_data:
                logger.info(f"✅ lawfirm_id is present: {response_data['lawfirm_id']}")
            else:
                logger.error("❌ lawfirm_id is missing from response")
                
            if 'lawfirm_name' in response_data:
                logger.info(f"✅ lawfirm_name is present: {response_data['lawfirm_name']}")
            else:
                logger.error("❌ lawfirm_name is missing from response")
        else:
            logger.error(f"Login failed with status {response.status_code}")
            logger.error(f"Response: {response.text}")
        
    except Exception as e:
        logger.error(f"Error testing actual login: {str(e)}")
        raise

if __name__ == "__main__":
    test_actual_login() 