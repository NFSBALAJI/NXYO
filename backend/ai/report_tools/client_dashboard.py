from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.ai.report_tools.report_tools_common import _execute_report_query

@tool
def get_client_overview_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Client Overview report with optional filters.
    
    The Client Overview tile report shows the overall number of open and closed matters, 
    along with total billed amount, WIP amount, collected amount, credit amount, 
    accounts receivable, and realization rate across all clients.
    highlights: Shows open vs closed matter counts, tracks billed amounts versus actual 
    collections, monitors work-in-progress and outstanding receivables, and 
    provides firm-wide client profitability analysis. this report has aggregated data for all clients.
    Business value: Enables strategic client relationship management, 
    identifies collection efficiency gaps, and supports revenue forecasting for annual business reviews.
    
    Available fields: YEAR, CLIENT_NAME, OPEN_MATTER, CLOSED_MATTER, BILLED_TIME_AMOUNT, 
    BILLED_EXPENSE_AMOUNT, BILLED_AMOUNT, COLLECTION_TIME_AMOUNT, COLLECTION_EXPENSE_AMOUNT, 
    COLLECTION_AMOUNT, CREDITS_ISSUED, WIP_AMOUNT, DUE_AMOUNT
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "YEAR", "op": "=", "value": 2024},
            {"field": "CLIENT_NAME", "op": "LIKE", "value": "%Corp%"}
        ]
    }
    """
    return _execute_report_query("Client Overview", filters, state)

@tool
def get_billed_and_collection_by_matters_client_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Billed & Collection by Matters report with optional filters.
    
    Billed & Collection by Matters displays the billed and collected details for each matter, 
    helping you track financial performance at the matter level. Billing is calculated based 
    on the invoice date, while collections are tracked using the payment date. This metric 
    helps identify which matters are generating and recovering revenue effectively.
    
    Available fields: DATES, YEAR, MONTH, TYPE, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, 
    ATTORNEY_NAME, CUSTOMER_NAME, MATTER_ID, MATTER_NUMBER, MATTER_STATUS, PRACTICE_AREA, 
    ENTRY_CATEGORY, INVOICE_NUMBER, INVOICE_DATE, TRANSACTION_DATE, QUANTITY, TOTAL, 
    BILLED_TIME_HRS, BILLED_EXPENSE_HRS, BILLED_TIME_AMOUNT, BILLED_EXPENSE_AMOUNT, 
    COLLECTION_TIME_AMOUNT, COLLECTION_EXPENSE_AMOUNT, CREDITS_ISSUED
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "CUSTOMER_NAME", "op": "LIKE", "value": "%Company%"},
            {"field": "YEAR", "op": "=", "value": 2024}
        ]
    }
    """
    return _execute_report_query("Billed & Collection by Matters", filters, state)

@tool
def get_accounts_receivable_aging_client_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Accounts Receivable Aging report with optional filters.
    
    Provides the view of the total outstanding receivables categorized by aging periods 
    for each client. The aging is calculated based on the number of days since the due date.
    
    Available fields: MATTER_ID, CUSTOMER_NAME, PRACTICE_AREA, MATTER_NAME, ORIGINATING_ATTORNEY, 
    RESPONSIBLE_ATTORNEY, INVOICE_NUMBER, INVOICE_TOTAL, INVOICE_MATTER_TOTAL, TAX_AMOUNT, 
    DUE_DATE, INVOICE_PAID, INVOICE_MATTER_PAID, CREDITS_ISSUED, DUE_AMOUNT, DUE_DAYS, 
    TOTAL_DUE, DAYSCURRENT, DAYS1_30, DAYS31_60, DAYS61_90, DAYS91PLUS, BUCKET
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "CUSTOMER_NAME", "op": "LIKE", "value": "%Company%"},
            {"field": "DUE_DAYS", "op": ">", "value": 30}
        ]
    }
    """
    return _execute_report_query("Accounts Receivable Aging", filters, state)

@tool
def get_hours_worked_by_employee_client_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Hours Worked By Employee report with optional filters.
    
    This report shows the hours worked by each employee, including both billable 
    and non-billable hours.
    
    Available fields: ACTIVITY_DATE, YEAR, MONTH, CUSTOMER_NAME, MATTER_NUMBER, 
    PRACTICE_AREA, ATTORNEY_NAME, BILLABLE_HOURS, NON_BILLABLE_HOURS
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "ATTORNEY_NAME", "op": "=", "value": "John Smith"},
            {"field": "YEAR", "op": "=", "value": 2024}
        ]
    }
    """
    return _execute_report_query("Hours Worked By Employee", filters, state)

