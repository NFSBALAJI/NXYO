from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.ai.report_tools.report_tools_common import _execute_report_query

@tool
def get_wip_dashboard_summary_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the WIP Dashboard Summary report with optional filters.
    
    This report provides a comprehensive overview of Work-in-Progress (WIP) metrics including 
    total WIP amount, WIP hours, average WIP rate, and WIP aging analysis. It helps track 
    unbilled work and identify opportunities to improve cash flow by converting WIP to revenue.
    
    Available fields: YEAR, MONTH, TOTAL_WIP_AMOUNT, TOTAL_WIP_HOURS, AVG_WIP_RATE, 
    WIP_CURRENT, WIP_1_30_DAYS, WIP_31_60_DAYS, WIP_61_90_DAYS, WIP_91_PLUS_DAYS, 
    MATTER_COUNT, ATTORNEY_COUNT, PRACTICE_AREA_COUNT, OLDEST_WIP_DATE, NEWEST_WIP_DATE
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "YEAR", "op": "=", "value": 2024},
            {"field": "MONTH", "op": "=", "value": "December"}
        ]
    }
    """
    return _execute_report_query("WIP Dashboard Summary", filters, state)

@tool
def get_wip_by_attorney_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the WIP by Attorney report with optional filters.
    
    This report shows WIP amounts and hours broken down by attorney, helping identify 
    which attorneys have the most unbilled work and need to focus on billing activities.
    
    Available fields: ATTORNEY_ID, ATTORNEY_NAME, YEAR, MONTH, TOTAL_WIP_AMOUNT, 
    TOTAL_WIP_HOURS, AVG_WIP_RATE, MATTER_COUNT, WIP_CURRENT, WIP_1_30_DAYS, 
    WIP_31_60_DAYS, WIP_61_90_DAYS, WIP_91_PLUS_DAYS, OLDEST_WIP_DATE, 
    NEWEST_WIP_DATE, PRACTICE_AREA, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "ATTORNEY_NAME", "op": "=", "value": "John Smith"},
            {"field": "TOTAL_WIP_AMOUNT", "op": ">", "value": 10000}
        ]
    }
    """
    return _execute_report_query("WIP by Attorney", filters, state)

@tool
def get_wip_by_practice_area_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the WIP by Practice Area report with optional filters.
    
    This report provides WIP analysis by practice area, showing which areas of law 
    have the most unbilled work and helping prioritize billing efforts across different specialties.
    
    Available fields: PRACTICE_AREA, YEAR, MONTH, TOTAL_WIP_AMOUNT, TOTAL_WIP_HOURS, 
    AVG_WIP_RATE, MATTER_COUNT, ATTORNEY_COUNT, WIP_CURRENT, WIP_1_30_DAYS, 
    WIP_31_60_DAYS, WIP_61_90_DAYS, WIP_91_PLUS_DAYS, OLDEST_WIP_DATE, NEWEST_WIP_DATE
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "PRACTICE_AREA", "op": "=", "value": "Corporate Law"},
            {"field": "TOTAL_WIP_AMOUNT", "op": ">", "value": 50000}
        ]
    }
    """
    return _execute_report_query("WIP by Practice Area", filters, state)

@tool
def get_wip_aging_analysis_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the WIP Aging Analysis report with optional filters.
    
    This report categorizes WIP by age buckets to identify stale unbilled work that 
    needs immediate attention. It helps prioritize billing activities and improve cash flow.
    
    Available fields: AGING_BUCKET, YEAR, MONTH, WIP_AMOUNT, WIP_HOURS, MATTER_COUNT, 
    ATTORNEY_COUNT, AVG_WIP_RATE, OLDEST_WIP_DATE, NEWEST_WIP_DATE, PRACTICE_AREA, 
    ATTORNEY_NAME, MATTER_NUMBER, MATTER_DESCRIPTION, CUSTOMER_NAME
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "AGING_BUCKET", "op": "=", "value": "91+ Days"},
            {"field": "WIP_AMOUNT", "op": ">", "value": 5000}
        ]
    }
    """
    return _execute_report_query("WIP Aging Analysis", filters, state)

@tool
def get_trust_dashboard_summary_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Trust Dashboard Summary report with optional filters.
    
    This report provides a comprehensive overview of trust account balances, transactions, 
    and compliance metrics. It helps monitor client funds, ensure proper segregation, 
    and maintain regulatory compliance.
    
    Available fields: YEAR, MONTH, TRUST_BALANCE, OPERATING_BALANCE, TOTAL_TRUST_TRANSACTIONS, 
    TRUST_DEPOSITS, TRUST_WITHDRAWALS, TRUST_TRANSFERS, CLIENT_COUNT, MATTER_COUNT, 
    TRUST_VIOLATIONS, COMPLIANCE_SCORE, OLDEST_TRUST_BALANCE, NEWEST_TRUST_BALANCE
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "YEAR", "op": "=", "value": 2024},
            {"field": "MONTH", "op": "=", "value": "December"}
        ]
    }
    """
    return _execute_report_query("Trust Dashboard Summary", filters, state)

@tool
def get_trust_by_client_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Trust by Client report with optional filters.
    
    This report shows trust account balances and transaction history by client, 
    helping monitor individual client trust funds and ensure proper fund management.
    
    Available fields: CLIENT_ID, CUSTOMER_NAME, YEAR, MONTH, TRUST_BALANCE, 
    TRUST_DEPOSITS, TRUST_WITHDRAWALS, TRUST_TRANSFERS, MATTER_COUNT, 
    OLDEST_TRUST_DATE, NEWEST_TRUST_DATE, PRACTICE_AREA, RESPONSIBLE_ATTORNEY, 
    ORIGINATING_ATTORNEY, MATTER_NUMBER, MATTER_DESCRIPTION
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "CUSTOMER_NAME", "op": "LIKE", "value": "%Corp%"},
            {"field": "TRUST_BALANCE", "op": ">", "value": 10000}
        ]
    }
    """
    return _execute_report_query("Trust by Client", filters, state)

@tool
def get_trust_transaction_history_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Trust Transaction History report with optional filters.
    
    This report provides detailed transaction history for trust accounts, including 
    deposits, withdrawals, transfers, and other trust-related activities for audit and compliance purposes.
    
    Available fields: TRANSACTION_ID, TRANSACTION_DATE, YEAR, MONTH, TRANSACTION_TYPE, 
    TRANSACTION_AMOUNT, TRUST_BALANCE_AFTER, CLIENT_ID, CUSTOMER_NAME, MATTER_ID, 
    MATTER_NUMBER, MATTER_DESCRIPTION, PRACTICE_AREA, RESPONSIBLE_ATTORNEY, 
    ORIGINATING_ATTORNEY, TRANSACTION_DESCRIPTION, REFERENCE_NUMBER
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "TRANSACTION_TYPE", "op": "=", "value": "DEPOSIT"},
            {"field": "TRANSACTION_DATE", "op": ">=", "value": "2024-01-01"}
        ]
    }
    """
    return _execute_report_query("Trust Transaction History", filters, state)

@tool
def get_trust_compliance_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Trust Compliance report with optional filters.
    
    This report monitors trust account compliance, identifying potential violations, 
    ensuring proper fund segregation, and maintaining regulatory adherence.
    
    Available fields: COMPLIANCE_ID, YEAR, MONTH, VIOLATION_TYPE, VIOLATION_DESCRIPTION, 
    SEVERITY_LEVEL, CLIENT_ID, CUSTOMER_NAME, MATTER_ID, MATTER_NUMBER, 
    RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, PRACTICE_AREA, VIOLATION_DATE, 
    RESOLUTION_DATE, STATUS, COMPLIANCE_SCORE, TRUST_BALANCE_AT_VIOLATION
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "STATUS", "op": "=", "value": "OPEN"},
            {"field": "SEVERITY_LEVEL", "op": "=", "value": "HIGH"}
        ]
    }
    """
    return _execute_report_query("Trust Compliance", filters, state)

@tool
def get_trust_balance_trend_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Trust Balance Trend report with optional filters.
    
    This report shows trust account balance trends over time, helping identify 
    patterns in client fund management and ensuring adequate trust fund reserves.
    
    Available fields: DATE, YEAR, MONTH, TRUST_BALANCE, OPERATING_BALANCE, 
    TRUST_DEPOSITS, TRUST_WITHDRAWALS, NET_TRUST_CHANGE, CLIENT_COUNT, 
    MATTER_COUNT, AVG_TRUST_BALANCE, MAX_TRUST_BALANCE, MIN_TRUST_BALANCE
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "YEAR", "op": "=", "value": 2024},
            {"field": "TRUST_BALANCE", "op": ">", "value": 0}
        ]
    }
    """
    return _execute_report_query("Trust Balance Trend", filters, state)
