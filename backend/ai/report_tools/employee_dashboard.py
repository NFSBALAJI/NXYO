from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.ai.report_tools.report_tools_common import _execute_report_query

@tool
def get_employee_tiles_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Employee Dashboard Tiles Report with optional filters.
    
    This Report Shows the YTD and MTD values for KPIS such as Billable hours, Flat / Contingency Hrs, 
    Non Billable Hrs, Total Utilization, Realization, Collection, WIP, Billable Hrs Firm Contribution, 
    Collection Firm Contribution, Billed Amount, Matters Opened, Matters Closed, Production Target 
    (Billable Hours Target), Billable Amount allowing to filter by month.

    Key highlights: Shows MTD and YTD metrics for billable hours, collections, matter counts, and firm contribution percentages, calculates utilization rates and production targets, and provides detailed attorney-level performance analysis with WIP tracking. 
    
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
    
    This report shows the average activity rate billed by each practice area. 
    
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
    
    This report shows the top 5 clients in the firm based on their billed time amount.
    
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
    
    This report shows the Billed Time Amount, Collection Time Amount and Realization Rate for each month.
    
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
    
    This report shows the pending, overdue, completed tasks for each user.
    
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
