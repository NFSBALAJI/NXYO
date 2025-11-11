from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.ai.report_tools.report_tools_common import _execute_report_query

@tool
def get_firm_performance_key_kpis_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Firm performance Key KPIs report with optional filters.
    
    Purpose: Provides a firm-wide financial performance snapshot showing year-to-date billing and collection metrics against targets, along with current cash positions (Trust and Operating accounts) and total accounts receivable outstanding.
    Key Features:
    - Single-row aggregated firm-wide financial metrics
    - Year-to-date billing and collection performance tracking
    - Target vs actual comparison for billing and collection goals
    - Real-time cash position visibility (Trust and Operating balances)
    - Outstanding accounts receivable monitoring
    - Executive dashboard ready metrics
    Key Characteristics:
    - Returns exactly 7 aggregated financial values in a single row
    - No dimensional breakdowns (client, matter, attorney, practice area)
    - Fixed to firm-wide totals only
    - Provides both target and actual values for performance assessment
    - Combines operational metrics (Trust, Operating, AR) with performance metrics (Billed, Collection)
    - Year-to-date focus for billing and collection metrics
    
    filter fields: ACTIVITY_DATE, YEAR, MONTH, MATTER_ID, MATTER_NUMBER, MATTER_STATUS, 
    ATTORNEY_NAME, ORIGINATING_ATTORNEY, RESPONSIBLE_ATTORNEY, PRACTICE_AREA, TYPE, 
    ACTIVITY_CATEGORY, BILLABLE_AMOUNT, TIME_HOURS, EMPLOYEE_RATE, EMPLOYEE_COST, 
    GROSS_PROFIT, MATTER_COUNT
    calculated fields: Price of menu Item = Gross Profit / Matter Count
    
    Report Fields:
    - TIME_HOURS - Sum of all billable time hours across matters and activities
    - EMPLOYEE_COST - Sum of all calculated employee costs (time hours × billable rate)
    - GROSS_PROFIT - Sum of all calculated gross profit amounts (billable amount - employee cost)
    - GROSS_PROFIT_2 - Sum of all calculated gross profit amounts (duplicate for calculation)
    - MATTER_COUNT - Sum of distinct matter counts across all activities
    """
    return _execute_report_query("Key KPIs", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_firm_performance_as_of_date_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the As of Date report with optional filters.
    Purpose: Provides a firm-wide financial performance snapshot showing year-to-date billing and collection metrics against targets, along with current cash positions (Trust and Operating accounts) and total accounts receivable outstanding. This single-row summary delivers executive-level key performance indicators for overall firm financial health monitoring.
    Key Features:
    - Single-row aggregated firm-wide financial metrics
    - Year-to-date billing and collection performance tracking
    - Target vs actual comparison for billing and collection goals
    - Real-time cash position visibility (Trust and Operating balances)
    - Outstanding accounts receivable monitoring
    - Executive dashboard ready metrics
    Key Characteristics:
    - Returns exactly 7 aggregated financial values in a single row
    - No dimensional breakdowns (client, matter, attorney, practice area)
    - Fixed to firm-wide totals only
    - Provides both target and actual values for performance assessment
    - Combines operational metrics (Trust, Operating, AR) with performance metrics (Billed, Collection)
    - Year-to-date focus for billing and collection metrics
    filter fields: TRUST, OPERATING, AR_OUSTANDING, BILLED_AMT, BILLED_TARGET, 
    COLLECTION_AMT, COLLECTION_TARGET
    Report Fields:
    - BILLED_TARGET - The year-to-date target amount for billing set for the firm
    - BILLED_AMT - The actual total amount billed by the firm year-to-date
    - OPERATING - Current balance in the firm's operating account
    - COLLECTION_AMT - The actual total amount collected by the firm year-to-date
    - COLLECTION_TARGET - The year-to-date target amount for collections set for the firm
    - TRUST - Current balance in the firm's trust account
    - AR_OUSTANDING - Total accounts receivable outstanding (unpaid invoices)
    """
    return _execute_report_query("As of Date", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_firm_performance_last_week_to_date_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Firm performance Last Week to Date report with optional filters.
    
    Purpose: Provides a Last Week key performance indicator snapshot showing metric names, actual values, targets, and target achievement percentages for the most recent week period. Displays firm-wide KPIs with appropriate currency or number formatting to enable weekly performance monitoring and goal tracking.
    Key Features:
    - Fixed to Last Week time horizon only
    - One row per KPI/metric with value, target, and achievement percentage
    - Automatic currency formatting for financial metrics
    - Automatic number formatting for count/hour metrics
    - Target achievement percentage calculation (value/target * 100)
    - Both formatted display values and raw numeric values included
    - Week period date range display in header
    Key Characteristics:
    - Returns multiple rows (one per metric/KPI)
    - Fixed attribute filter: 'Last Week' only
    - Provides both formatted strings and raw numbers for flexibility
    - No dimensional breakdowns (no grouping by client, matter, attorney, practice area)
    - Point-in-time weekly snapshot based on current filters
    - Currency fields automatically formatted: Trust Deposit, Average Fees, Trust, Operating, AR Outstanding, Work In Progress, and any field containing "Amount"
    
    filter fields: ATTRIBUTE, ID, NAME, START_DATE, END_DATE, VALUE, TARGET
    calculated fields: Utilization Rate = Billed Hours ÷ (Attorney Count x Work Hours) x 100.
    Report fields
    - Period Label (C1) - Formatted display showing "Last Week : [start_date] to [end_date]"
    - ID (C2) - Unique identifier for the metric
    - Name (C3) - The name of the KPI metric (Total Activity Hours,Billable Utilization Rate,Billable Activity Hours,Non-Billable Activity Hours,Total Billed Amount,Closed Matters,Work In Progress,Total Collection Amount,Realization Rate,Open Matters)
    - Formatted Value (C4) - The actual metric value formatted as currency ($999,999,999) or rounded number
    - Formatted Target (C5) - The target goal formatted as currency ($999,999,999) or rounded number
    - Raw Value (C6) - The actual metric value as a numeric value without formatting
    - Raw Target (C7) - The target goal as a numeric value without formatting
    - Achievement Percentage (C8) - Calculated percentage of value divided by target multiplied by 100 (returns 0 if target is 0)
    """
    return _execute_report_query("Last Week to Date", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_firm_performance_month_to_date_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Firm performance Month to Date report with optional filters.
    Purpose : Provides a Month to Date key performance indicator snapshot showing metric names, actual values, targets, and target achievement percentages for the current month period. Displays firm-wide KPIs with appropriate currency or number formatting to enable monthly performance monitoring and goal tracking.
    Key Features:
    - Fixed to Month to Date time horizon only
    - One row per KPI/metric with value, target, and achievement percentage
    - Automatic currency formatting for financial metrics
    - Automatic number formatting for count/hour metrics
    - Target achievement percentage calculation (value/target * 100)
    - Both formatted display values and raw numeric values included
    Key Characteristics:
    - Returns multiple rows (one per metric/KPI)
    - Fixed attribute filter: 'Month to Date' only
    - Month period runs from first day of current month to current date
    - Provides both formatted strings and raw numbers for flexibility
    - No dimensional breakdowns (no grouping by client, matter, attorney, practice area)
    - Currency fields automatically formatted: Trust Deposit, Average Fees, Trust, Operating, AR Outstanding, Work In Progress, and any field containing "Amount"
    
    filter fields: ATTRIBUTE, ID, NAME, START_DATE, END_DATE, VALUE, TARGET
    calculated fields: Utilization Rate = Billed Hours ÷ (Attorney Count x Work Hours) x 100.
    Report fields
    - Period Label (C1) - Formatted display showing "Month to Date : [start_date] to [end_date]"
    - ID (C2) - Unique identifier for the metric
    - Name (C3) - The name of the KPI metric (Total Activity Hours,Billable Utilization Rate,Billable Activity Hours,Non-Billable Activity Hours,Total Billed Amount,Closed Matters,Work In Progress,Total Collection Amount,Realization Rate,Open Matters)
    - Formatted Value (C4) - The actual metric value formatted as currency ($999,999,999) or rounded number
    - Formatted Target (C5) - The target goal formatted as currency ($999,999,999) or rounded number
    - Raw Value (C6) - The actual metric value as a numeric value without formatting
    - Raw Target (C7) - The target goal as a numeric value without formatting
    - Achievement Percentage (C8) - Calculated percentage of value divided by target multiplied by 100 (returns 0 if target is 0)
    """
    return _execute_report_query("Month to Date", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_firm_performance_ytd_productive_hours_by_user_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Firm performance YTD Productive Hours by User report with optional filters.
    
    Purpose: Provides attorney-level workload summary showing billable hours, non-billable hours, and total hours worked for each attorney. Enables productivity analysis and attorney capacity assessment based on time entry data.
    Key Features:
    - One row per attorney with hours breakdown
    - Billable hours exclude flat-rate activities
    - Total hours calculated as billable + non-billable
    - Adjustable by filters from the activity view
    - Attorney-level grouping only
    Key Characteristics:
    - This report DOES NOT include flat fee matters.
    - Groups exclusively by attorney name
    - Billable hours exclude flat_rate time entries (flat_rate = 1)
    - Only includes time entries (excludes expense entry quantities)
    - Non-billable hours include TYPE = 'NON-BILLABLE' time entries
    - No multi-dimensional pivots beyond attorney grouping
    - When selecting date range prefer feild ACTIVITY_DATE over YEAR.
    
    filter fields: ATTORNEY_NAME, ATTORNEY_ID, YEAR, ACTIVITY_DATE, MATTER_ID, MATTER_NUMBER, 
    ACTIVITY_ID, MATTER_DESCRIPTION, MATTER_STATUS, MATTER_OPEN_DATE, MATTER_CLOSE_DATE, 
    DESCRIPTION, CUSTOMER_NAME, ACTIVITY_CATEGORY, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, 
    MATTER_BILLING_METHOD, PRACTICE_AREA, TYPE, RATE, TOTAL_HRS, TIME_ENTRY_HOURS, 
    FLAT_TIME_ENTRY_HOURS, EXPENSE_ENTRY_QTY, TOTAL, BILLABLE_HOURS, BILLABLE_AMT, WIP_AMT, 
    WIP_HRS, NON_BILLABLE_AMT, NON_BILLABLE_HRS, BILLED_AMT, BILLED_HRS
    
    Report fields
    - C1 (Attorney Name) - Name of the attorney
    - BILLABLE_HOURS - Sum of billable hours worked 
    - NON_BILLABLE_HRS - Sum of non-billable hours worked 
    - TOTAL_HOURS - Sum of billable and non-billable hours
    """
    return _execute_report_query("YTD Productive Hours by User", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_firm_performance_by_activity_type_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Firm Performance by Activity Type report with optional filters.
    
    Purpose : Summarizes activity economics by billing classification and billing status, showing totals before and after discounts along with non-flat-rate time entry hours. Groups financial and hours data by billing class (Billable/Non-Billable) and type (BILLED, UNBILLED, DRAFT, NON-BILLABLE) to analyze activity-based performance.
    Key Features:
    - Two-level grouping: billing class and billing status type
    - Pre-discount and post-discount amount comparison
    - Time entry hours calculation (excludes flat-rate activities)
    - Billable vs non-billable activity segmentation
    - Activity economics summary by billing status
    Key Characteristics:
    - This report DOES NOT include flat fee matters.
    - Groups by billing class (BILLABLE or NON-BILLABLE) and TYPE
    - Billable classification: TYPE IN ('BILLED', 'UNBILLED', 'DRAFT')
    - Non-billable classification: all other types
    - Hours column excludes flat-rate time (flat_rate = 0) and expense quantities
    - Only time entry hours counted (entry_category = 'TimeEntry')

    filter fields: INVOICE_YEAR, INVOICE_MONTH, TYPE, INVOICE_TYPE, ACTIVITY_ID, 
    INVOICE_NUMBER, INVOICE_LINE_NUMBER, MATTER_ID, MATTER_NUMBER, MATTER_DESCRIPTION, 
    STATUS, MATTER_STATUS, MATTER_BILLING_METHOD, MATTER_OPEN_DATE, MATTER_CLOSE_DATE, 
    INVOICE_DATE, ACTIVITY_DATE, ACTIVITY_DATE2, DESCRIPTION, CUSTOMER_ID, CUSTOMER_NAME, 
    ROUND_QTY_HRS, RATE, FLAT_RATE, NON_BILLABLE, TOTAL, TOTAL_WITHOUT_DISCOUNT, 
    TAX_AMOUNT, PRIMARY_TAX, SECONDARY_TAX, DISCOUNT_AMOUNT, LINE_DISCOUNT, INVOICE_DISCOUNT, 
    NON_BILLABLE_TOTAL, STATE, ATTORNEY_ID, ATTORNEY_NAME, PAID, PAID_AT, DUE_DATE, 
    PAID_YEAR, PAID_MONTH, PAID_QTR, ENTRY_CATEGORY, ENTRY_TYPE, PRACTICE_AREA, 
    RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, SOURCE, ACTIVITY_CATEGORY, CATEGORY_TYPE, EXCLUDE_FLAG
    
    Report fields
    - C1 (Billing Class) - Derived classification: 'BILLABLE' (for BILLED/UNBILLED/DRAFT) or 'NON-BILLABLE' (for all others)
    - C2 (Type) - Billing status: BILLED, UNBILLED, DRAFT, or NON-BILLABLE
    - TOTAL_WITHOUT_DISCOUNT - Sum of total amounts before discounts applied
    - TOTAL - Sum of total amounts after discounts applied
    - ROUND_QTY_HRS - Sum of time entry hours excluding flat-rate activities (only TimeEntry where flat_rate = 0)
    """
    return _execute_report_query("Firm Performance by Activity Type", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_firm_performance_average_hours_spend_on_each_matter_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Average Hours Spend on Each Matter report with optional filters.
    
    Purpose: Provides matter-level hours analysis showing billable hours, billed hours, and a calculated hours ratio for each matter. Enables matter-level workload and billing conversion tracking.
    Key Features:
    - One row per matter with hours breakdown
    - Billable hours include BILLED, UNBILLED, and DRAFT statuses
    - Billed hours include only BILLED status
    - Hours ratio calculation for billing efficiency
    - Excludes flat-rate activities and non-billable work
    - Only time entry hours (no expense quantities)
    Key Characteristics:
    - Groups exclusively by matter number
    - Flat-rate time excluded (flat_rate = 0)
    - Only TimeEntry category included (entry_category = 'TimeEntry')
    - Non-billable activities excluded from calculations
    - Ratio handles division by zero (returns billable hours if billed hours = 0)
    filter fields: YEAR, MONTH, DATES, MATTER_NUMBER, ORIGINATING_ATTORNEY, PRACTICE_AREA, 
    STATUS, OPEN_CNT, CLOSE_CNT, BILLABLE_HOURS, BILLED_HOURS
    
    Report fields
    - C1 (Matter Number) - Unique identifier for the matter
    - BILLABLE_HOURS - Sum of billable hours (TYPE IN BILLED, UNBILLED, DRAFT; excludes flat-rate and non-billable)
    - BILLED_HOURS - Sum of billed hours (TYPE = BILLED only; excludes flat-rate and non-billable)
    - AVG_HOURS - Calculated ratio: Billable Hours / Billed Hours (or Billable Hours if Billed Hours = 0)
    """
    return _execute_report_query("Average Hours Spend on Each Matter", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_firm_performance_employee_cost_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Purpose: This report provides a high-level financial summary of law firm profitability by aggregating time hours, employee costs, and gross profit across all matters and activities. It serves as a key performance indicator for overall firm financial health and operational efficiency.

    Key Features:
    - Single-row aggregated firm-wide financial metrics
    - Multi-period billing and collection performance tracking (YTD, MTD, LWTD)
    - Target vs actual comparison for billing and collection goals
    - Real-time cash position visibility (Trust and Operating balances)
    - Outstanding accounts receivable monitoring
    - Executive dashboard ready metrics
    Key Characteristics:
    - Returns exactly 7 aggregated financial values in a single row
    - No dimensional breakdowns (client, matter, attorney, practice area)
    - Fixed to firm-wide totals only
    - Provides both target and actual values for performance assessment
    - Combines operational metrics (Trust, Operating, AR) with performance metrics (Billed, Collection)
    - Supports multiple time periods: Year-to-Date, Month-to-Date, Last Week-to-Date

    filter fields: ACTIVITY_DATE, YEAR, MONTH, MATTER_ID, MATTER_NUMBER, MATTER_STATUS, ATTORNEY_NAME, ORIGINATING_ATTORNEY, RESPONSIBLE_ATTORNEY, PRACTICE_AREA, TYPE, ACTIVITY_CATEGORY, BILLABLE_AMOUNT, TIME_HOURS, EMPLOYEE_RATE, EMPLOYEE_COST, GROSS_PROFIT, MATTER_COUNT

    Report Fields:
    - Total Time Hours: Sum of all billable time hours across matters and activities
    - Total Employee Cost: Sum of all calculated employee costs (time hours × billable rate)
    - Total Gross Profit: Sum of all calculated gross profit amounts (billable amount - employee cost)
    - Total Gross Profit (Duplicate): Same as above - appears to be a duplicate field in the query
    - Total Matter Count: Sum of distinct matter counts across all activities
    """
    return _execute_report_query("Employee Cost", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)