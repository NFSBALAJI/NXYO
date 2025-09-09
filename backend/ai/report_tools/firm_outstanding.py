from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.ai.report_tools.report_tools_common import _execute_report_query

@tool
def get_firm_level_accounts_receivable_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Firm Level Accounts Receivable report with optional filters.
    
    This view provides a detailed analysis of Accounts Receivable, categorized by aging buckets: 
    Current, 1-30 days, 31-60 days, 61-90 days, and 91+ days, along with the total outstanding balance. 
    In addition, it tracks invoice amounts, payments received, and offers comprehensive details at the 
    matter, client, and practice area levels.
    
    Available fields: MATTER_ID, CUSTOMER_NAME, PRACTICE_AREA, MATTER_NAME, ORIGINATING_ATTORNEY, 
    RESPONSIBLE_ATTORNEY, INVOICE_NUMBER, INVOICE_TOTAL, INVOICE_MATTER_TOTAL, TAX_AMOUNT, DUE_DATE, 
    INVOICE_PAID, INVOICE_MATTER_PAID, CREDITS_ISSUED, DUE_AMOUNT, DUE_DAYS, TOTAL_DUE, DAYSCURRENT, 
    DAYS1_30, DAYS31_60, DAYS61_90, DAYS91PLUS, BUCKET
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "PRACTICE_AREA", "op": "=", "value": "Corporate Law"},
            {"field": "DUE_DAYS", "op": ">", "value": 30}
        ]
    }
    """
    return _execute_report_query("Firm Level Accounts Receivable", filters, state)

@tool
def get_accounts_receivable_aging_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Accounts Receivable Aging report with optional filters.
    
    Provides the view of the total outstanding receivables categorized by aging periods for each clients. 
    The aging is calculated based on the number of days since the due date.
    
    Available fields: MATTER_ID, CUSTOMER_NAME, PRACTICE_AREA, MATTER_NAME, ORIGINATING_ATTORNEY, 
    RESPONSIBLE_ATTORNEY, INVOICE_NUMBER, INVOICE_TOTAL, INVOICE_MATTER_TOTAL, TAX_AMOUNT, DUE_DATE, 
    INVOICE_PAID, INVOICE_MATTER_PAID, CREDITS_ISSUED, DUE_AMOUNT, DUE_DAYS, TOTAL_DUE, DAYSCURRENT, 
    DAYS1_30, DAYS31_60, DAYS61_90, DAYS91PLUS, BUCKET
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "CUSTOMER_NAME", "op": "LIKE", "value": "%Company%"},
            {"field": "BUCKET", "op": "=", "value": "91+ Days"}
        ]
    }
    """
    return _execute_report_query("Accounts Receivable Aging", filters, state)

@tool
def get_outstanding_amount_by_clients_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Outstanding Amount by Clients report with optional filters.
    
    This view provides a detailed analysis of Accounts Receivable, categorized by aging buckets: 
    Current, 1-30 days, 31-60 days, 61-90 days, and 91+ days, along with the total outstanding balance. 
    In addition, it tracks invoice amounts, payments received, and offers comprehensive details at the 
    matter, client, and practice area levels.
    
    Available fields: MATTER_ID, CUSTOMER_NAME, PRACTICE_AREA, MATTER_NAME, ORIGINATING_ATTORNEY, 
    RESPONSIBLE_ATTORNEY, INVOICE_NUMBER, INVOICE_TOTAL, INVOICE_MATTER_TOTAL, TAX_AMOUNT, DUE_DATE, 
    INVOICE_PAID, INVOICE_MATTER_PAID, CREDITS_ISSUED, DUE_AMOUNT, DUE_DAYS, TOTAL_DUE, DAYSCURRENT, 
    DAYS1_30, DAYS31_60, DAYS61_90, DAYS91PLUS, BUCKET
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "CUSTOMER_NAME", "op": "LIKE", "value": "%Corp%"},
            {"field": "DUE_AMOUNT", "op": ">", "value": 10000}
        ]
    }
    """
    return _execute_report_query("Outstanding Amount by Clients", filters, state)

@tool
def get_outstanding_amount_by_practice_area_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Outstanding Amount by Practice Area report with optional filters.
    
    This view provides a detailed analysis of Accounts Receivable, categorized by aging buckets: 
    Current, 1-30 days, 31-60 days, 61-90 days, and 91+ days, along with the total outstanding balance. 
    In addition, it tracks invoice amounts, payments received, and offers comprehensive details at the 
    matter, client, and practice area levels.
    
    Available fields: MATTER_ID, CUSTOMER_NAME, PRACTICE_AREA, MATTER_NAME, ORIGINATING_ATTORNEY, 
    RESPONSIBLE_ATTORNEY, INVOICE_NUMBER, INVOICE_TOTAL, INVOICE_MATTER_TOTAL, TAX_AMOUNT, DUE_DATE, 
    INVOICE_PAID, INVOICE_MATTER_PAID, CREDITS_ISSUED, DUE_AMOUNT, DUE_DAYS, TOTAL_DUE, DAYSCURRENT, 
    DAYS1_30, DAYS31_60, DAYS61_90, DAYS91PLUS, BUCKET
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "PRACTICE_AREA", "op": "=", "value": "Personal Injury"},
            {"field": "DUE_AMOUNT", "op": ">", "value": 5000}
        ]
    }
    """
    return _execute_report_query("Outstanding Amount by Practice Area", filters, state)

@tool
def get_accounts_receivable_aging_details_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Accounts Receivable Aging Details report with optional filters.
    
    This view provides a detailed analysis of Accounts Receivable, categorized by aging buckets: 
    Current, 1-30 days, 31-60 days, 61-90 days, and 91+ days, along with the total outstanding balance. 
    In addition, it tracks invoice amounts, payments received, and offers comprehensive details at the 
    matter, client, and practice area levels.
    
    Available fields: MATTER_ID, CUSTOMER_NAME, PRACTICE_AREA, MATTER_NAME, ORIGINATING_ATTORNEY, 
    RESPONSIBLE_ATTORNEY, INVOICE_NUMBER, INVOICE_TOTAL, INVOICE_MATTER_TOTAL, TAX_AMOUNT, DUE_DATE, 
    INVOICE_PAID, INVOICE_MATTER_PAID, CREDITS_ISSUED, DUE_AMOUNT, DUE_DAYS, TOTAL_DUE, DAYSCURRENT, 
    DAYS1_30, DAYS31_60, DAYS61_90, DAYS91PLUS, BUCKET
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "RESPONSIBLE_ATTORNEY", "op": "=", "value": "John Smith"},
            {"field": "DUE_DAYS", "op": "BETWEEN", "value": [31, 90]}
        ]
    }
    """
    return _execute_report_query("Accounts Receivable Aging Details", filters, state)
