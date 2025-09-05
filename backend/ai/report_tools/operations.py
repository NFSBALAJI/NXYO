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
def get_firm_overview_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Firm Overview report with optional filters.
    
    This view shows an annual summary of your firm's matters and financial activity. 
    It highlights how much was billed, collected, and remains in progress, along with credits issued.
    
    Available fields: YEAR, MONTH, TOTAL_MATTERS, BILLED_TIME_AMOUNT, BILLED_EXPENSE_AMOUNT, 
    COLLECTION_TIME_AMOUNT, COLLECTION_EXPENSE_AMOUNT, WIP, BILLED_AMOUNT, COLLECTED_AMOUNT, CREDITS_ISSUED
    MONTH format is like "07 July","08 August".
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "YEAR", "op": "=", "value": 2024},
            {"field": "MONTH", "op": "=", "value": "07 July"}
        ]
    }
    """
    return _execute_report_query("Firm Overview", filters, state)

@tool
def get_billed_vs_collected_by_user(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Billed vs Collection by User report with optional filters.
    
    This view provides a detailed breakdown of matters, invoices, and related financial activity
    by attorney/user with detailed breakdown.
    
    Available fields: DATES, YEAR, MONTH, TYPE, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, 
    ATTORNEY_NAME, CUSTOMER_NAME, MATTER_ID, MATTER_NUMBER, MATTER_STATUS, PRACTICE_AREA, 
    ENTRY_CATEGORY, INVOICE_NUMBER, INVOICE_DATE, TRANSACTION_DATE, QUANTITY, TOTAL, 
    BILLED_TIME_HRS, BILLED_EXPENSE_HRS, BILLED_TIME_AMOUNT, BILLED_EXPENSE_AMOUNT, 
    COLLECTION_TIME_AMOUNT, COLLECTION_EXPENSE_AMOUNT, CREDITS_ISSUED
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {"field": "ATTORNEY_NAME", "op": "LIKE", "value": "%Smith%"}
    """
    return _execute_report_query("Billed vs Collection by User", filters, state)

@tool
def get_attorney_utilization_rate_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Attorney Utilization Rate report with optional filters.
    
    This view tracks attorney time across different periods and provides insights into 
    total working hours, billable vs. non-billable hours, and utilization percentages.
    
    Available fields: CUST_DATE, YEAR, MNT, QUARTER, PERIOD, WEEK, ISO_WEEK, DAY_NAME, 
    WORKING_HOURS, NONBILLABLE_HOURS, BILLABLE_HOURS, ATTORNEY_ID, ATTORNEY_NAME, 
    WEEK_COUNT, WEEKLY_HOURS, ACTIVITY_COUNT, BILLABLE_HRS, NON_BILLABLE_HRS, 
    BILLABLE_PER, NON_BILLABLE_PER, SOURCE
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {"field": "ATTORNEY_NAME", "op": "=", "value": "John Smith"}
    """
    return _execute_report_query("Attorney Utilization Rate", filters, state)

@tool
def get_monthly_revenue_performance_by_practice_area(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Monthly Revenue Performance by Practice Area report with optional filters.
    
    This monthly report compares matters by billing and collection activity, showing billed amounts, 
    collections, credits used, and hours with insights by practice area and attorney.
    
    Available fields: DATES, YEAR, MONTH, TYPE, MATTER_STATUS, PRACTICE_AREA, 
    RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, ATTORNEY_NAME, CUSTOMER_NAME, 
    MATTER_ID, BILLING_METHOD, MATTER_NUMBER, INVOICE_NUMBER, TOTAL, BILLED_AMOUNT, 
    COLLECTION_AMOUNT, CREDITS_USED, BILLED_ORIGINATOR, ROUND_QTY_HRS
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {"field": "PRACTICE_AREA", "op": "=", "value": "Corporate Law"}
    """
    return _execute_report_query("Monthly Revenue Performance by Practice Area", filters, state)

@tool
def get_wip_matters_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the WIP Matters report with optional filters.
    
    This view captures detailed Work-in-Progress (WIP) information at the matter and activity level,
    providing visibility into unbilled and draft work.
    
    Available fields: ACTIVITY_YEAR, ACTIVITY_MONTH, MATTER_ID, MATTER_NUMBER, 
    MATTER_DESCRIPTION, MATTER_STATUS, MATTER_OPEN_DATE, MATTER_CLOSE_DATE, 
    ACTIVITY_DATE, DESCRIPTION, CUSTOMER_NAME, ROUND_QTY_HRS, RATE, FLAT_RATE, 
    TYPE, TOTAL, STATE, ATTORNEY_ID, ATTORNEY_NAME, ENTRY_CATEGORY, ENTRY_TYPE, 
    PRACTICE_AREA, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {"field": "TYPE", "op": "=", "value": "UNBILLED"}
    """
    return _execute_report_query("WIP Matters", filters, state)

@tool
def get_avg_case_value_by_practice_area(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Average Case Value by Practice Area report with optional filters.
    
    This view provides matter-level details used to calculate the average case value,
    helping measure financial performance across practice areas.
    
    Available fields: MATTER_ID, MATTER_NUMBER, ORIGINATING_ATTORNEY, MATTER_OPEN_DATE, 
    MATTER_CLOSE_DATE, PRACTICE_AREA, COLLECTION_TIME_AMOUNT, CASE_OPEN_MNT, CASE_CNT
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {"field": "PRACTICE_AREA", "op": "=", "value": "Corporate Law"}
    """
    return _execute_report_query("Average Case Value by Practice Area", filters, state)

@tool
def get_rolling_avg_total_monthly_expenses_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Rolling Average Total Monthly Expenses report with optional filters.
    
    This view tracks monthly expense billing trends with rolling averages,
    helping identify spending patterns and monitor fluctuations over time.
    
    Available fields: MONTH, YEAR, TOTAL_BILLED_EXPENSE_AMOUNT, ROLLING_AVG_EXPENSE_AMOUNT
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {"field": "YEAR", "op": "=", "value": 2024}
    """
    return _execute_report_query("Rolling Average Total Monthly Expenses", filters, state)

@tool
def get_employee_head_count_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Employee Headcount Report with optional filters.
    
    This view provides monthly headcount and role-based staffing details for attorneys 
    and support staff, helping track workforce composition and staffing trends.
    
    Available fields: YEAR, MONTH, ATTORNEY_NAME, ATTORNEY_ID, ENABLED, 
    ATTORNEY_HEADCOUNT, PARALEGAL_HEADCOUNT, OPERATION_HEADCOUNT, TOTAL_HEADCOUNT, JOB_TITLE
    job_title is Associate aka Attorney,Partner,Other,Paralegal
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {"field": "YEAR", "op": "=", "value": "2024"}
    """
    return _execute_report_query("Employee Headcount Report", filters, state)