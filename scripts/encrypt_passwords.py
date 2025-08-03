#!/usr/bin/env python3
"""
Script to encrypt schema passwords and set up the encryption system.
Run this script to encrypt your current schema_passwords.json file.
"""

import os
import sys
import json
from pathlib import Path

# Add the backend directory to the Python path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from backend.core.password_encryption import PasswordEncryption, generate_master_key, setup_encryption_interactive


def main():
    """Main function to handle password encryption setup"""
    print("=== NyxO Schema Password Encryption ===")
    print()
    
    # Check if we're in the right directory
    schema_file = Path("json_data/schema_passwords.json")
    if not schema_file.exists():
        print(f"❌ Error: {schema_file} not found!")
        print("Please run this script from the nyxo-backend directory.")
        return
    
    # Check if encrypted file already exists
    encrypted_file = Path("json_data/schema_passwords_encrypted.json")
    if encrypted_file.exists():
        print(f"⚠️  Encrypted file {encrypted_file} already exists!")
        overwrite = input("Do you want to overwrite it? (y/n): ").strip().lower()
        if overwrite != 'y':
            print("Operation cancelled.")
            return
    
    # Run the interactive setup
    setup_encryption_interactive()
    
    print()
    print("🎉 Password encryption setup complete!")
    print()
    print("📋 Summary of what was done:")
    print("1. Generated a master encryption key")
    print("2. Encrypted all passwords in schema_passwords.json")
    print("3. Created schema_passwords_encrypted.json")
    print()
    print("🔧 Next steps:")
    print("1. Add the master key to your environment variables:")
    print("   export NYXO_MASTER_KEY='your_generated_key'")
    print("2. Add schema_passwords_encrypted.json to .gitignore")
    print("3. Update your code to use the encrypted passwords")
    print("4. Keep your master key secure and share it with your team")


if __name__ == "__main__":
    main() 