"""
PDF Export router for Nyxo Backend API

Handles PDF generation and export functionality for chat responses.
"""

import base64
import json
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import Response
from pydantic import BaseModel

from backend.database.db_factory import create_database
from backend.core.auth import get_current_user
from backend.logging.logging_config import get_component_logger
from .pdf_generator import PDFGenerator

logger = get_component_logger("pdf_export_router")
router = APIRouter(prefix="/pdf", tags=["pdf_export"])


class PDFExportRequest(BaseModel):
    question: str
    answer: str
    chartData: Optional[dict | str] = None  # Can be dict or JSON string
    lawfirm_id: Optional[int] = None


@router.post('/export')
async def export_to_pdf(
    request: PDFExportRequest,
    current_user: dict = Depends(get_current_user)
):
    """Export a chat response to PDF"""
    logger.info(f"PDF export request for user: {current_user.get('username')}")
    logger.info(f"Request data: question={len(request.question)} chars, answer={len(request.answer)} chars, chartData type={type(request.chartData)}, lawfirm_id={request.lawfirm_id}")
    
    try:
        # Get lawfirm data if lawfirm_id is provided
        lawfirm_data = None
        if request.lawfirm_id:
            logger.info(f"Retrieving lawfirm data for ID: {request.lawfirm_id}")
            db = create_database()
            try:
                db.connect()
                lawfirm_data = db.get_lawfirm_by_id(request.lawfirm_id)
                if not lawfirm_data:
                    logger.warning(f"Lawfirm with ID {request.lawfirm_id} not found")
                else:
                    logger.info(f"Found lawfirm: {lawfirm_data.get('name')} with custom PDF design: {bool(lawfirm_data.get('pdf_design'))}")
            except Exception as e:
                logger.error(f"Error retrieving lawfirm data: {str(e)}")
            finally:
                db.close()
        else:
            logger.warning("No lawfirm_id provided in request")
        
        # Generate PDF
        pdf_generator = PDFGenerator()
        pdf_content = pdf_generator.generate_pdf(
            question=request.question,
            answer=request.answer,
            chart_data=request.chartData,  # Use chartData from request
            lawfirm_data=lawfirm_data
        )
        
        # Return PDF as response
        return Response(
            content=pdf_content,
            media_type="application/pdf",
            headers={
                "Content-Disposition": "attachment; filename=response.pdf"
            }
        )
        
    except Exception as e:
        logger.error(f"Error generating PDF: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate PDF: {str(e)}")


@router.get('/template/{lawfirm_id}')
async def get_pdf_template(
    lawfirm_id: int,
    current_user: dict = Depends(get_current_user)
):
    """Get PDF template for a specific lawfirm"""
    logger.info(f"PDF template request for lawfirm: {lawfirm_id}")
    
    try:
        db = create_database()
        try:
            db.connect()
            lawfirm = db.get_lawfirm_by_id(lawfirm_id)
            if not lawfirm:
                raise HTTPException(status_code=404, detail="Lawfirm not found")
            
            return {
                "lawfirm_id": lawfirm_id,
                "pdf_design": lawfirm.get('pdf_design'),
                "logo_path": lawfirm.get('logo_path')
            }
            
        finally:
            db.close()
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving PDF template: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve template: {str(e)}") 