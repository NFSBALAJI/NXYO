from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.ai.report_tools.report_tools_common import _execute_report_query

@tool
def get_trust_overview_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Trust Overview report with optional filters.
    
    This tile report provides a comprehensive overview of trust clients, trust balance, and operating balance.
    
    Available fields: CLIENT_COUNT, TRUST_BAL, OPERATING_BAL, UNALLOCATED_FUNDS, TRUST_WIP
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "CLIENT_COUNT", "op": ">", "value": 0}
        ]
    }
    """
    return _execute_report_query("Trust Overview", filters, state)

@tool
def get_trust_shortfall_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Trust Shortfall report with optional filters.
    
    The Trust Shortfall Report displays the due invoice amount, WIP amount, trust amount, and shortfall amount for each matter, along with the associated originating attorney.
    
    Available fields: DATES, YEAR, MONTH, MATTER_ID, MATTER_NUMBER, MATTER_DESCRIPTION, 
    MATTER_STATUS, MATTER_BILLING_METHOD, CUSTOMER_NAME, PRACTICE_AREA, 
    RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, MATTER_TRUST_BALANCE, 
    INVOICE_AMOUNT, WIP_AMOUNT
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "ORIGINATING_ATTORNEY", "op": "=", "value": "John Smith"},
            {"field": "WIP_AMOUNT", "op": ">", "value": 1000}
        ]
    }
    """
    return _execute_report_query("Trust Shortfall", filters, state)

@tool
def get_trust_aging_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Trust Aging Report with optional filters.
    
    This report shows trust account balances and unpaid trust invoices organized by client and matter, categorized by how long they have been unpaid. It helps keep track of late payments, manage cash flow, and ensure there are enough trust funds to cover client expenses.
    
    Available fields: MATTER_ID, MATTER_NUMBER, MATTER_DESCRIPTION, MATTER_STATUS, 
    MATTER_OPEN_DATE, MATTER_CLOSE_DATE, MATTER_TYPE, RESPONSIBLE_ATTORNEY, 
    ORIGINATING_ATTORNEY, PRACTICE_AREA, INVOICE_ID, INVOICE_NUMBER, INVOICE_DATE, 
    DUE_DATE, INVOICE_STATUS, INVOICE_KIND, CUSTOMER_NAME, INVOICE_AMOUNT, PAID, 
    THRESHOLD_AMOUNT, DUE_AMOUNT, DUE_DAYS, DAYSCURRENT, DAYS1_30, DAYS31_60, 
    DAYS61_90, DAYS91PLUS, TRUST_BALANCE
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "CUSTOMER_NAME", "op": "LIKE", "value": "%Corp%"},
            {"field": "DUE_DAYS", "op": ">", "value": 30}
        ]
    }
    """
    return _execute_report_query("Trust Aging Report", filters, state)
