#!/usr/bin/env python3
"""
Migration script to import schemas from JSON file to database
This script reads schema_passwords.json and creates schema records in the database.
"""

import sys
import json
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.database.sqlite_db import SQLiteDB
from backend.core.password_encryption import PasswordEncryption

def migrate_schemas_from_json():
    """Migrate schemas from JSON file to database"""
    print("Migrating schemas from JSON to database...")
    
    # Path to JSON file
    json_file = Path(__file__).parent.parent / 'json_data' / 'schema_passwords.json'
    
    if not json_file.exists():
        print(f"❌ JSON file not found: {json_file}")
        return False
    
    try:
        # Load JSON data
        with open(json_file, 'r') as f:
            data = json.load(f)
        
        schemas = data.get('details', [])
        if not schemas:
            print("❌ No schemas found in JSON file")
            return False
        
        print(f"Found {len(schemas)} schemas in JSON file")
        
        # Initialize database and encryption
        db = SQLiteDB()
        db.connect()
        encryption = PasswordEncryption()
        
        # Migrate each schema
        migrated = 0
        skipped = 0
        
        for schema in schemas:
            schema_name = schema.get('db_schema')
            password = schema.get('db_schema_password')
            
            if not schema_name or not password:
                print(f"⚠️  Skipping invalid schema entry: {schema}")
                skipped += 1
                continue
            
            # Check if schema already exists
            existing = db.get_schema_by_name(schema_name)
            if existing:
                print(f"⚠️  Schema '{schema_name}' already exists, skipping...")
                skipped += 1
                continue
            
            # Encrypt password
            encrypted_password = encryption.encrypt_password(password)
            
            # Add to database
            try:
                schema_id = db.add_schema(
                    schema_name=schema_name,
                    encrypted_password=encrypted_password,
                    description=f"Migrated from schema_passwords.json"
                )
                print(f"✓ Migrated schema: {schema_name} (ID: {schema_id})")
                migrated += 1
            except Exception as e:
                print(f"❌ Failed to migrate schema '{schema_name}': {e}")
                skipped += 1
        
        db.close()
        
        print(f"\n{'='*50}")
        print(f"Migration complete!")
        print(f"  Migrated: {migrated}")
        print(f"  Skipped: {skipped}")
        print(f"  Total: {len(schemas)}")
        print(f"{'='*50}")
        
        if migrated > 0:
            print("\n✅ Schemas successfully migrated to database")
            print("💡 You can now manage schemas through the admin panel")
            return True
        else:
            print("\n⚠️  No new schemas were migrated")
            return skipped == len(schemas)  # Success if all were skipped (already migrated)
        
    except Exception as e:
        print(f"❌ Error during migration: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = migrate_schemas_from_json()
    sys.exit(0 if success else 1)

