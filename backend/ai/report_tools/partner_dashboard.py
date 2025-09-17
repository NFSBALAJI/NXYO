from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.ai.report_tools.report_tools_common import _execute_report_query

@tool
def get_partner_dashboard_kpi_tiles_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Partner Dashboard KPI Tiles Report with optional filters.
    This report is for partners only does not give firm-wide view.
    This Report Shows the YTD and MTD values for KPIs such as Billable hours, Invoice Amount, 
    Flat / Contingency Hrs, Collection, Non Billable Hrs, Total Utilization, Realization, 
    credit issued, Draw (This is based on Client what info they want. But it could be trust applied), 
    invoice hours, Write off, origination credit (This could vary per client so we have put it as 0.) 
    allowing to filter by month.
    
    Available fields: YEAR, MONTH, MONTH2, ATTORNEY_NAME, ATTORNEY_ID, MTD_BILLABLE_HOURS_TARGET, 
    YTD_BILLABLE_HOURS_TARGET, MTD_BILLABLE_HOURS, YTD_BILLABLE_HOURS, MTD_FLAT_CONTIN_HRS, 
    YTD_FLAT_CONTIN_HRS, MTD_NON_BILLABLE_HOURS, YTD_NON_BILLABLE_HOURS, MTD_INVOICE_HOURS, 
    YTD_INVOICE_HOURS, MTD_INVOICE_AMOUNT, YTD_INVOICE_AMOUNT, MTD_BILLABLE_AMOUNT, 
    YTD_BILLABLE_AMOUNT, MTD_WRITE_OFF, YTD_WRITE_OFF, MTD_COLLECTION, YTD_COLLECTION, 
    MTD_CREDITS, YTD_CREDITS, MTD_DRAW, YTD_DRAW, MTD_ORIGINATION_CREDIT, YTD_ORIGINATION_CREDIT
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "ATTORNEY_NAME", "op": "=", "value": "John Smith"},
            {"field": "MONTH", "op": "=", "value": "01 January"}
        ]
    }
    """
    return _execute_report_query("Partner Dashboard KPI Tiles Report", filters, state)

@tool
def get_opened_pending_closed_matters_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Opened, Pending and Closed Matters report with optional filters.
    
    Shows the number of matters based on the opened, closed and pending date for partners only.
    So this report is filtered for partners only. does not give firm-wide view.
    Here opened, closed and pending matters are per month but not filtered by year.
    
    Available fields: MATTER_ID, DATES, MONTH, YEAR, OPEN_DATE, CLOSE_DATE, MATTER_NUMBER, 
    DESCRIPTION, STATUS, BILLING_METHOD, CLIENT_NAME, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, 
    PRACTICE_AREA, OPENED_MATTERS, CLOSED_MATTERS, PENDING_MATTERS, INITIALS, NAME, ENABLED
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "MONTH", "op": "=", "value": "January"},
            {"field": "STATUS", "op": "=", "value": "OPEN"}
        ]
    }
    """
    return _execute_report_query("Opened, Pending and Closed Matters", filters, state)

@tool
def get_avg_rate_by_practice_area_partner_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Avg. Rate by Practice Area report with optional filters.
    This report is for partners only does not give firm-wide view.
    This metric shows the average hourly rate charged per practice area, calculated by dividing 
    the billed amount by the billed hours, excluding any expenses. It helps evaluate pricing 
    consistency and profitability across different legal services.
    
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
    return _execute_report_query("Avg. Rate by Practice Area", filters, state)

@tool
def get_revenue_by_top_clients_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Revenue by Top Clients report with optional filters.
    This report is for partners only does not give firm-wide view.    
    Revenue by Top Clients highlights the clients with the highest billed time amounts, showing 
    who contributes the most to the firm's revenue. This helps identify key clients and prioritize 
    relationship management and service quality.
    
    Available fields: DATES, YEAR, MONTH, TYPE, MATTER_STATUS, PRACTICE_AREA, RESPONSIBLE_ATTORNEY, 
    ORIGINATING_ATTORNEY, ATTORNEY_NAME, CUSTOMER_NAME, MATTER_ID, BILLING_METHOD, MATTER_NUMBER, 
    INVOICE_NUMBER, TOTAL, BILLED_AMOUNT, COLLECTION_AMOUNT, CREDITS_USED, BILLED_ORIGINATOR, 
    ROUND_QTY_HRS
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "CUSTOMER_NAME", "op": "LIKE", "value": "%Corp%"},
            {"field": "YEAR", "op": "=", "value": 2024}
        ]
    }
    """
    return _execute_report_query("Revenue by Top Clients", filters, state)

@tool
def get_employee_hours_matters_originated_by_partner_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Employee and Hours on Matters Originated by Partner report with optional filters.
    This report is for partners only does not give firm-wide view.
    This will show the hours on matters originated by the partner.
    
    Available fields: DATE_RANGE, YEAR, MONTH, MATTER_NUMBER, MATTER_DESCRIPTION, RESPONSIBLE_ATTORNEY, 
    MATTER_BILLING_METHOD, CUSTOMER_NAME, STATUS, PRACTICE_AREA, TYPE, ORIGINATING_ATTORNEY, 
    ROUND_QTY_HRS, RATE, DESCRIPTION, ENTRY_CATEGORY, ATTORNEY_NAME, BILLED_HOURS, FLAT_CONTIN_HRS, 
    NON_BILLABLE_HOURS, WIP_HOURS, INITIALS
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "ORIGINATING_ATTORNEY", "op": "=", "value": "John Smith"},
            {"field": "ATTORNEY_NAME", "op": "=", "value": "Jane Doe"}
        ]
    }
    """
    return _execute_report_query("Employee and Hours on Matters Originated by Partner", filters, state)

@tool
def get_partner_accounts_receivable_aging_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Account Receivable Aging report with optional filters.
    This report is for partners only does not give firm-wide view.
    The amount which is not paid yet shown in different buckets based on the dues date.
    
    Available fields: MATTER_ID, CUSTOMER_NAME, PRACTICE_AREA, MATTER_NAME, ORIGINATING_ATTORNEY, 
    RESPONSIBLE_ATTORNEY, INVOICE_NUMBER, INVOICE_DATE, INVOICE_TOTAL, INVOICE_MATTER_TOTAL, 
    TAX_AMOUNT, DUE_DATE, INVOICE_PAID, INVOICE_MATTER_PAID, CREDITS_ISSUED, DUE_AMOUNT, DUE_DAYS, 
    TOTAL_DUE, DAYSCURRENT, DAYS1_30, DAYS31_60, DAYS61_90, DAYS91PLUS, BUCKET
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "CUSTOMER_NAME", "op": "LIKE", "value": "%Company%"},
            {"field": "BUCKET", "op": "=", "value": "91+ Days"}
        ]
    }
    """
    return _execute_report_query("Account Receivable Aging", filters, state)
