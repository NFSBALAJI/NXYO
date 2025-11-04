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
from backend.ai.report_tools.chart_type_recommender import recommend_chart_type
from backend.ai.report_tools.ai_summary_generator import generate_ai_summary

logger = get_component_logger("reports_router")
router = APIRouter(prefix="/reports", tags=["reports"])

# Path to dashboard views and queries JSON file
DASHBOARD_JSON_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "json_data",
    "dashboard_views_and_queries.json"
)

# Path to column aliases JSON file
COLUMN_ALIASES_JSON_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "json_data",
    "report_column_aliases.json"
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


def load_column_aliases_json() -> Dict[str, Any]:
    """Load column aliases JSON file"""
    try:
        with open(COLUMN_ALIASES_JSON_PATH, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        logger.warning(f"Column aliases JSON file not found: {COLUMN_ALIASES_JSON_PATH}")
        return {}
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in column aliases file: {e}")
        return {}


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


@router.get('/column-aliases/{dashboard_name}/{report_name}')
async def get_column_aliases(
    dashboard_name: str,
    report_name: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get column aliases for a report
    
    Args:
        dashboard_name: Name of the dashboard
        report_name: Name of the report
        
    Returns:
        Dict mapping column names to aliases
    """
    try:
        logger.info(f"Fetching column aliases for {dashboard_name}/{report_name}, user: {current_user.get('id')}")
        aliases_data = load_column_aliases_json()
        
        dashboard_aliases = aliases_data.get(dashboard_name, {})
        report_aliases = dashboard_aliases.get(report_name, {})
        
        return {'aliases': report_aliases}
    except Exception as e:
        logger.error(f"Error fetching column aliases: {e}", exc_info=True)
        return {'aliases': {}}


class ReportExecuteRequest(BaseModel):
    dashboard_name: str
    report_name: str
    filters: Optional[Dict[str, Any]] = None
    limit: Optional[int] = None
    offset: Optional[int] = None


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
            user_id=user_id,
            limit=request.limit,
            offset=request.offset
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


class ChartTypeRecommendationRequest(BaseModel):
    dashboard_name: str
    report_name: str
    report_data: List[Dict[str, Any]]
    selected_filters: Optional[Dict[str, Any]] = None


class ChartTypeRecommendationResponse(BaseModel):
    chart_type: str


@router.post('/chart-type', response_model=ChartTypeRecommendationResponse)
async def recommend_chart_type_endpoint(
    request: ChartTypeRecommendationRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Recommend chart type for a report based on description, filters, and data
    
    Args:
        request: Chart recommendation request with report details and data
        current_user: Current authenticated user
        
    Returns:
        ChartTypeRecommendationResponse with recommended chart type
    """
    try:
        user_id = current_user.get('id')
        if not user_id:
            raise HTTPException(status_code=401, detail="User ID not found")
        
        logger.info(
            f"Recommending chart type for report: {request.report_name} "
            f"from dashboard: {request.dashboard_name}, user: {user_id}"
        )
        
        # Get report description from dashboard JSON
        dashboard_data = load_dashboard_json()
        report_description = ""
        
        for dashboard in dashboard_data.get('dashboards', []):
            if dashboard.get('name') == request.dashboard_name:
                for report in dashboard.get('reports', []):
                    if report.get('name') == request.report_name:
                        report_description = report.get('report_descriptions', '')
                        break
                if report_description:
                    break
        
        # Recommend chart type
        chart_type = recommend_chart_type(
            report_description=report_description,
            report_data=request.report_data,
            selected_filters=request.selected_filters
        )
        
        return ChartTypeRecommendationResponse(chart_type=chart_type)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error recommending chart type for report {request.report_name}: {e}",
            exc_info=True
        )
        raise HTTPException(status_code=500, detail=f"Failed to recommend chart type: {str(e)}")


class AISummaryRequest(BaseModel):
    dashboard_name: str
    report_name: str
    report_data: List[Dict[str, Any]]
    selected_filters: Optional[Dict[str, Any]] = None
    has_all_data: bool = False


class AISummaryResponse(BaseModel):
    summary: str


@router.post('/ai-summary', response_model=AISummaryResponse)
async def generate_ai_summary_endpoint(
    request: AISummaryRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Generate AI summary for a report based on description, filters, and data
    
    Args:
        request: AI summary request with report details and data
        current_user: Current authenticated user
        
    Returns:
        AISummaryResponse with generated summary text
    """
    try:
        user_id = current_user.get('id')
        if not user_id:
            raise HTTPException(status_code=401, detail="User ID not found")
        
        logger.info(
            f"Generating AI summary for report: {request.report_name} "
            f"from dashboard: {request.dashboard_name}, user: {user_id}, "
            f"has_all_data: {request.has_all_data}"
        )
        
        # Get report description from dashboard JSON
        dashboard_data = load_dashboard_json()
        report_description = ""
        
        for dashboard in dashboard_data.get('dashboards', []):
            if dashboard.get('name') == request.dashboard_name:
                for report in dashboard.get('reports', []):
                    if report.get('name') == request.report_name:
                        report_description = report.get('report_descriptions', '')
                        break
                if report_description:
                    break
        
        # Generate AI summary
        summary = generate_ai_summary(
            report_description=report_description,
            report_data=request.report_data,
            selected_filters=request.selected_filters,
            has_all_data=request.has_all_data
        )
        
        return AISummaryResponse(summary=summary)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error generating AI summary for report {request.report_name}: {e}",
            exc_info=True
        )
        raise HTTPException(status_code=500, detail=f"Failed to generate AI summary: {str(e)}")
