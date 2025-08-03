# Password Encryption System

This document describes the password encryption system implemented for securing database passwords in the NyxO backend.

## Overview

The password encryption system encrypts database passwords stored in `schema_passwords.json` to prevent them from being exposed in version control. The system uses Fernet symmetric encryption with a master key derived from an environment variable.

## Files

- `backend/core/password_encryption.py` - Core encryption/decryption functionality
- `scripts/encrypt_passwords.py` - Script to set up encryption
- `scripts/test_encryption.py` - Test script to verify encryption works
- `json_data/schema_passwords_encrypted.json` - Encrypted passwords file (generated)

## Setup Instructions

### 1. Install Dependencies

The encryption system requires the `cryptography` package. It's already added to `requirements.txt`:

```bash
pip install cryptography
```

### 2. Generate Master Key

Run the encryption setup script:

```bash
cd nyxo-backend
python scripts/encrypt_passwords.py
```

This script will:
- Generate a master encryption key
- Encrypt your current `schema_passwords.json` file
- Create `schema_passwords_encrypted.json`
- Provide instructions for setting up the environment variable

### 3. Set Environment Variable

Add the master key to your environment variables:

```bash
export NYXO_MASTER_KEY='your_generated_master_key_here'
```

For permanent setup, add this to your shell profile (`.bashrc`, `.zshrc`, etc.) or use a `.env` file.

### 4. Test the System

Verify that encryption is working:

```bash
python scripts/test_encryption.py
```

## How It Works

### Encryption Process

1. **Master Key**: A master key is stored in the `NYXO_MASTER_KEY` environment variable
2. **Key Derivation**: The master key is used with PBKDF2 to derive a Fernet key
3. **Encryption**: Each password is encrypted using Fernet symmetric encryption
4. **Storage**: Encrypted passwords are stored in `schema_passwords_encrypted.json`

### Decryption Process

1. **Environment Check**: The system checks for the `NYXO_MASTER_KEY` environment variable
2. **Key Derivation**: Same PBKDF2 process to derive the Fernet key
3. **Decryption**: Passwords are decrypted on-demand when connecting to databases
4. **Fallback**: If encrypted file doesn't exist, falls back to unencrypted file

## Security Features

- **Symmetric Encryption**: Uses Fernet (AES-128 in CBC mode with PKCS7 padding)
- **Key Derivation**: PBKDF2 with 100,000 iterations for key strengthening
- **Environment Variables**: Master key stored in environment, not in code
- **Fallback Support**: Graceful fallback to unencrypted files if needed
- **Git Ignore**: Encrypted file automatically ignored by version control

## Usage in Code

The encryption is transparent to your existing code. The `OracleDB` class automatically:

1. Checks for encrypted passwords file first
2. Decrypts passwords if found
3. Falls back to unencrypted file if needed

```python
from backend.database.oracle_db import OracleDB

# This will automatically use encrypted passwords if available
db = OracleDB(schema="Almazanlaw_AI")
db.connect()
```

## Deployment Considerations

### Development Environment

1. Set the `NYXO_MASTER_KEY` environment variable
2. Run the encryption setup script
3. The encrypted file will be generated locally

### Production Environment

1. **Environment Variables**: Ensure `NYXO_MASTER_KEY` is set in production
2. **File Deployment**: Deploy the encrypted passwords file to production
3. **Security**: Keep the master key secure and share it securely with your team
4. **Backup**: Keep a secure backup of the master key

## Troubleshooting

### Common Issues

1. **"Master key not found" error**
   - Ensure `NYXO_MASTER_KEY` environment variable is set
   - Check that the variable name is correct (case-sensitive)

2. **"Error decrypting schema passwords"**
   - Verify the master key matches the one used for encryption
   - Check that the encrypted file is not corrupted

3. **Fallback to unencrypted file**
   - This is normal if the encrypted file doesn't exist
   - Run the encryption setup script to create the encrypted file

### Testing

Use the test script to verify everything is working:

```bash
python scripts/test_encryption.py
```

## Security Best Practices

1. **Master Key Security**: Keep the master key secure and limit access
2. **Environment Variables**: Use secure methods to set environment variables
3. **File Permissions**: Ensure encrypted file has appropriate permissions
4. **Regular Rotation**: Consider rotating the master key periodically
5. **Monitoring**: Monitor for any decryption failures or security issues 