from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.ai.report_tools.report_tools_common import _execute_report_query

@tool
def get_flat_fee_dashboard_summary_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Flat Fee Dashboard Summary report with optional filters.
    
    This report provides a comprehensive overview of flat fee billing metrics including 
    total flat fee matters, revenue, profitability analysis, and performance indicators. 
    It helps track the effectiveness of flat fee arrangements and their impact on firm revenue.
    
    Available fields: YEAR, MONTH, TOTAL_FLAT_FEE_MATTERS, ACTIVE_FLAT_FEE_MATTERS, 
    CLOSED_FLAT_FEE_MATTERS, TOTAL_FLAT_FEE_REVENUE, AVG_FLAT_FEE_AMOUNT, 
    TOTAL_HOURS_WORKED, AVG_HOURS_PER_MATTER, EFFECTIVE_HOURLY_RATE, 
    PROFIT_MARGIN, PROFITABILITY_SCORE, CLIENT_COUNT, PRACTICE_AREA_COUNT
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "YEAR", "op": "=", "value": 2024},
            {"field": "MONTH", "op": "=", "value": "December"}
        ]
    }
    """
    return _execute_report_query("Flat Fee Dashboard Summary", filters, state)

@tool
def get_flat_fee_matter_analysis_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Flat Fee Matter Analysis report with optional filters.
    
    This report provides detailed analysis of individual flat fee matters including 
    fee structure, hours worked, profitability, and completion status. It helps 
    assess the performance of specific flat fee arrangements and identify optimization opportunities.
    
    Available fields: MATTER_ID, MATTER_NUMBER, MATTER_DESCRIPTION, CLIENT_ID, 
    CUSTOMER_NAME, PRACTICE_AREA, FLAT_FEE_AMOUNT, HOURS_WORKED, EFFECTIVE_HOURLY_RATE, 
    PROFIT_MARGIN, PROFITABILITY_SCORE, MATTER_STATUS, START_DATE, COMPLETION_DATE, 
    DURATION_DAYS, ATTORNEY_COUNT, COMPLEXITY_LEVEL, SCOPE_CREEP_INDICATOR
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "PRACTICE_AREA", "op": "=", "value": "Corporate Law"},
            {"field": "PROFITABILITY_SCORE", "op": "<", "value": 0.7}
        ]
    }
    """
    return _execute_report_query("Flat Fee Matter Analysis", filters, state)

@tool
def get_flat_fee_profitability_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Flat Fee Profitability report with optional filters.
    
    This report analyzes the profitability of flat fee arrangements by comparing 
    flat fee revenue to actual hours worked and costs incurred. It helps identify 
    which flat fee arrangements are profitable and which need adjustment.
    
    Available fields: YEAR, MONTH, PRACTICE_AREA, ATTORNEY_NAME, TOTAL_FLAT_FEE_REVENUE, 
    TOTAL_HOURS_WORKED, TOTAL_COSTS, GROSS_PROFIT, PROFIT_MARGIN, EFFECTIVE_HOURLY_RATE, 
    TARGET_HOURLY_RATE, VARIANCE_PERCENTAGE, MATTER_COUNT, AVG_MATTER_PROFIT, 
    PROFITABILITY_TIER, RECOMMENDATION
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "PROFIT_MARGIN", "op": "<", "value": 0.3},
            {"field": "PRACTICE_AREA", "op": "=", "value": "Personal Injury"}
        ]
    }
    """
    return _execute_report_query("Flat Fee Profitability", filters, state)

@tool
def get_flat_fee_attorney_performance_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Flat Fee Attorney Performance report with optional filters.
    
    This report tracks attorney performance on flat fee matters including efficiency 
    metrics, profitability contributions, and matter completion rates. It helps 
    identify attorneys who excel at flat fee work and those who may need additional support.
    
    Available fields: ATTORNEY_ID, ATTORNEY_NAME, YEAR, MONTH, FLAT_FEE_MATTER_COUNT, 
    TOTAL_FLAT_FEE_REVENUE, TOTAL_HOURS_WORKED, AVG_HOURS_PER_MATTER, 
    EFFECTIVE_HOURLY_RATE, PROFIT_MARGIN, COMPLETION_RATE, ON_TIME_COMPLETION_RATE, 
    CLIENT_SATISFACTION_SCORE, PRACTICE_AREA, PERFORMANCE_TIER
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "ATTORNEY_NAME", "op": "=", "value": "John Smith"},
            {"field": "PROFIT_MARGIN", "op": ">", "value": 0.5}
        ]
    }
    """
    return _execute_report_query("Flat Fee Attorney Performance", filters, state)

@tool
def get_flat_fee_practice_area_analysis_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Flat Fee Practice Area Analysis report with optional filters.
    
    This report analyzes flat fee performance by practice area including revenue 
    trends, profitability patterns, and matter complexity. It helps identify which 
    practice areas are best suited for flat fee arrangements.
    
    Available fields: PRACTICE_AREA, YEAR, MONTH, FLAT_FEE_MATTER_COUNT, 
    TOTAL_FLAT_FEE_REVENUE, AVG_FLAT_FEE_AMOUNT, TOTAL_HOURS_WORKED, 
    AVG_HOURS_PER_MATTER, EFFECTIVE_HOURLY_RATE, PROFIT_MARGIN, 
    COMPLETION_RATE, CLIENT_COUNT, COMPLEXITY_SCORE, SUITABILITY_SCORE
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "PRACTICE_AREA", "op": "=", "value": "Family Law"},
            {"field": "SUITABILITY_SCORE", "op": ">", "value": 8}
        ]
    }
    """
    return _execute_report_query("Flat Fee Practice Area Analysis", filters, state)

@tool
def get_flat_fee_client_analysis_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Flat Fee Client Analysis report with optional filters.
    
    This report analyzes client behavior and satisfaction with flat fee arrangements 
    including payment patterns, matter completion rates, and client feedback. It helps 
    identify clients who are good candidates for flat fee arrangements.
    
    Available fields: CLIENT_ID, CUSTOMER_NAME, YEAR, MONTH, FLAT_FEE_MATTER_COUNT, 
    TOTAL_FLAT_FEE_REVENUE, AVG_FLAT_FEE_AMOUNT, PAYMENT_TIMELINESS, 
    CLIENT_SATISFACTION_SCORE, REFERRAL_COUNT, RENEWAL_LIKELIHOOD, 
    SCOPE_CREEP_INCIDENTS, PRACTICE_AREA, CLIENT_TIER, SUITABILITY_SCORE
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "CUSTOMER_NAME", "op": "LIKE", "value": "%Corp%"},
            {"field": "SUITABILITY_SCORE", "op": ">", "value": 7}
        ]
    }
    """
    return _execute_report_query("Flat Fee Client Analysis", filters, state)

@tool
def get_flat_fee_trend_analysis_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Flat Fee Trend Analysis report with optional filters.
    
    This report tracks trends in flat fee arrangements over time including adoption 
    rates, revenue growth, profitability changes, and market acceptance. It helps 
    understand the evolution of flat fee billing and its impact on firm performance.
    
    Available fields: DATE, YEAR, MONTH, QUARTER, FLAT_FEE_MATTER_COUNT, 
    FLAT_FEE_REVENUE, AVG_FLAT_FEE_AMOUNT, PROFIT_MARGIN, ADOPTION_RATE, 
    REVENUE_GROWTH_RATE, PROFITABILITY_TREND, CLIENT_ACCEPTANCE_RATE, 
    MARKET_SHARE, COMPETITIVE_POSITION
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "YEAR", "op": "=", "value": 2024},
            {"field": "REVENUE_GROWTH_RATE", "op": ">", "value": 0.1}
        ]
    }
    """
    return _execute_report_query("Flat Fee Trend Analysis", filters, state)

@tool
def get_flat_fee_scope_creep_analysis_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Flat Fee Scope Creep Analysis report with optional filters.
    
    This report identifies and analyzes scope creep in flat fee matters including 
    frequency, impact on profitability, and common causes. It helps develop 
    strategies to prevent scope creep and protect flat fee arrangements.
    
    Available fields: MATTER_ID, MATTER_NUMBER, CLIENT_ID, CUSTOMER_NAME, 
    PRACTICE_AREA, SCOPE_CREEP_INCIDENTS, SCOPE_CREEP_HOURS, SCOPE_CREEP_COST, 
    IMPACT_ON_PROFITABILITY, SCOPE_CREEP_TYPE, RESOLUTION_METHOD, 
    PREVENTION_MEASURES, ATTORNEY_NAME, MATTER_STATUS, CREEP_SEVERITY
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "SCOPE_CREEP_INCIDENTS", "op": ">", "value": 2},
            {"field": "CREEP_SEVERITY", "op": "=", "value": "HIGH"}
        ]
    }
    """
    return _execute_report_query("Flat Fee Scope Creep Analysis", filters, state)
