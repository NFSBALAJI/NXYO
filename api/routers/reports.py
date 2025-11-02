"""
Reports router for Nyxo Backend API

Handles report dashboard functionality including fetching dashboards,
report metadata, and executing report queries with filters.
"""

import json
import os
from typing import Dict, Any, Optional, List
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from backend.core.auth import get_current_user
from backend.logging.logging_config import get_component_logger
from backend.ai.report_tools.report_dashboard_executor import execute_report_query_pandas

logger = get_component_logger("reports_router")
router = APIRouter(prefix="/reports", tags=["reports"])

# Path to dashboard views and queries JSON file
DASHBOARD_JSON_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "json_data",
    "dashboard_views_and_queries.json"
)


def load_dashboard_json() -> Dict[str, Any]:
    """Load dashboard views and queries JSON file"""
    try:
        with open(DASHBOARD_JSON_PATH, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        logger.error(f"Dashboard JSON file not found: {DASHBOARD_JSON_PATH}")
        raise HTTPException(status_code=500, detail="Dashboard configuration file not found")
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in dashboard file: {e}")
        raise HTTPException(status_code=500, detail="Invalid dashboard configuration file")


@router.get('/dashboards')
async def get_dashboards(current_user: dict = Depends(get_current_user)):
    """
    Get all dashboards and their reports
    
    Returns:
        Dict with dashboards array containing dashboard metadata
    """
    try:
        logger.info(f"Fetching dashboards for user: {current_user.get('id')}")
        dashboard_data = load_dashboard_json()
        return dashboard_data
    except Exception as e:
        logger.error(f"Error fetching dashboards: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to fetch dashboards: {str(e)}")


@router.get('/fields/{view_name}')
async def get_report_fields(view_name: str, current_user: dict = Depends(get_current_user)):
    """
    Get available filter fields for a view
    
    Args:
        view_name: Name of the view to get fields for
        
    Returns:
        Dict with fields array
    """
    try:
        logger.info(f"Fetching fields for view: {view_name}, user: {current_user.get('id')}")
        dashboard_data = load_dashboard_json()
        
        # Find the view in all dashboards
        for dashboard in dashboard_data.get('dashboards', []):
            for report in dashboard.get('reports', []):
                if report.get('view_name') == view_name:
                    # Parse fields from comma-separated string
                    fields_str = report.get('fields', '')
                    fields = [f.strip() for f in fields_str.split(',') if f.strip()]
                    return {'fields': fields}
        
        # View not found
        logger.warning(f"View not found: {view_name}")
        raise HTTPException(status_code=404, detail=f"View '{view_name}' not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching fields for view {view_name}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to fetch fields: {str(e)}")


class ReportExecuteRequest(BaseModel):
    dashboard_name: str
    report_name: str
    filters: Optional[Dict[str, Any]] = None


class ReportExecuteResponse(BaseModel):
    data: List[Dict[str, Any]]
    total_rows: int
    columns: List[str]
    execution_time_ms: int
    totals: Dict[str, float]


@router.post('/execute', response_model=ReportExecuteResponse)
async def execute_report(
    request: ReportExecuteRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Execute a report query with optional filters
    
    Args:
        request: Report execution request with dashboard, report, and filters
        current_user: Current authenticated user
        
    Returns:
        ReportExecuteResponse with data, metadata, and execution time
    """
    try:
        user_id = current_user.get('id')
        if not user_id:
            raise HTTPException(status_code=401, detail="User ID not found")
        
        logger.info(
            f"Executing report: {request.report_name} from dashboard: {request.dashboard_name}, "
            f"user: {user_id}, filters: {request.filters}"
        )
        
        # Execute the report query using pandas executor
        result = execute_report_query_pandas(
            dashboard_name=request.dashboard_name,
            report_name=request.report_name,
            filters=request.filters or {},
            user_id=user_id
        )
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error executing report {request.report_name}: {e}",
            exc_info=True
        )
        raise HTTPException(status_code=500, detail=f"Failed to execute report: {str(e)}")
