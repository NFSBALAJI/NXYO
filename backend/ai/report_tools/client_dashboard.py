from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.ai.report_tools.report_tools_common import _execute_report_query

@tool
def get_client_dashboard_summary_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Client Dashboard Summary report with optional filters.
    
    This report provides a comprehensive overview of client-related metrics including 
    total client count, active matters, billing amounts, collection rates, and client 
    satisfaction scores. It helps track client relationships and overall client portfolio health.
    
    Available fields: YEAR, MONTH, TOTAL_CLIENTS, ACTIVE_CLIENTS, NEW_CLIENTS, 
    LOST_CLIENTS, TOTAL_MATTERS, ACTIVE_MATTERS, CLOSED_MATTERS, TOTAL_BILLED_AMOUNT, 
    TOTAL_COLLECTED_AMOUNT, COLLECTION_RATE, AVG_CLIENT_VALUE, CLIENT_SATISFACTION_SCORE, 
    REFERRAL_COUNT, CLIENT_RETENTION_RATE
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "YEAR", "op": "=", "value": 2024},
            {"field": "MONTH", "op": "=", "value": "December"}
        ]
    }
    """
    return _execute_report_query("Client Dashboard Summary", filters, state)

@tool
def get_client_portfolio_analysis_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Client Portfolio Analysis report with optional filters.
    
    This report analyzes client portfolios by value, practice area, and profitability. 
    It helps identify high-value clients, assess client concentration risk, and 
    optimize client mix for better revenue diversification.
    
    Available fields: CLIENT_ID, CUSTOMER_NAME, CLIENT_TIER, TOTAL_BILLED_AMOUNT, 
    TOTAL_COLLECTED_AMOUNT, COLLECTION_RATE, MATTER_COUNT, ACTIVE_MATTERS, 
    CLOSED_MATTERS, AVG_MATTER_VALUE, PRACTICE_AREA_COUNT, PRIMARY_PRACTICE_AREA, 
    CLIENT_SINCE_DATE, LAST_ACTIVITY_DATE, REFERRAL_SOURCE, CLIENT_STATUS
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "CLIENT_TIER", "op": "=", "value": "Premium"},
            {"field": "TOTAL_BILLED_AMOUNT", "op": ">", "value": 100000}
        ]
    }
    """
    return _execute_report_query("Client Portfolio Analysis", filters, state)

@tool
def get_client_billing_performance_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Client Billing Performance report with optional filters.
    
    This report tracks billing performance metrics for each client including billing 
    frequency, average invoice amounts, payment patterns, and collection efficiency. 
    It helps identify clients with billing issues and optimize billing processes.
    
    Available fields: CLIENT_ID, CUSTOMER_NAME, YEAR, MONTH, INVOICE_COUNT, 
    TOTAL_BILLED_AMOUNT, AVG_INVOICE_AMOUNT, TOTAL_COLLECTED_AMOUNT, COLLECTION_RATE, 
    AVG_DAYS_TO_PAY, OVERDUE_AMOUNT, OVERDUE_DAYS, PAYMENT_FREQUENCY, 
    LAST_PAYMENT_DATE, BILLING_METHOD, PRACTICE_AREA
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "CUSTOMER_NAME", "op": "LIKE", "value": "%Corp%"},
            {"field": "COLLECTION_RATE", "op": "<", "value": 0.8}
        ]
    }
    """
    return _execute_report_query("Client Billing Performance", filters, state)

@tool
def get_client_matter_analysis_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Client Matter Analysis report with optional filters.
    
    This report provides detailed analysis of matters by client including matter 
    types, duration, complexity, and outcomes. It helps understand client needs 
    and optimize matter management strategies.
    
    Available fields: CLIENT_ID, CUSTOMER_NAME, MATTER_ID, MATTER_NUMBER, 
    MATTER_DESCRIPTION, MATTER_TYPE, PRACTICE_AREA, MATTER_STATUS, OPEN_DATE, 
    CLOSE_DATE, DURATION_DAYS, BILLED_AMOUNT, COLLECTED_AMOUNT, BILLED_HOURS, 
    ATTORNEY_COUNT, COMPLEXITY_LEVEL, OUTCOME, CLIENT_SATISFACTION
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "CUSTOMER_NAME", "op": "=", "value": "ABC Corporation"},
            {"field": "MATTER_STATUS", "op": "=", "value": "CLOSED"}
        ]
    }
    """
    return _execute_report_query("Client Matter Analysis", filters, state)

@tool
def get_client_communication_tracking_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Client Communication Tracking report with optional filters.
    
    This report tracks client communication patterns including meeting frequency, 
    email exchanges, phone calls, and document sharing. It helps ensure proper 
    client communication and relationship management.
    
    Available fields: CLIENT_ID, CUSTOMER_NAME, YEAR, MONTH, MEETING_COUNT, 
    EMAIL_COUNT, PHONE_CALL_COUNT, DOCUMENT_SHARED_COUNT, RESPONSE_TIME_HOURS, 
    CLIENT_INITIATED_CONTACTS, FIRM_INITIATED_CONTACTS, COMMUNICATION_SCORE, 
    LAST_CONTACT_DATE, CONTACT_FREQUENCY, PRACTICE_AREA, RESPONSIBLE_ATTORNEY
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "CUSTOMER_NAME", "op": "=", "value": "XYZ Company"},
            {"field": "COMMUNICATION_SCORE", "op": "<", "value": 3}
        ]
    }
    """
    return _execute_report_query("Client Communication Tracking", filters, state)

@tool
def get_client_satisfaction_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Client Satisfaction report with optional filters.
    
    This report tracks client satisfaction metrics including satisfaction scores, 
    feedback comments, complaint counts, and retention indicators. It helps 
    identify areas for improvement in client service delivery.
    
    Available fields: CLIENT_ID, CUSTOMER_NAME, YEAR, MONTH, SATISFACTION_SCORE, 
    FEEDBACK_COUNT, COMPLAINT_COUNT, COMPLIMENT_COUNT, REFERRAL_GIVEN, 
    RENEWAL_LIKELIHOOD, FEEDBACK_COMMENTS, SURVEY_DATE, RESPONSE_RATE, 
    PRACTICE_AREA, RESPONSIBLE_ATTORNEY, CLIENT_TIER
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "SATISFACTION_SCORE", "op": "<", "value": 4},
            {"field": "COMPLAINT_COUNT", "op": ">", "value": 0}
        ]
    }
    """
    return _execute_report_query("Client Satisfaction", filters, state)

@tool
def get_client_referral_analysis_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Client Referral Analysis report with optional filters.
    
    This report analyzes client referral patterns including referral sources, 
    referral success rates, and referral value. It helps track the effectiveness 
    of referral programs and identify top referral sources.
    
    Available fields: REFERRAL_SOURCE, YEAR, MONTH, REFERRAL_COUNT, SUCCESSFUL_REFERRALS, 
    SUCCESS_RATE, REFERRAL_VALUE, AVG_REFERRAL_VALUE, REFERRAL_CLIENT_COUNT, 
    REFERRAL_MATTER_COUNT, REFERRAL_BILLED_AMOUNT, REFERRAL_COLLECTED_AMOUNT, 
    REFERRAL_ATTORNEY, PRACTICE_AREA, REFERRAL_TYPE
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "REFERRAL_SOURCE", "op": "=", "value": "Client Referral"},
            {"field": "SUCCESS_RATE", "op": ">", "value": 0.5}
        ]
    }
    """
    return _execute_report_query("Client Referral Analysis", filters, state)

@tool
def get_client_retention_analysis_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Client Retention Analysis report with optional filters.
    
    This report analyzes client retention patterns including retention rates, 
    churn analysis, and client lifecycle metrics. It helps identify factors 
    that contribute to client retention and develop retention strategies.
    
    Available fields: CLIENT_ID, CUSTOMER_NAME, CLIENT_SINCE_DATE, LAST_ACTIVITY_DATE, 
    CLIENT_STATUS, RETENTION_MONTHS, CHURN_RISK_SCORE, RETENTION_TIER, 
    TOTAL_BILLED_AMOUNT, TOTAL_COLLECTED_AMOUNT, MATTER_COUNT, SATISFACTION_SCORE, 
    LAST_CONTACT_DATE, PRACTICE_AREA, RESPONSIBLE_ATTORNEY
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "CHURN_RISK_SCORE", "op": ">", "value": 7},
            {"field": "CLIENT_STATUS", "op": "=", "value": "ACTIVE"}
        ]
    }
    """
    return _execute_report_query("Client Retention Analysis", filters, state)
