"""
Lawfirm router for Nyxo Backend API

Handles admin lawfirm management functionality including create, read, update, and delete operations.
"""

import os
import shutil
from typing import List
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from fastapi.responses import FileResponse

from backend.database.db_factory import create_database
from backend.core.auth import get_admin_user
from backend.logging.logging_config import get_component_logger
from api.models import (
    LawfirmCreateRequest, 
    LawfirmUpdateRequest, 
    LawfirmResponse, 
    LawfirmListResponse
)

logger = get_component_logger("lawfirm_router")
router = APIRouter(prefix="/lawfirm", tags=["lawfirm_management"])

# Create uploads directory if it doesn't exist
UPLOADS_DIR = "uploads"
LOGOS_DIR = os.path.join(UPLOADS_DIR, "logos")
os.makedirs(LOGOS_DIR, exist_ok=True)


@router.post('', response_model=LawfirmResponse)
async def create_lawfirm(
    name: str = Form(...),
    logo: UploadFile = File(None),
    custom_rules: str = Form(None),
    memories: str = Form(None),
    pdf_design: str = Form(None),
    schema: str = Form(None),
    schema_id: int = Form(None),
    current_user: dict = Depends(get_admin_user)
):
    """Create a new lawfirm (admin only)"""
    logger.info(f"Admin lawfirm creation request for name: {name}")
    
    if not name:
        logger.warning("Lawfirm creation attempt with missing name")
        raise HTTPException(status_code=400, detail='Name is required.')
    
    # Handle logo file upload
    logo_path = None
    if logo:
        try:
            # Validate file type
            if not logo.content_type.startswith('image/'):
                raise HTTPException(status_code=400, detail='Logo must be an image file')
            
            # Generate unique filename
            file_extension = os.path.splitext(logo.filename)[1]
            filename = f"logo_{name.replace(' ', '_').lower()}{file_extension}"
            file_path = os.path.join(LOGOS_DIR, filename)
            
            # Save file
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(logo.file, buffer)
            
            logo_path = file_path
            logger.info(f"Logo saved to: {logo_path}")
            
        except Exception as e:
            logger.error(f"Error saving logo: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Error saving logo: {str(e)}")
    
    db = create_database()
    try:
        db.connect()
        
        # Get schema name from schema_id if provided
        schema_name = schema
        if schema_id:
            schema_record = db.get_schema_by_id(schema_id)
            if schema_record:
                schema_name = schema_record['schema_name']
        
        lawfirm_id = db.add_lawfirm(
            name=name,
            logo_path=logo_path,
            custom_rules=custom_rules,
            memories=memories,
            pdf_design=pdf_design,
            schema=schema_name,
            schema_id=schema_id
        )
        
        # Get the created lawfirm
        lawfirm = db.get_lawfirm_by_id(lawfirm_id)
        if not lawfirm:
            raise HTTPException(status_code=500, detail='Failed to retrieve created lawfirm')
        
        logger.info(f"Lawfirm created successfully with ID: {lawfirm_id}")
        return LawfirmResponse(**lawfirm)
        
    except Exception as e:
        logger.error(f"Error creating lawfirm: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@router.get('', response_model=LawfirmListResponse)
async def get_all_lawfirms(current_user: dict = Depends(get_admin_user)):
    """Get all lawfirms (admin only)"""
    logger.info("Admin request to get all lawfirms")
    
    db = create_database()
    try:
        db.connect()
        lawfirms = db.get_all_lawfirms()
        
        logger.info(f"Retrieved {len(lawfirms)} lawfirms")
        return LawfirmListResponse(
            lawfirms=[LawfirmResponse(**lawfirm) for lawfirm in lawfirms],
            total=len(lawfirms)
        )
        
    except Exception as e:
        logger.error(f"Error retrieving lawfirms: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@router.get('/{lawfirm_id}', response_model=LawfirmResponse)
async def get_lawfirm_by_id(
    lawfirm_id: int, 
    current_user: dict = Depends(get_admin_user)
):
    """Get a specific lawfirm by ID (admin only)"""
    logger.info(f"Admin request to get lawfirm with ID: {lawfirm_id}")
    
    db = create_database()
    try:
        db.connect()
        lawfirm = db.get_lawfirm_by_id(lawfirm_id)
        
        if not lawfirm:
            logger.warning(f"Lawfirm with ID {lawfirm_id} not found")
            raise HTTPException(status_code=404, detail='Lawfirm not found')
        
        logger.info(f"Retrieved lawfirm: {lawfirm['name']}")
        return LawfirmResponse(**lawfirm)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving lawfirm: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@router.get('/{lawfirm_id}/logo')
async def get_lawfirm_logo(
    lawfirm_id: int,
    current_user: dict = Depends(get_admin_user)
):
    """Get lawfirm logo file"""
    logger.info(f"Request to get logo for lawfirm ID: {lawfirm_id}")
    
    db = create_database()
    try:
        db.connect()
        lawfirm = db.get_lawfirm_by_id(lawfirm_id)
        
        if not lawfirm:
            raise HTTPException(status_code=404, detail='Lawfirm not found')
        
        logo_path = lawfirm.get('logo_path')
        if not logo_path or not os.path.exists(logo_path):
            raise HTTPException(status_code=404, detail='Logo not found')
        
        return FileResponse(logo_path)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving logo: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@router.put('/{lawfirm_id}', response_model=LawfirmResponse)
async def update_lawfirm(
    lawfirm_id: int,
    name: str = Form(None),
    logo: UploadFile = File(None),
    custom_rules: str = Form(None),
    memories: str = Form(None),
    pdf_design: str = Form(None),
    schema: str = Form(None),
    schema_id: int = Form(None),
    current_user: dict = Depends(get_admin_user)
):
    """Update a lawfirm by ID (admin only)"""
    logger.info(f"Admin request to update lawfirm with ID: {lawfirm_id}")
    
    db = create_database()
    try:
        db.connect()
        
        # Check if lawfirm exists
        existing_lawfirm = db.get_lawfirm_by_id(lawfirm_id)
        if not existing_lawfirm:
            raise HTTPException(status_code=404, detail='Lawfirm not found')
        
        # Handle logo file upload
        logo_path = None
        if logo:
            try:
                # Validate file type
                if not logo.content_type.startswith('image/'):
                    raise HTTPException(status_code=400, detail='Logo must be an image file')
                
                # Remove old logo if exists
                old_logo_path = existing_lawfirm.get('logo_path')
                if old_logo_path and os.path.exists(old_logo_path):
                    os.remove(old_logo_path)
                    logger.info(f"Removed old logo: {old_logo_path}")
                
                # Generate unique filename
                file_extension = os.path.splitext(logo.filename)[1]
                filename = f"logo_{lawfirm_id}_{name or existing_lawfirm['name']}{file_extension}"
                file_path = os.path.join(LOGOS_DIR, filename)
                
                # Save file
                with open(file_path, "wb") as buffer:
                    shutil.copyfileobj(logo.file, buffer)
                
                logo_path = file_path
                logger.info(f"New logo saved to: {logo_path}")
                
            except Exception as e:
                logger.error(f"Error saving logo: {str(e)}")
                raise HTTPException(status_code=500, detail=f"Error saving logo: {str(e)}")
        
        # Get schema name from schema_id if provided
        schema_name = schema
        if schema_id:
            schema_record = db.get_schema_by_id(schema_id)
            if schema_record:
                schema_name = schema_record['schema_name']
        
        # Update lawfirm
        db.update_lawfirm(
            lawfirm_id=lawfirm_id,
            name=name,
            logo_path=logo_path,
            custom_rules=custom_rules,
            memories=memories,
            pdf_design=pdf_design,
            schema=schema_name,
            schema_id=schema_id
        )
        
        # Get updated lawfirm
        updated_lawfirm = db.get_lawfirm_by_id(lawfirm_id)
        logger.info(f"Lawfirm updated successfully: {updated_lawfirm['name']}")
        return LawfirmResponse(**updated_lawfirm)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating lawfirm: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@router.delete('/{lawfirm_id}')
async def delete_lawfirm(
    lawfirm_id: int,
    current_user: dict = Depends(get_admin_user)
):
    """Delete a lawfirm by ID (admin only)"""
    logger.info(f"Admin request to delete lawfirm with ID: {lawfirm_id}")
    
    db = create_database()
    try:
        db.connect()
        
        # Check if lawfirm exists
        existing_lawfirm = db.get_lawfirm_by_id(lawfirm_id)
        if not existing_lawfirm:
            raise HTTPException(status_code=404, detail='Lawfirm not found')
        
        # Remove logo file if exists
        logo_path = existing_lawfirm.get('logo_path')
        if logo_path and os.path.exists(logo_path):
            os.remove(logo_path)
            logger.info(f"Removed logo file: {logo_path}")
        
        # Delete lawfirm from database
        db.delete_lawfirm(lawfirm_id)
        
        logger.info(f"Lawfirm deleted successfully: {existing_lawfirm['name']}")
        return {"message": "Lawfirm deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting lawfirm: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close() 