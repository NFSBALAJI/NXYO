#!/usr/bin/env python3
"""
Test script to verify password encryption and decryption functionality.
"""

import os
import sys
import json
from pathlib import Path

# Add the backend directory to the Python path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from backend.core.password_encryption import PasswordEncryption, generate_master_key


def test_encryption():
    """Test the encryption and decryption functionality"""
    print("=== Testing Password Encryption ===")
    print()
    
    # Test 1: Basic encryption/decryption
    print("1. Testing basic encryption/decryption...")
    master_key = generate_master_key()
    encryption = PasswordEncryption(master_key)
    
    test_password = "test_password_123"
    encrypted = encryption.encrypt_password(test_password)
    decrypted = encryption.decrypt_password(encrypted)
    
    if test_password == decrypted:
        print("✅ Basic encryption/decryption test passed")
    else:
        print("❌ Basic encryption/decryption test failed")
        return False
    
    # Test 2: Test with actual schema passwords
    print("\n2. Testing with actual schema passwords...")
    schema_file = Path("json_data/schema_passwords.json")
    if not schema_file.exists():
        print(f"❌ Schema file {schema_file} not found")
        return False
    
    try:
        # Load original passwords
        with open(schema_file, 'r') as f:
            original_data = json.load(f)
        
        # Encrypt passwords
        encryption.encrypt_schema_passwords(
            str(schema_file), 
            "json_data/test_encrypted.json"
        )
        
        # Decrypt passwords
        decrypted_passwords = encryption.decrypt_schema_passwords("json_data/test_encrypted.json")
        
        # Compare with original
        original_passwords = {item['db_schema']: item['db_schema_password'] for item in original_data['details']}
        
        if original_passwords == decrypted_passwords:
            print("✅ Schema password encryption/decryption test passed")
        else:
            print("❌ Schema password encryption/decryption test failed")
            return False
        
        # Clean up test file
        os.remove("json_data/test_encrypted.json")
        
    except Exception as e:
        print(f"❌ Error testing schema passwords: {e}")
        return False
    
    # Test 3: Test environment variable loading
    print("\n3. Testing environment variable loading...")
    try:
        # Set environment variable
        os.environ['NYXO_MASTER_KEY'] = master_key
        
        # Create encryption instance without passing key
        env_encryption = PasswordEncryption()
        
        # Test encryption/decryption
        test_pwd = "env_test_password"
        encrypted_pwd = env_encryption.encrypt_password(test_pwd)
        decrypted_pwd = env_encryption.decrypt_password(encrypted_pwd)
        
        if test_pwd == decrypted_pwd:
            print("✅ Environment variable loading test passed")
        else:
            print("❌ Environment variable loading test failed")
            return False
            
    except Exception as e:
        print(f"❌ Error testing environment variable loading: {e}")
        return False
    
    print("\n🎉 All encryption tests passed!")
    return True


def main():
    """Main function"""
    success = test_encryption()
    
    if success:
        print("\n✅ Encryption system is working correctly!")
        print("\n📋 Next steps:")
        print("1. Run the encryption setup script:")
        print("   python scripts/encrypt_passwords.py")
        print("2. Add the master key to your environment variables")
        print("3. Update your deployment process to include the master key")
    else:
        print("\n❌ Encryption tests failed. Please check the implementation.")
        sys.exit(1)


if __name__ == "__main__":
    main() 