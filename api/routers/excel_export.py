"""
Excel Export router for Nyxo Backend API

Handles Excel generation and export functionality for table data in responses.
"""

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import Response
from pydantic import BaseModel

from backend.core.auth import get_current_user
from backend.logging.logging_config import get_component_logger
from .excel_generator import ExcelGenerator

logger = get_component_logger("excel_export_router")
router = APIRouter(prefix="/excel", tags=["excel_export"])


class ExcelExportRequest(BaseModel):
    answer: str


@router.post('/export')
async def export_to_excel(
    request: ExcelExportRequest,
    current_user: dict = Depends(get_current_user)
):
    """Export table data from a response to Excel"""
    logger.info(f"Excel export request for user: {current_user.get('username')}")
    logger.info(f"Request data: answer={len(request.answer)} chars")
    
    try:
        # Generate Excel
        excel_generator = ExcelGenerator()
        excel_content = excel_generator.generate_excel(request.answer)
        
        # Return Excel as response
        return Response(
            content=excel_content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": "attachment; filename=table_data.xlsx"
            }
        )
        
    except Exception as e:
        error_message = str(e)
        logger.error(f"Error generating Excel: {error_message}")
        
        # Check if it's a "no table data" error
        if "No table data found" in error_message:
            raise HTTPException(
                status_code=400, 
                detail="No table data found in the response. Please ensure the response contains markdown table data."
            )
        else:
            raise HTTPException(status_code=500, detail=f"Failed to generate Excel: {error_message}")


@router.post('/check-tables')
async def check_for_tables(
    request: ExcelExportRequest,
    current_user: dict = Depends(get_current_user)
):
    """Check if the response contains table data without generating Excel"""
    logger.info(f"Table check request for user: {current_user.get('username')}")
    
    try:
        excel_generator = ExcelGenerator()
        tables = excel_generator._extract_table_data(request.answer)
        
        return {
            "has_tables": len(tables) > 0,
            "table_count": len(tables),
            "tables": [
                {
                    "headers": table['headers'],
                    "row_count": len(table['data'])
                }
                for table in tables
            ]
        }
        
    except Exception as e:
        logger.error(f"Error checking for tables: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to check for tables: {str(e)}") 