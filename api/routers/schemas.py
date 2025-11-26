"""
Schemas router for Nyxo Backend API

Handles Oracle schema management functionality (admin only).
"""

from typing import List
from fastapi import APIRouter, HTTPException, Depends
from backend.database.db_factory import create_database
from backend.core.auth import get_admin_user
from backend.core.password_encryption import PasswordEncryption
from backend.logging.logging_config import get_component_logger
from api.models import SchemaCreateRequest, SchemaUpdateRequest, SchemaResponse, SchemaListResponse

logger = get_component_logger("schemas_router")
router = APIRouter(prefix="/schemas", tags=["schema_management"])

# Initialize password encryption
password_encryption = PasswordEncryption()


@router.post('', response_model=SchemaResponse)
async def create_schema(
    schema_data: SchemaCreateRequest,
    current_user: dict = Depends(get_admin_user)
):
    """Create a new Oracle schema (admin only)"""
    logger.info(f"Admin schema creation request for: {schema_data.schema_name}")
    
    if not schema_data.schema_name or not schema_data.password:
        logger.warning("Schema creation attempt with missing fields")
        raise HTTPException(status_code=400, detail='Schema name and password are required.')
    
    db = create_database()
    try:
        db.connect()
        
        # Encrypt the password
        encrypted_password = password_encryption.encrypt_password(schema_data.password)
        
        # Add schema to database
        schema_id = db.add_schema(
            schema_name=schema_data.schema_name.strip(),
            encrypted_password=encrypted_password,
            description=schema_data.description
        )
        
        # Get the created schema (without returning password)
        schema = db.get_schema_by_id(schema_id)
        if not schema:
            raise HTTPException(status_code=500, detail='Failed to retrieve created schema')
        
        logger.info(f"Schema created successfully: {schema_data.schema_name} (ID: {schema_id})")
        
        # Return response without password
        return SchemaResponse(
            id=schema['id'],
            schema_name=schema['schema_name'],
            description=schema.get('description'),
            created_at=schema['created_at'],
            updated_at=schema['updated_at']
        )
        
    except Exception as e:
        if "already exists" in str(e):
            logger.warning(f"Schema creation failed - schema already exists: {schema_data.schema_name}")
            raise HTTPException(status_code=409, detail=f"Schema '{schema_data.schema_name}' already exists")
        else:
            logger.error(f"Schema creation failed for {schema_data.schema_name}: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@router.get('', response_model=SchemaListResponse)
async def get_all_schemas(current_user: dict = Depends(get_admin_user)):
    """Get all Oracle schemas (admin only)"""
    logger.info("Admin request to get all schemas")
    
    db = create_database()
    try:
        db.connect()
        schemas = db.get_all_schemas()
        
        logger.info(f"Retrieved {len(schemas)} schemas")
        
        # Return schemas without passwords
        return SchemaListResponse(
            schemas=[
                SchemaResponse(
                    id=schema['id'],
                    schema_name=schema['schema_name'],
                    description=schema.get('description'),
                    created_at=schema['created_at'],
                    updated_at=schema['updated_at']
                ) for schema in schemas
            ],
            total=len(schemas)
        )
        
    except Exception as e:
        logger.error(f"Error retrieving schemas: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@router.get('/{schema_id}', response_model=SchemaResponse)
async def get_schema_by_id(
    schema_id: int,
    current_user: dict = Depends(get_admin_user)
):
    """Get a schema by ID (admin only)"""
    logger.info(f"Admin request to get schema {schema_id}")
    
    db = create_database()
    try:
        db.connect()
        schema = db.get_schema_by_id(schema_id)
        
        if not schema:
            raise HTTPException(status_code=404, detail='Schema not found')
        
        logger.info(f"Retrieved schema: {schema['schema_name']}")
        
        # Return schema without password
        return SchemaResponse(
            id=schema['id'],
            schema_name=schema['schema_name'],
            description=schema.get('description'),
            created_at=schema['created_at'],
            updated_at=schema['updated_at']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving schema {schema_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@router.put('/{schema_id}', response_model=SchemaResponse)
async def update_schema(
    schema_id: int,
    schema_data: SchemaUpdateRequest,
    current_user: dict = Depends(get_admin_user)
):
    """Update a schema (admin only)"""
    logger.info(f"Admin request to update schema {schema_id}")
    
    db = create_database()
    try:
        db.connect()
        
        # Check if schema exists
        schema = db.get_schema_by_id(schema_id)
        if not schema:
            logger.warning(f"Schema update attempt for non-existent schema_id: {schema_id}")
            raise HTTPException(status_code=404, detail="Schema not found")
        
        # Encrypt password if provided
        encrypted_password = None
        if schema_data.password:
            encrypted_password = password_encryption.encrypt_password(schema_data.password)
        
        # Update schema
        db.update_schema(
            schema_id=schema_id,
            schema_name=schema_data.schema_name,
            encrypted_password=encrypted_password,
            description=schema_data.description
        )
        db.connection.commit()
        
        # Get updated schema
        updated_schema = db.get_schema_by_id(schema_id)
        
        logger.info(f"Schema '{updated_schema['schema_name']}' (ID: {schema_id}) updated successfully")
        
        return SchemaResponse(
            id=updated_schema['id'],
            schema_name=updated_schema['schema_name'],
            description=updated_schema.get('description'),
            created_at=updated_schema['created_at'],
            updated_at=updated_schema['updated_at']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        if "already exists" in str(e):
            logger.warning(f"Schema update failed - name already exists: {schema_data.schema_name}")
            raise HTTPException(status_code=409, detail=str(e))
        else:
            logger.error(f"Failed to update schema {schema_id}: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to update schema: {str(e)}")
    finally:
        db.close()


@router.delete('/{schema_id}')
async def delete_schema(
    schema_id: int,
    current_user: dict = Depends(get_admin_user)
):
    """Delete a schema (admin only)"""
    logger.info(f"Admin request to delete schema {schema_id}")
    
    db = create_database()
    try:
        db.connect()
        
        # Get schema for logging
        schema = db.get_schema_by_id(schema_id)
        if not schema:
            logger.warning(f"Schema deletion attempt for non-existent schema_id: {schema_id}")
            raise HTTPException(status_code=404, detail="Schema not found")
        
        schema_name = schema['schema_name']
        
        # Delete schema (will check if it's being used)
        db.delete_schema(schema_id)
        db.connection.commit()
        
        logger.info(f"Schema '{schema_name}' (ID: {schema_id}) deleted successfully")
        return {"message": f"Schema '{schema_name}' deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete schema {schema_id}: {e}")
        if "being used" in str(e):
            raise HTTPException(status_code=400, detail=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to delete schema: {str(e)}")
    finally:
        db.close()

