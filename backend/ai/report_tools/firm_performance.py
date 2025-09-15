from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.ai.report_tools.report_tools_common import _execute_report_query

@tool
def get_firm_performance_key_kpis_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Firm performance Key KPIs report with optional filters.
    
    This Report give the high level infomation about the Billable hours, Empolyee Cost, Gorss Profit 
    and Price of menu itme for overall firm in Firm Performance dashboard.
    
    Available fields: ACTIVITY_DATE, YEAR, MONTH, MATTER_ID, MATTER_NUMBER, MATTER_STATUS, 
    ATTORNEY_NAME, ORIGINATING_ATTORNEY, RESPONSIBLE_ATTORNEY, PRACTICE_AREA, TYPE, 
    ACTIVITY_CATEGORY, BILLABLE_AMOUNT, TIME_HOURS, EMPLOYEE_RATE, EMPLOYEE_COST, 
    GROSS_PROFIT, MATTER_COUNT
    calculated fields: Price of menu Item = Gross Profit / Matter Count
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "YEAR", "op": "=", "value": 2024},
            {"field": "PRACTICE_AREA", "op": "=", "value": "Corporate Law"}
        ]
    }
    """
    return _execute_report_query("Key KPIs", filters, state)

@tool
def get_firm_performance_as_of_date_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the As of Date report with optional filters.
    
    This tile report shows the Trust, Operating, and AR Outstanding Amount Balances and shows 
    the year-to-date billed and collected amount.
    
    Available fields: TRUST, OPERATING, AR_OUSTANDING, BILLED_AMT, BILLED_TARGET, 
    COLLECTION_AMT, COLLECTION_TARGET
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "YEAR", "op": "=", "value": 2024},
            {"field": "MONTH", "op": "=", "value": "December"}
        ]
    }
    """
    return _execute_report_query("As of Date", filters, state)

@tool
def get_firm_performance_last_week_to_date_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Firm performance Last Week to Date report with optional filters.
    
    The report shows the various entities for Weekly The entities include 1.Open Matters: - This is the 
    open matters count from Clio. 2.Closed Matters: - This is the closed matters count from Clio. 
    3.Work in Progress: - This is the WIP amount from Clio. 4.Billable Activity Hours: - This is the 
    billable hours from Clio. 5.Non-Billable Activity Hours: - This is the non-billable hours from Clio. 
    6.Total Activity Hours: - This is the total activity hours from Clio. 7.Total Billed amount: - This is 
    the billed amount from Clio. 8.Total Collection amount: - This is the amount collected from Clio. 
    9.Realization rate: - This is the realization rate. 10.Billable utilization rate: - This is the 
    utilization rate.
    
    Available fields: ATTRIBUTE, ID, NAME, START_DATE, END_DATE, VALUE, TARGET
    calculated fields: Utilization Rate = Billed Hours ÷ (Attorney Count x Work Hours) x 100.
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "ATTRIBUTE", "op": "=", "value": "Last Week"},
            {"field": "NAME", "op": "LIKE", "value": "%Billable%"}
        ]
    }
    """
    return _execute_report_query("Last Week to Date", filters, state)

@tool
def get_firm_performance_month_to_date_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Firm performance Month to Date report with optional filters.
    
    The report shows the various entities for Month to Date The entities include 1.Open Matters: - This is 
    the open matters count from Clio. 2.Closed Matters: - This is the closed matters count from Clio. 
    3.Work in Progress: - This is the WIP amount from Clio. 4.Billable Activity Hours: - This is the 
    billable hours from Clio. 5.Non-Billable Activity Hours: - This is the non-billable hours from Clio. 
    6.Total Activity Hours: - This is the total activity hours from Clio. 7.Total Billed amount: - This is 
    the billed amount from Clio. 8.Total Collection amount: - This is the amount collected from Clio. 
    9.Realization rate: - This is the realization rate. 10.Billable utilization rate: - This is the 
    utilization rate.
    
    Available fields: ATTRIBUTE, ID, NAME, START_DATE, END_DATE, VALUE, TARGET
    calculated fields: Utilization Rate = Billed Hours ÷ (Attorney Count x Work Hours) x 100.
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "ATTRIBUTE", "op": "=", "value": "Month to Date"},
            {"field": "NAME", "op": "LIKE", "value": "%Collection%"}
        ]
    }
    """
    return _execute_report_query("Month to Date", filters, state)

@tool
def get_firm_performance_ytd_productive_hours_by_user_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Firm performance YTD Productive Hours by User report with optional filters.
    
    The report shows the year-to-date billable hours Non -Billable Hours and Total Hours 
    (Billable Hours + Non-Billable Hours) by user.
    
    Available fields: ATTORNEY_NAME, ATTORNEY_ID, YEAR, ACTIVITY_DATE, MATTER_ID, MATTER_NUMBER, 
    ACTIVITY_ID, MATTER_DESCRIPTION, MATTER_STATUS, MATTER_OPEN_DATE, MATTER_CLOSE_DATE, 
    DESCRIPTION, CUSTOMER_NAME, ACTIVITY_CATEGORY, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, 
    MATTER_BILLING_METHOD, PRACTICE_AREA, TYPE, RATE, TOTAL_HRS, TIME_ENTRY_HOURS, 
    FLAT_TIME_ENTRY_HOURS, EXPENSE_ENTRY_QTY, TOTAL, BILLABLE_HOURS, BILLABLE_AMT, WIP_AMT, 
    WIP_HRS, NON_BILLABLE_AMT, NON_BILLABLE_HRS, BILLED_AMT, BILLED_HRS
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "ATTORNEY_NAME", "op": "=", "value": "John Smith"},
            {"field": "YEAR", "op": "=", "value": 2024}
        ]
    }
    """
    return _execute_report_query("YTD Productive Hours by User", filters, state)

@tool
def get_firm_performance_by_activity_type_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Firm Performance by Activity Type report with optional filters.
    
    This report shows the billed, unbilled, and non-billable activity amounts and hours.
    
    Available fields: INVOICE_YEAR, INVOICE_MONTH, TYPE, INVOICE_TYPE, ACTIVITY_ID, 
    INVOICE_NUMBER, INVOICE_LINE_NUMBER, MATTER_ID, MATTER_NUMBER, MATTER_DESCRIPTION, 
    STATUS, MATTER_STATUS, MATTER_BILLING_METHOD, MATTER_OPEN_DATE, MATTER_CLOSE_DATE, 
    INVOICE_DATE, ACTIVITY_DATE, ACTIVITY_DATE2, DESCRIPTION, CUSTOMER_ID, CUSTOMER_NAME, 
    ROUND_QTY_HRS, RATE, FLAT_RATE, NON_BILLABLE, TOTAL, TOTAL_WITHOUT_DISCOUNT, 
    TAX_AMOUNT, PRIMARY_TAX, SECONDARY_TAX, DISCOUNT_AMOUNT, LINE_DISCOUNT, INVOICE_DISCOUNT, 
    NON_BILLABLE_TOTAL, STATE, ATTORNEY_ID, ATTORNEY_NAME, PAID, PAID_AT, DUE_DATE, 
    PAID_YEAR, PAID_MONTH, PAID_QTR, ENTRY_CATEGORY, ENTRY_TYPE, PRACTICE_AREA, 
    RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, SOURCE, ACTIVITY_CATEGORY, CATEGORY_TYPE, EXCLUDE_FLAG
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "TYPE", "op": "=", "value": "BILLED"},
            {"field": "PRACTICE_AREA", "op": "=", "value": "Personal Injury"}
        ]
    }
    """
    return _execute_report_query("Firm Performance by Activity Type", filters, state)

@tool
def get_firm_performance_average_hours_spend_on_each_matter_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Average Hours Spend on Each Matter report with optional filters.
    
    This report shows the matters billable hours Billed hours and Average hours.
    
    Available fields: YEAR, MONTH, DATES, MATTER_NUMBER, ORIGINATING_ATTORNEY, PRACTICE_AREA, 
    STATUS, OPEN_CNT, CLOSE_CNT, BILLABLE_HOURS, BILLED_HOURS
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "ORIGINATING_ATTORNEY", "op": "=", "value": "John Smith"},
            {"field": "PRACTICE_AREA", "op": "=", "value": "Corporate Law"}
        ]
    }
    """
    return _execute_report_query("Average Hours Spend on Each Matter", filters, state)
