from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.ai.report_tools.report_tools_common import _execute_report_query

@tool
def get_firm_overview_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Firm Overview report with optional filters.
    
    It gives a high-level summary of KPIs including Open Matters, WIP, Billing, Collections, Credits, and Accounts Receivable.
    Key highlights: Shows total open matters count, tracks monthly billing performance (time and expense amounts), 
    monitors collection efficiency and realization rates, and displays work-in-progress and accounts receivable balances.
    
    Available fields: YEAR, MONTH, TOTAL_MATTERS, BILLED_TIME_AMOUNT, BILLED_EXPENSE_AMOUNT, 
    COLLECTION_TIME_AMOUNT, COLLECTION_EXPENSE_AMOUNT, WIP, BILLED_AMOUNT, COLLECTED_AMOUNT, CREDITS_ISSUED
    MONTH format is like "07 July","08 August".
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {
        "op": "and",
        "conditions": [
            {"field": "YEAR", "op": "=", "value": 2024},
            {"field": "MONTH", "op": "=", "value": "07 July"}
        ]
    }
    """
    return _execute_report_query("Firm Overview", filters, state)

@tool
def get_billed_vs_collected_by_user(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Billed vs Collection by User (Attorney) report with optional filters.
    
    Billed vs. Collection by User provides an overview of the total amount billed and the amount collected for each timekeeper or attorney. 
    It helps assess individual performance in terms of revenue generation and collection efficiency. 
    This metric is key to identifying gaps between billing and actual cash inflow.

    Key highlights: Shows monthly billing activity (time and expense entries) versus actual collections 
    received, tracks both time and expense categories separately, also tracks amount and hours separately and provides comprehensive 
    attorney-level metrics including responsible and originating attorney details.
    
    Available fields: DATES, YEAR, MONTH, TYPE, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, 
    ATTORNEY_NAME, CUSTOMER_NAME, MATTER_ID, MATTER_NUMBER, MATTER_STATUS, PRACTICE_AREA, 
    ENTRY_CATEGORY, INVOICE_NUMBER, INVOICE_DATE, TRANSACTION_DATE, QUANTITY, TOTAL, 
    BILLED_TIME_HRS, BILLED_EXPENSE_HRS, BILLED_TIME_AMOUNT, BILLED_EXPENSE_AMOUNT, 
    COLLECTION_TIME_AMOUNT, COLLECTION_EXPENSE_AMOUNT, CREDITS_ISSUED
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {"field": "ATTORNEY_NAME", "op": "LIKE", "value": "%Smith%"}
    """
    return _execute_report_query("Billed vs Collection by User", filters, state)


@tool
def get_attorney_utilization_rate_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Attorney Utilization Rate report with optional filters.
    
    Attorney Utilization refers to the percentage of an attorney's available working hours that are spent on billable client work. 
    It helps track attorney productivity by comparing billable hours logged against target hours. 
    A higher utilization rate typically indicates better productivity and profitability.
    NONBILLABLE_HOURS : is target hours for non-billable hours.
    BILLABLE_HOURS : is target hours for billable hours.

    Key highlights: Shows daily utilization metrics with weekly and monthly breakdowns, 
    tracks both billable and non-billable hours separately, and provides comprehensive 
    attorney-level productivity analysis including working hours and activity counts.
    
    Available fields: CUST_DATE, YEAR, MNT, QUARTER, PERIOD, WEEK, ISO_WEEK, DAY_NAME, 
    WORKING_HOURS, NONBILLABLE_HOURS, BILLABLE_HOURS, ATTORNEY_ID, ATTORNEY_NAME, 
    WEEK_COUNT, WEEKLY_HOURS, ACTIVITY_COUNT, BILLABLE_HRS, NON_BILLABLE_HRS, 
    BILLABLE_PER, NON_BILLABLE_PER, SOURCE

    calculated fields:
    Billable Utilization Rate = (Actual Billable Hrs/ Target Billable Hrs) * 100
    Non-Billable Utilization Rate = (Actual Non-Billable Hrs/ Target Non-Billable Hrs) * 100
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {"field": "ATTORNEY_NAME", "op": "=", "value": "John Smith"}
    """
    return _execute_report_query("Attorney Utilization Rate", filters, state)

@tool
def get_monthly_revenue_performance_by_practice_area(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Monthly Revenue Performance by Practice Area report with optional filters.
    
    Monthly Revenue Performance by Practice Area provides a month-by-month breakdown of billed time amounts and collection time amounts for each practice area. 
    It helps track revenue trends, compare performance across different legal specialties, and identify growth or decline in specific areas over time.
    
    Key highlights: Shows monthly revenue performance by practice area with billed amounts versus actual 
    collections, tracks both responsible and originating attorney contributions, and provides matter-level
    details for comprehensive practice area analysis.

    Available fields: DATES, YEAR, MONTH, TYPE, MATTER_STATUS, PRACTICE_AREA, 
    RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, ATTORNEY_NAME, CUSTOMER_NAME, 
    MATTER_ID, BILLING_METHOD, MATTER_NUMBER, INVOICE_NUMBER, TOTAL, BILLED_AMOUNT, 
    COLLECTION_AMOUNT, CREDITS_USED, BILLED_ORIGINATOR, ROUND_QTY_HRS
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {"field": "PRACTICE_AREA", "op": "=", "value": "Corporate Law"}
    """
    return _execute_report_query("Monthly Revenue Performance by Practice Area", filters, state)

@tool
def get_wip_matters_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the WIP Matters report with optional filters.
    
    WIP Matters report provides detailed insights into Work-in-Progress (WIP) amounts for each matter. 
    It highlights matters where billable work has been recorded but not yet invoiced. 
    This helps identify areas with high unbilled time or expenses, enabling teams to prioritize billing 
    actions. Monitoring WIP is crucial for improving cash flow and converting effort into revenue promptly.
    Key highlights: Shows unbilled and draft time entries with detailed matter information, excludes 
    flat fee and contingency matters, filters out Real Estate Closing practice area, and provides 
    comprehensive activity-level details for billing prioritization.
    Available fields: ACTIVITY_YEAR, ACTIVITY_MONTH, MATTER_ID, MATTER_NUMBER, 
    MATTER_DESCRIPTION, MATTER_STATUS, MATTER_OPEN_DATE, MATTER_CLOSE_DATE, 
    ACTIVITY_DATE, DESCRIPTION, CUSTOMER_NAME, ROUND_QTY_HRS, RATE, FLAT_RATE, 
    TYPE, TOTAL, STATE, ATTORNEY_ID, ATTORNEY_NAME, ENTRY_CATEGORY, ENTRY_TYPE, 
    PRACTICE_AREA, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY
    calculated fields: Avg WIP Rate /Hr =WIP Amount / WIP Hrs
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {"field": "TYPE", "op": "=", "value": "UNBILLED"}
    """
    return _execute_report_query("WIP Matters", filters, state)

@tool
def get_avg_case_value_by_practice_area(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Average Case Value by Practice Area report with optional filters.
    
    Average Case Value by Practice Area shows the average amount collected per closed matter within each practice area. It helps assess the financial performance of different practice areas and identify which types of cases generate higher revenue. This metric is useful for strategic planning and resource allocation.
    Key highlights: Shows closed matters only with their collection amounts and case duration in months, calculates average case value by practice area, and provides case count and originating attorney details for comprehensive practice area analysis.
    Available fields: MATTER_ID, MATTER_NUMBER, ORIGINATING_ATTORNEY, MATTER_OPEN_DATE, 
    MATTER_CLOSE_DATE, PRACTICE_AREA, COLLECTION_TIME_AMOUNT, CASE_OPEN_MNT, CASE_CNT
    calculated fields: 
    Average Case Value = Collection_Time_Amount / Closed_Matters_Count
    Average Months Case Open = Avg((Matter_Closed_Date - Matter_Open_date) /30)
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {"field": "PRACTICE_AREA", "op": "=", "value": "Corporate Law"}
    """
    return _execute_report_query("Average Case Value by Practice Area", filters, state)

@tool
def get_rolling_avg_total_monthly_expenses_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Rolling Average Total Monthly Expenses report with optional filters.
    
    Rolling Average by Total Monthly Expenses displays each month's total expenses alongside a rolling average to smooth out fluctuations and reveal spending trends over time. This helps in monitoring expenses and making informed financial decisions based on consistent patterns.
    
    Available fields: MONTH, YEAR, TOTAL_BILLED_EXPENSE_AMOUNT, ROLLING_AVG_EXPENSE_AMOUNT
    
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {"field": "YEAR", "op": "=", "value": 2024}
    """
    return _execute_report_query("Rolling Average Total Monthly Expenses", filters, state)

@tool
def get_employee_head_count_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Employee Headcount Report with optional filters.
    
    Employee Head Count shows the number of employees active each month, categorized by role such as attorneys, paralegals, and operational staff. This report helps track workforce composition and monitor staffing trends over time for resource planning and management.
    
    Available fields: YEAR, MONTH, ATTORNEY_NAME, ATTORNEY_ID, ENABLED, 
    ATTORNEY_HEADCOUNT, PARALEGAL_HEADCOUNT, OPERATION_HEADCOUNT, TOTAL_HEADCOUNT, JOB_TITLE
    job_title is Associate aka Attorney,Partner,Other,Paralegal
    Pass a JSON filter tree via `filters` supporting nested AND/OR, e.g.
    {"field": "YEAR", "op": "=", "value": "2024"}
    """
    return _execute_report_query("Employee Headcount Report", filters, state)

@tool
def get_yoy_billed_and_collected_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the YOY Billed and Collected report with optional filters.
    
    Enables year-over-year (YOY) comparison of billing and collections to uncover trends and evaluate financial growth.    
    Key highlights: Shows monthly billing activity versus collections with year-over-year 
    comparison capabilities, tracks both time and expense categories separately, 
    and provides comprehensive matter-level details for trend analysis.

    Available fields: DATES,YEAR,MONTH,TYPE,RESPONSIBLE_ATTORNEY,ORIGINATING_ATTORNEY,ATTORNEY_NAME,CUSTOMER_NAME,matter_id,
    MATTER_NUMBER,matter_Status,PRACTICE_AREA,ENTRY_CATEGORY,INVOICE_NUMBER,INVOICE_DATE,TRANSACTION_DATE,QUANTITY,TOTAL,
    BILLED_TIME_HRS,BILLED_EXPENSE_HRS,BILLED_TIME_AMOUNT,BILLED_EXPENSE_AMOUNT,COLLECTION_TIME_AMOUNT,
    COLLECTION_EXPENSE_AMOUNT,CREDITS_ISSUED
    """
    return _execute_report_query("YOY Billed & Collection", filters, state)

@tool
def get_billed_and_collected_by_matters_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Billed and Collected by Matters report with optional filters.
    
    Billed & Collection by Matters displays the billed and collected details for each matter, helping you track financial performance at the matter level. Billing is calculated based on the invoice date, while collections are tracked using the payment date. This metric helps identify which matters are generating and recovering revenue effectively.
    Key highlights: Shows billed amounts versus actual collections with detailed matter information, 
    tracks both time and expense categories separately, and provides comprehensive attorney and 
    client details for matter-level analysis.

    Available fields: DATES,YEAR,MONTH,TYPE,RESPONSIBLE_ATTORNEY,ORIGINATING_ATTORNEY,ATTORNEY_NAME,
    CUSTOMER_NAME,matter_id,MATTER_NUMBER,matter_Status,PRACTICE_AREA,ENTRY_CATEGORY,INVOICE_NUMBER,
    INVOICE_DATE,TRANSACTION_DATE,QUANTITY,TOTAL,BILLED_TIME_HRS,BILLED_EXPENSE_HRS,BILLED_TIME_AMOUNT,
    BILLED_EXPENSE_AMOUNT,COLLECTION_TIME_AMOUNT,COLLECTION_EXPENSE_AMOUNT,CREDITS_ISSUED

    calculated fields: Avg Billed Rate = Billed_time_amount /Billed_time_Hrs
    """
    return _execute_report_query("Billed & Collection by Matters", filters, state)