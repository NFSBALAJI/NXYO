from typing import Optional
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.logging.logging_config import get_component_logger
from backend.user_management.user_connection_pool import get_user_pooled_oracle
from backend.ai.report_tools.filter_utils import create_query_executor
from backend.ai.report_tools.dashboard_reports_catalog import DashboardReportsCatalog
import re
from typing import Set

# Load dashboard reports catalog (JSON-backed)
reports_catalog = DashboardReportsCatalog()

def _parse_fields_to_set(fields_str: str) -> Set[str]:
    """Parse comma/newline separated fields string into a set of field names."""
    tokens = re.split(r"[\n,]+", fields_str or "")
    fields: Set[str] = set()
    for token in tokens:
        t = token.strip().upper()
        if not t:
            continue
        # keep only likely column-like tokens (A-Z, 0-9, _)
        if re.match(r"^[A-Z0-9_]+$", t):
            fields.add(t)
    return fields

def _get_available_fields_for_report(report_name: str) -> Set[str]:
    """Get available fields for a report from the catalog."""
    try:
        raw_fields = reports_catalog.get_available_fields_by_report_name(report_name)
        return _parse_fields_to_set(raw_fields) if raw_fields else set()
    except Exception:
        return set()

def _get_default_query_for_report(report_name: str) -> str:
    """Get default query for a report from the catalog."""
    try:
        view_name = reports_catalog.get_view_name_by_report_name(report_name)
        return reports_catalog.get_report_query_by_view_name(view_name) or ''
    except Exception:
        return ''

# Create the generic query executor
query_executor = create_query_executor()

def _execute_report_query(report_name: str, filters: str, state: Annotated[dict, InjectedState]):
    """
    Generic helper function to execute any report query with filters.
    
    Args:
        report_name: Name of the report as defined in the catalog
        filters: JSON filter string
        state: Injected state containing user context
        
    Returns:
        Query results or error message
    """
    logger = get_component_logger(f"execute_report_{report_name.lower().replace(' ', '_')}")
    
    if not state:
        logger.error("No state provided")
        return "Error: No state provided"
    
    user_id = state.get('user_id')
    thread_id = state.get('thread_id')
    schema = getattr(state, 'schema', None)
    
    if not user_id:
        logger.error("user_id not found in state")
        return "Error: user_id not found in state"
    
    logger = get_component_logger(f"execute_report_{report_name.lower().replace(' ', '_')}", 
                                 thread_id=thread_id, user_id=user_id)
    
    # Get connection
    connection = get_user_pooled_oracle(user_id)
    
    # Get report details from catalog
    default_query = _get_default_query_for_report(report_name)
    available_fields = _get_available_fields_for_report(report_name)
    view_name = reports_catalog.get_view_name_by_report_name(report_name)
    
    if not default_query:
        logger.error(f"No default query found for report: {report_name}")
        return f"Error: No default query found for report: {report_name}"
    
    # Execute the query with filters
    try:
        result = query_executor(
            filters=filters,
            connection=connection,
            logger=logger,
            schema=schema,
            query=default_query,
            allowed_fields=available_fields,
            override_view_name=view_name
        )
        
        if isinstance(result, list):
            logger.info(f"Report {report_name} returned {result}")
        return result
        
    except Exception as e:
        logger.error(f"Report {report_name} query failed: {e}")
        return f"Error executing {report_name}: {e}"

@tool
def get_employee_tiles_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Employee Dashboard Tiles Report with optional filters.
    
    This view gives the YTD and MTD values for KPIs such as Billable hours, Flat/Contingency Hrs, 
    Non Billable Hrs, Total Utilization, Realization, Collection, WIP, Billable Hrs Firm Contribution, 
    Collection Firm Contribution, Billed Amount, Matters Opened, Matters Closed, Production Target 
    (Billable Hours Target), Billable Amount allowing to filter by month.
    
    Available fields: YEAR, MONTH, ATTORNEY_NAME, MTD_BILLABLE_HOURS, YTD_BILLABLE_HOURS, 
    MTD_BILLABLE_AMOUNT, YTD_BILLABLE_AMOUNT, MTD_FLAT_CONTIN_HRS, YTD_FLAT_CONTIN_HRS, 
    MTD_NON_BILLABLE_HOURS, YTD_NON_BILLABLE_HOURS, MTD_COLL_TIME, YTD_COLL_TIME, MTD_COLL_EXPENSE, 
    YTD_COLL_EXPENSE, MTD_BILLED_TIME_HRS, YTD_BILLED_TIME_HRS, MTD_BIILED_TIME, YTD_BIILED_TIME, 
    MTD_BILLED_EXPENSE, YTD_BILLED_EXPENSE, WIP, MTD_OPEN_MATTERS, YTD_OPEN_MATTERS, 
    MTD_CLOSE_MATTERS, YTD_CLOSE_MATTERS, PRODUCTION_MTD_TARGET, PRODUCTION_YTD_TARGET, 
    MTD_ATTORNEY_COLLECTION, MTD_FIRM_COLLECTION, MTD_FIRM_COLL_CONT, YTD_ATTORNEY_COLLECTION, 
    YTD_FIRM_COLLECTION, YTD_FIRM_COLL_CONT, MTD_ATTORNEY_BILLABLE_HOURS, MTD_FIRM_BILLABLE_HOURS, 
    MTD_FIRM_CONT, YTD_ATTORNEY_BILLABLE_HOURS, YTD_FIRM_BILLABLE_HOURS, YTD_FIRM_CONT
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "ATTORNEY_NAME", "op": "=", "value": "John Smith"},
            {"field": "MONTH", "op": "=", "value": "01 January"}
        ]
    }
    """
    return _execute_report_query("Tiles Report", filters, state)

@tool
def get_average_rate_by_practice_area_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Average Rate by Practice Area report with optional filters.
    
    This view gives the Average Rate for each Practice Area and contains Billed Time amount, 
    Billed Time Hours where Average Rate is calculated as (Billed Time Amount/Billed Time Hours).
    
    Available fields: INVOICE_DATE, YEAR, MONTH, MATTER_NUMBER, MATTER_STATUS, RESPONSIBLE_ATTORNEY, 
    ORIGINATING_ATTORNEY, ENTRY_CATEGORY, CUSTOMER_NAME, ATTORNEY_NAME, INVOICE_NUMBER, 
    PRACTICE_AREA, BILLED_TIME_HRS, BILLED_TIME_AMOUNT
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "PRACTICE_AREA", "op": "=", "value": "Corporate Law"},
            {"field": "YEAR", "op": "=", "value": 2024}
        ]
    }
    """
    return _execute_report_query("Average Rate by Practice Area", filters, state)

@tool
def get_top_5_billed_clients_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Top 5 Billed Clients report with optional filters.
    
    This view compares matters by billing and collection activity. It shows billed amounts, 
    collections, credits used, and hours, along with insights by matter status, billing method, 
    practice area, and attorney (responsible and originating).
    
    Available fields: DATES, YEAR, MONTH, TYPE, MATTER_STATUS, PRACTICE_AREA, RESPONSIBLE_ATTORNEY, 
    ORIGINATING_ATTORNEY, ATTORNEY_NAME, CUSTOMER_NAME, MATTER_ID, BILLING_METHOD, MATTER_NUMBER, 
    INVOICE_NUMBER, TOTAL, BILLED_AMOUNT, COLLECTION_AMOUNT, CREDITS_USED, BILLED_ORIGINATOR, 
    ROUND_QTY_HRS
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "CUSTOMER_NAME", "op": "LIKE", "value": "%Company%"},
            {"field": "YEAR", "op": "=", "value": 2024}
        ]
    }
    """
    return _execute_report_query("Top 5 Billed Clients", filters, state)

@tool
def get_monthly_revenue_performance_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Monthly Revenue Performance report with optional filters.
    
    This view compares matters by billing and collection activity. It shows billed amounts, 
    collections, credits used, and hours, along with insights by matter status, billing method, 
    practice area, and attorney (responsible and originating).
    
    Available fields: Same as Top 5 Billed Clients - DATES, YEAR, MONTH, TYPE, MATTER_STATUS, 
    PRACTICE_AREA, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, ATTORNEY_NAME, CUSTOMER_NAME, 
    MATTER_ID, BILLING_METHOD, MATTER_NUMBER, INVOICE_NUMBER, TOTAL, BILLED_AMOUNT, 
    COLLECTION_AMOUNT, CREDITS_USED, BILLED_ORIGINATOR, ROUND_QTY_HRS
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "MONTH", "op": "=", "value": "01 January"},
            {"field": "PRACTICE_AREA", "op": "=", "value": "Corporate Law"}
        ]
    }
    """
    return _execute_report_query("Monthly Revenue Performance", filters, state)

@tool
def get_employee_task_tracker_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Employee Task Tracker report with optional filters.
    
    This view provides detailed information of tasks for each user. It shows how many tasks 
    are pending, overdue and completed based on the task status.
    
    Available fields: TASK_ID, TASK_NAME, TASK_STATUS, TASK_DESCRIPTION, TASK_PRIORITY, 
    TIME_ESTIMATED, TASK_MATTER_ID, MATTER_NUMBER, MATTER_STATUS, BILLING_METHOD, TASK_USER_ID, 
    TASK_USER, JOB_TITLE_NAME, DUE_DATE, COMPLETED_DATE, CREATED_DATE, UPDATED_DATE, YEAR, 
    TASK_COMPLETED, TASK_PENDING, TASK_OVERDUE, STATUS, TOTAL_TASK
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "TASK_USER", "op": "=", "value": "John Smith"},
            {"field": "TASK_STATUS", "op": "=", "value": "PENDING"}
        ]
    }
    """
    return _execute_report_query("Employee Task Tracker", filters, state)
