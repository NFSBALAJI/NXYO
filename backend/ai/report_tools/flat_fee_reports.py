from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.ai.report_tools.report_tools_common import _execute_report_query

@tool
def get_flat_fee_tile_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Flat Fee Tile report with optional filters.
    
    This report provides a comprehensive overview of flat fee matters, focusing on workload, billing, profitability, and efficiency. 
    It's a high-level financial and operational snapshot used by law firms to track performance metrics related to flat fee billing.
    
    Available fields: MATTER_NAME, MATTER_ID, MATTER_STATUS, MATTER_OPEN_DATE, YEAR, MONTH, 
    MATTER_CLOSE_DATE, PRACTICE_AREA, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, 
    FLAT_FEE, HOURS, TOTAL_CHARGE, PROFITABILITY, TOTAL_FLAT_FEE_MATTERS, 
    OPEN_FLAT_FEE_MATTERS, CLOSE_FLAT_FEE_MATTERS, TURNAROUND_DAYS
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "YEAR", "op": "=", "value": 2024},
            {"field": "PRACTICE_AREA", "op": "=", "value": "Corporate Law"}
        ]
    }
    """
    return _execute_report_query("Flat Fee Tile", filters, state)

@tool
def get_flat_fee_allocation_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Flat Fee Allocation report with optional filters.
    
    This report shows the flat fee allocation for each attorney based on the non-billable hours worked by them (where the rate is 0).
    
    Available fields: MATTER_ID, MATTER_NUMBER, ATTORNEY_NAME, MATTER_OPEN_DATE, 
    MATTER_STATUS, MATTER_BILLING_METHOD, RESPONSIBLE_ATTORNEY, PRACTICE_AREA, 
    ORIGINATING_ATTORNEY, NON_BILLABLE_HRS, NON_BILLABLE_AMT, FLAT_FEE, TOTAL_HRS, 
    TOTAL_NONBILLABLE_AMT, HOURS_PEC, FLAT_FEE_ALLOCATION1, NON_BILL_AMT_PEC, 
    FLAT_FEE_ALLOCATION2, COLLECTION_TIME_AMT, BILLED_TIME_AMT, PROJECT_MANAGER
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "ATTORNEY_NAME", "op": "=", "value": "John Smith"},
            {"field": "MATTER_STATUS", "op": "=", "value": "Open"}
        ]
    }
    """
    return _execute_report_query("Flat Fee Allocation", filters, state)

@tool
def get_flat_fee_profitability_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Flat Fee Profitability report with optional filters.
    
    This report shows the profitability amount based on the non-billable hours worked by the attorney(where the rate is 0). This report contains the data for only those Matters whose Matter billing method is "flat".
    
    Available fields: MATTER_NAME, MATTER_ID, MATTER_STATUS, MATTER_OPEN_DATE, 
    PRACTICE_AREA, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, MATTER_CLOSE_DATE, 
    FLAT_FEE, HOURS, TOTAL_CHARGE, PROFITABILITY, PROJECT_MANAGER
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "PRACTICE_AREA", "op": "=", "value": "Corporate Law"},
            {"field": "PROFITABILITY", "op": ">", "value": 0}
        ]
    }
    """
    return _execute_report_query("Flat Fee Profitability", filters, state)

@tool
def get_percentage_allocation_of_flat_fees_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Percentage Allocation of Flat Fees report with optional filters.
    
    This report will show you the allocation across in each Matter stage only for flat fee matters.
    
    Available fields: MATTER_ID, STAGE_NAME, MATTER_NUMBER, ATTORNEY_NAME, 
    MATTER_OPEN_DATE, MATTER_STATUS, MATTER_BILLING_METHOD, RESPONSIBLE_ATTORNEY, 
    PRACTICE_AREA, ORIGINATING_ATTORNEY, FLAT_FEE
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "STAGE_NAME", "op": "=", "value": "Discovery"},
            {"field": "PRACTICE_AREA", "op": "=", "value": "Personal Injury"}
        ]
    }
    """
    return _execute_report_query("Percentage Allocation of Flat Fees", filters, state)

@tool
def get_flat_fee_profitability_across_matter_types_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Flat Fee Profitability across different Matter types report with optional filters.
    
    This report shows the profitability amount based on the non-billable hours (where the rate is 0) across practice area.
    
    Available fields: MATTER_NAME, MATTER_ID, MATTER_STATUS, MATTER_OPEN_DATE, 
    PRACTICE_AREA, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, MATTER_CLOSE_DATE, 
    FLAT_FEE, HOURS, TOTAL_CHARGE, PROFITABILITY, PROJECT_MANAGER
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "PRACTICE_AREA", "op": "=", "value": "Family Law"},
            {"field": "PROFITABILITY", "op": ">", "value": 1000}
        ]
    }
    """
    return _execute_report_query("Flat Fee Profitability across different Matter types", filters, state)

@tool
def get_number_of_flat_fee_matters_closed_per_month_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Number of Flat Fee Matters Closed Per Month report with optional filters.
    
    This report shows the count of closed flat fee Matters for each month.
    
    Available fields: MATTER_ID, DATES, MONTH, YEAR, OPEN_DATE, CLOSE_DATE, 
    MATTER_NUMBER, DESCRIPTION, STATUS, BILLING_METHOD, CLIENT_NAME, 
    RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, PRACTICE_AREA, CLOSED_MATTERS
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "YEAR", "op": "=", "value": 2024},
            {"field": "MONTH", "op": "=", "value": "December"}
        ]
    }
    """
    return _execute_report_query("Number of Flat Fee Matters Closed Per Month", filters, state)

@tool
def get_matter_type_analysis_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Matter Type Analysis report with optional filters.
    
    This Report is the one which gives the analysis to each Matter type by considering the closed flat fee Matters.
    
    Available fields: MATTER_NUMBER, MATTER_OPEN_DATE, MATTER_CLOSE_DATE, 
    PRACTICE_AREA, MATTER_BILLING_METHOD, MATTER_STATUS, RESPONSIBLE_ATTORNEY, 
    ORIGINATING_ATTORNEY, OPEN_FLAT_FEE_MATTERS, CLOSE_FLAT_FEE_MATTERS, 
    HOURS, FLAT_FEE
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "PRACTICE_AREA", "op": "=", "value": "Corporate Law"},
            {"field": "MATTER_STATUS", "op": "=", "value": "Closed"}
        ]
    }
    """
    return _execute_report_query("Matter Type Analysis", filters, state)

@tool
def get_matter_at_risk_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Matter At Risk report with optional filters.
    
    This report highlights client matters that may pose a financial risk based on the comparison between the agreed flat fee and the actual worked fees. It is used to monitor profitability and efficiency by identifying matters where more time (and cost) was invested than the revenue earned, helping legal teams proactively manage underperforming cases.
    
    Available fields: MATTER_NUMBER, DESCRIPTION, MATTER_STATUS, OPEN_DATE, CLOSE_DATE, 
    PRACTICE_AREA, ORIGINATING_ATTORNEY, RESPONSIBLE_ATTORNEY, FLAT_FEE, 
    ACTUAL_WORKED_FEE, FEE_THRESHOLD, OVER_UNDER, STAGE_NAME, PERCENT_COMPLETE, RISK
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "RISK", "op": "=", "value": "HIGH"},
            {"field": "OVER_UNDER", "op": "<", "value": 0}
        ]
    }
    """
    return _execute_report_query("Matter At Risk", filters, state)
