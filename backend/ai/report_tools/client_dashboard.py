from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.ai.report_tools.report_tools_common import _execute_report_query

@tool
def get_client_overview_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool give you access to Client Overview report with optional filters.
    Purpose: Provides client-level financial performance summary showing total open/closed matters, billing, collections, WIP, and accounts receivable across all clients.
    Key Features:
    - Client-focused: Groups all metrics by individual client
    - Comprehensive Financial View: Shows billing, collections, WIP, and AR for each client
    - Matter Tracking: Includes open and closed matter counts per client
    - Realization Rate: Calculates billing realization rate per client
    - Flexible Time Periods: Can be filtered by various time dimensions
    Key Characteristics:
    - Client Grouping: One row per client with all their financial totals
    - Matter Status: Tracks both open and closed matters per client
    - Financial Metrics: Includes billing, collections, WIP, and AR amounts
    - Realization Calculation: Shows percentage of billed work that was actually billed
    filter fields: YEAR, CLIENT_NAME, OPEN_MATTER, CLOSED_MATTER, BILLED_TIME_AMOUNT, 
    BILLED_EXPENSE_AMOUNT, BILLED_AMOUNT, COLLECTION_TIME_AMOUNT, COLLECTION_EXPENSE_AMOUNT, 
    COLLECTION_AMOUNT, CREDITS_ISSUED, WIP_AMOUNT, DUE_AMOUNT
    Report Fields (in output):
    - OPEN_MATTER - Sum of total open matters
    - CLOSED_MATTER - Sum of total closed matters
    - BILLED_AMOUNT - Sum of total billed amount
    - WIP_AMOUNT - Sum of total WIP amount
    - COLLECTION_AMOUNT - Sum of total collected amount
    - CREDITS_ISSUED - Sum of total credits issued
    - DUE_AMOUNT - Sum of total due amount
    - REALIZATION_RATE - Calculated realization rate percentage
    """
    return _execute_report_query("Client Overview", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_billed_and_collection_by_matters_client_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool gives you access to Billed & Collection by Matters report with optional filters.
    
    Purpose: Provides matter-level financial performance summary showing billed and collected details for each matter, helping track financial performance at the matter level for client analysis.
    Key Features:
    - Matter-focused: Groups all metrics by individual matter
    - Billing vs Collection: Shows both billed amounts and actual collections
    - Time and Expense Tracking: Separates time-based and expense-based billing/collections
    - Attorney Attribution: Shows responsible and originating attorneys
    - Client Association: Links matters to specific clients
    - Flexible Time Periods: Can be filtered by various time dimensions
    Key Characteristics:
    - Matter Grouping: One row per matter with all their financial totals
    - Dual Categories: Both time and expense billing/collections
    - Performance Metrics: Enables realization rate calculations per matter
    - Comprehensive Coverage: Includes all matters and all time periods
    
    filter fields: DATES, YEAR, MONTH, TYPE, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, 
    ATTORNEY_NAME, CUSTOMER_NAME, MATTER_ID, MATTER_NUMBER, MATTER_STATUS, PRACTICE_AREA, 
    ENTRY_CATEGORY, INVOICE_NUMBER, INVOICE_DATE, TRANSACTION_DATE, QUANTITY, TOTAL, 
    BILLED_TIME_HRS, BILLED_EXPENSE_HRS, BILLED_TIME_AMOUNT, BILLED_EXPENSE_AMOUNT, 
    COLLECTION_TIME_AMOUNT, COLLECTION_EXPENSE_AMOUNT, CREDITS_ISSUED
    
    Report Fields (in output):
    - ATTORNEY_NAME - Name of the attorney
    - RESPONSIBLE_ATTORNEY - Attorney responsible for the matter
    - ORIGINATING_ATTORNEY - Attorney who originated the matter
    - CUSTOMER_NAME - Name of the client
    - MATTER_NUMBER - Matter number
    - MATTER_ID - Unique matter identifier
    - TOTAL_COLLECTION_AMOUNT - Sum of total collected amount (time + expense)
    - TOTAL_BILLED_AMOUNT - Sum of total billed amount (time + expense)
    - BILLED_TIME_HRS - Sum of billed time hours
    - BILLED_EXPENSE_HRS - Sum of billed expense hours
    - BILLED_TIME_AMOUNT - Sum of billed time amount
    - BILLED_EXPENSE_AMOUNT - Sum of billed expense amount
    - COLLECTION_TIME_AMOUNT - Sum of collected time amount
    - COLLECTION_EXPENSE_AMOUNT - Sum of collected expense amount
    - CREDITS_ISSUED - Sum of credits issued
    """
    return _execute_report_query("Billed & Collection by Matters", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_accounts_receivable_aging_client_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Accounts Receivable Aging report with optional filters.
    Purpose: Provides client-level accounts receivable aging analysis showing outstanding amounts categorized by aging periods (Current, 1-30 days, 31-60 days, 61-90 days, 91+ days) for each client.
    Key Features:
    - Client-focused: Groups all metrics by individual client
    - Aging Analysis: Categorizes outstanding amounts by days past due
    - AR Tracking: Shows total outstanding receivables by aging buckets
    - Payment Status: Tracks invoice amounts, payments received, and due amounts
    - Flexible Time Periods: Can be filtered by various time dimensions
    Key Characteristics:
    - Client Grouping: One row per client with all their AR aging totals
    - Aging Buckets: Categorizes amounts by days past due
    - Comprehensive Coverage: Includes all clients and all time periods
    - Payment Tracking: Shows invoice amounts versus payments received
    
    
    filter fields: MATTER_ID, CUSTOMER_NAME, PRACTICE_AREA, MATTER_NAME, ORIGINATING_ATTORNEY, 
    RESPONSIBLE_ATTORNEY, INVOICE_NUMBER, INVOICE_TOTAL, INVOICE_MATTER_TOTAL, TAX_AMOUNT, 
    DUE_DATE, INVOICE_PAID, INVOICE_MATTER_PAID, CREDITS_ISSUED, DUE_AMOUNT, DUE_DAYS, 
    TOTAL_DUE, DAYSCURRENT, DAYS1_30, DAYS31_60, DAYS61_90, DAYS91PLUS, BUCKET
    Report Fields (in output):
    - CUSTOMER_NAME - Name of the client
    - DAYSCURRENT - Sum of current (0 days) outstanding amounts
    - DAYS1_30 - Sum of 1-30 days past due amounts
    - DAYS31_60 - Sum of 31-60 days past due amounts
    - DAYS61_90 - Sum of 61-90 days past due amounts
    - DAYS91PLUS - Sum of 91+ days past due amounts
    - TOTAL_DUE - Sum of total outstanding amounts across all aging buckets
    """
    return _execute_report_query("Accounts Receivable Aging", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_hours_worked_by_employee_client_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Hours Worked By Employee report with optional filters.
    Purpose: Provides attorney-level hours tracking summary showing total billable and non-billable hours worked by each attorney across all time periods.
    Key Features:
    - Attorney-focused: Groups all metrics by individual attorney
    - Hours Tracking: Separates billable and non-billable hours
    - Time Entry Only: Focuses on time-based activities only
    - Productivity Analysis: Shows attorney work patterns and productivity
    - Flexible Time Periods: Can be filtered by various time dimensions
    Key Characteristics:
    - Attorney Grouping: One row per attorney with all their hours totals
    - Dual Categories: Both billable and non-billable hours
    - Time Entry Focus: Excludes expense entries, focuses on time activities
    - Comprehensive Coverage: Includes all attorneys and all time periods
    filter fields: ACTIVITY_DATE,YEAR,MONTH,CUSTOMER_NAME,MATTER_NUMBER,PRACTICE_AREA,ATTORNEY_NAME,BILLABLE_HOURS,NON_BILLABLE_HOURS
    Report Fields (in output):
    - ATTORNEY_NAME - Name of the attorney
    - BILLABLE_HOURS - Sum of total billable hours
    - NON_BILLABLE_HOURS - Sum of total non-billable hours

    """
    return _execute_report_query("Hours Worked By Employee", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

