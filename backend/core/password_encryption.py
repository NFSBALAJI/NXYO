import os
import json
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from typing import Dict, List, Any
import getpass


class PasswordEncryption:
    """Utility class for encrypting and decrypting passwords in JSON files"""
    
    def __init__(self, master_key: str = None):
        """
        Initialize the encryption utility
        
        Args:
            master_key: Master key for encryption. If None, will try to get from environment
        """
        if master_key is None:
            master_key = os.getenv('NYXO_MASTER_KEY')
            if not master_key:
                raise ValueError(
                    "Master key not found. Please set NYXO_MASTER_KEY environment variable "
                    "or provide it directly to the constructor."
                )
        
        self.master_key = master_key.encode()
        self.fernet = self._create_fernet()
    
    def _create_fernet(self) -> Fernet:
        """Create a Fernet instance for encryption/decryption"""
        # Use PBKDF2 to derive a key from the master key
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b'nyxo_salt_2024',  # Fixed salt for consistency
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(self.master_key))
        return Fernet(key)
    
    def encrypt_password(self, password: str) -> str:
        """Encrypt a password"""
        return self.fernet.encrypt(password.encode()).decode()
    
    def decrypt_password(self, encrypted_password: str) -> str:
        """Decrypt a password"""
        return self.fernet.decrypt(encrypted_password.encode()).decode()
    
    def encrypt_schema_passwords(self, input_file: str, output_file: str) -> None:
        """
        Encrypt passwords in a schema_passwords.json file
        
        Args:
            input_file: Path to the original schema_passwords.json file
            output_file: Path to save the encrypted version
        """
        try:
            with open(input_file, 'r') as f:
                data = json.load(f)
            
            # Encrypt each password
            encrypted_data = {
                "details": []
            }
            
            for item in data['details']:
                encrypted_item = {
                    "db_schema": item['db_schema'],
                    "db_schema_password": self.encrypt_password(item['db_schema_password'])
                }
                encrypted_data['details'].append(encrypted_item)
            
            # Save encrypted data
            with open(output_file, 'w') as f:
                json.dump(encrypted_data, f, indent=4)
            
            print(f"✅ Successfully encrypted passwords and saved to {output_file}")
            
        except Exception as e:
            raise Exception(f"Error encrypting schema passwords: {e}")
    
    def decrypt_schema_passwords(self, encrypted_file: str) -> Dict[str, str]:
        """
        Decrypt passwords from an encrypted schema_passwords.json file
        
        Args:
            encrypted_file: Path to the encrypted schema_passwords.json file
            
        Returns:
            Dictionary mapping schema names to decrypted passwords
        """
        try:
            with open(encrypted_file, 'r') as f:
                data = json.load(f)
            
            # Decrypt each password
            decrypted_passwords = {}
            for item in data['details']:
                schema = item['db_schema']
                encrypted_password = item['db_schema_password']
                decrypted_password = self.decrypt_password(encrypted_password)
                decrypted_passwords[schema] = decrypted_password
            
            return decrypted_passwords
            
        except Exception as e:
            raise Exception(f"Error decrypting schema passwords: {e}")


def generate_master_key() -> str:
    """Generate a new master key for encryption"""
    key = Fernet.generate_key()
    return key.decode()


def setup_encryption_interactive():
    """Interactive setup for password encryption"""
    print("=== NyxO Password Encryption Setup ===")
    print()
    
    # Check if master key exists
    existing_key = os.getenv('NYXO_MASTER_KEY')
    if existing_key:
        print("✅ Master key already found in environment")
        use_existing = input("Use existing key? (y/n): ").strip().lower()
        if use_existing == 'y':
            master_key = existing_key
        else:
            master_key = generate_master_key()
            print(f"🔑 Generated new master key: {master_key}")
            print("⚠️  Please add this to your environment variables:")
            print(f"   export NYXO_MASTER_KEY='{master_key}'")
    else:
        print("🔑 No master key found. Generating new one...")
        master_key = generate_master_key()
        print(f"🔑 Generated master key: {master_key}")
        print("⚠️  Please add this to your environment variables:")
        print(f"   export NYXO_MASTER_KEY='{master_key}'")
    
    print()
    
    # Encrypt the passwords
    input_file = "json_data/schema_passwords.json"
    output_file = "json_data/schema_passwords_encrypted.json"
    
    if not os.path.exists(input_file):
        print(f"❌ Input file {input_file} not found!")
        return
    
    try:
        encryption = PasswordEncryption(master_key)
        encryption.encrypt_schema_passwords(input_file, output_file)
        
        print()
        print("✅ Setup complete!")
        print(f"📁 Original file: {input_file}")
        print(f"🔒 Encrypted file: {output_file}")
        print()
        print("⚠️  Next steps:")
        print("1. Add the encrypted file to .gitignore")
        print("2. Update your code to use the encrypted file")
        print("3. Keep your master key secure!")
        
    except Exception as e:
        print(f"❌ Error during setup: {e}")


if __name__ == "__main__":
    setup_encryption_interactive() 