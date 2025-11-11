from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.ai.report_tools.report_tools_common import _execute_report_query

@tool
def get_firm_overview_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool gives you access to the Firm overview report.
    
    Purpose: Provides a high-level financial summary of the entire law firm, showing key performance indicators and operational metrics in a single aggregated view.
    Key Features:
    - Firm-wide Summary: Aggregates all monthly data into total firm metrics
    - Financial Overview: Shows total WIP, billing, collections, and AR across all time periods
    - Operational Metrics: Displays total open matters and credits issued
    - Global Totals: Combines all months/years into single summary values
    - Executive Dashboard: Designed for high-level management reporting
    Key Characteristics:
    - TOTAL_MATTERS: Global count of all open matters (same value across all months)
    - DUE_AMOUNT: Total accounts receivable outstanding (global total)
    - Aggregated Metrics: Sums of WIP, billing, collections, and credits specified time periods
    - Single Row Output: One summary row representing entire firm performance based on specified time period.
    - Total open matters count and due_amount does not change based on filters and these are fixed values for Current year.
    Data Structure: Single row containing aggregated totals across specified time periods and matters.
    filter fields: YEAR,MONTH,TOTAL_MATTERS,BILLED_TIME_AMOUNT,BILLED_EXPENSE_AMOUNT,COLLECTION_TIME_AMOUNT,COLLECTION_EXPENSE_AMOUNT,WIP,BILLED_AMOUNT,COLLECTED_AMOUNT,CREDITS_ISSUED,DUE_AMOUNT
    Report Fields (in output):
    - WIP - Sum of work-in-progress amount
    - BILLED_AMOUNT - Sum of total billed amount
    - COLLECTION_TIME_AMOUNT - Sum of collected time amount
    - COLLECTION_EXPENSE_AMOUNT - Sum of collected expense amount
    - C5 (TOTAL_MATTERS) - Total open matters count
    - CREDITS_ISSUED - Sum of credits issued
    - C7 (DUE_AMOUNT) - Total accounts receivable outstanding
    Use Cases:
    - Overall firm financial health analysis
    - Monthly revenue trend identification
    - WIP monitoring and cash flow assessment
    - Overall open matters count and account receivable amount.
    - Track account receivable amount for firm.
    - Track open matters count for firm.
    NOT FOR:
    - Monthly trend analysis
    - Individual attorney performance
    - Matter-level details
    - Time period comparisons
    - Detailed financial breakdowns

    """
    return _execute_report_query("Firm Overview", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_billed_vs_collected_by_user(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool gives you access to the Billed vs Collection by User (Attorney) report. This report tracks billing and collection by attorney.
    Purpose: Provides attorney-level performance summary showing total billing and collection metrics for each attorney across all time periods.
    Key Features:
    - Attorney-focused: Groups all metrics by individual attorney
    - Billing vs Collection: Shows both billed amounts and actual collections
    - Time and Expense Tracking: Separates time-based and expense-based billing/collections amounts as well as hours.
    - Expense here are the expenses that law firm bears for a matter like cost of photocopy, cost of printing etc.
    - Performance Analysis: Enables comparison of attorney performance
    - Aggregated Totals: Sums all data across all time periods for each attorney
    Key Characteristics:
    - Attorney Grouping: One row per attorney with all their totals
    - Dual Categories: Both time and expense billing/collections
    - Tracks both billed and colleted time and hours.
    - Performance Metrics: Enables realization rate calculations
    - Comprehensive Coverage: Includes all attorneys and all time periods
    filter fields: DATES,YEAR,MONTH,TYPE,RESPONSIBLE_ATTORNEY,ORIGINATING_ATTORNEY,ATTORNEY_NAME,CUSTOMER_NAME,MATTER_ID,MATTER_NUMBER,MATTER_STATUS,PRACTICE_AREA,ENTRY_CATEGORY,INVOICE_NUMBER,INVOICE_DATE,TRANSACTION_DATE,QUANTITY,TOTAL,BILLED_TIME_HRS,BILLED_EXPENSE_HRS,BILLED_TIME_AMOUNT,BILLED_EXPENSE_AMOUNT,COLLECTION_TIME_AMOUNT,COLLECTION_EXPENSE_AMOUNT,CREDITS_ISSUED
    Report Fields (in output):
    - C1 (ATTORNEY_NAME) - Name of the attorney
    - BILLED_TIME_HRS - Sum of billed time hours
    - BILLED_EXPENSE_HRS - Sum of billed expense hours
    - BILLED_TIME_AMOUNT - Sum of billed time amount
    - BILLED_EXPENSE_AMOUNT - Sum of billed expense amount
    - TOTAL_BILLED_AMOUNT - Sum of total billed amount (time + expense)
    - COLLECTION_TIME_AMOUNT - Sum of collected time amount
    - COLLECTION_EXPENSE_AMOUNT - Sum of collected expense amount
    - TOTAL_COLLECTION_AMOUNT - Sum of total collected amount (time + expense)
    - CREDITS_ISSUED - Sum of credits issued
    Use Cases:
    - Attorney performance comparison
    - Billing vs collection efficiency analysis
    - Revenue realization tracking by attorney
    - Attorney productivity assessment
    - Performance evaluation and goal setting
    - Attorney ranking and benchmarking
    - Time period comparisons (with YEAR/MONTH filters)
    - Practice area analysis (with PRACTICE_AREA filters)
    - Matter-level analysis (with MATTER_ID filters)

    NOT FOR:
    - Daily trend analysis
    - Detailed activity tracking
    - Client-specific analysis (use client reports)
    """
    return _execute_report_query("Billed vs Collection by User", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)


@tool
def get_attorney_utilization_rate_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This report gives you access to attorney utilization rate report. 
    Purpose: Provides attorney-level productivity summary showing total billable and non-billable hours for each attorney across all time periods.
    Key Features:
    - Attorney-focused: Groups all metrics by individual attorney
    - Target vs Actual: Compares actual hours worked against target working hours
    - Productivity Analysis: Enables utilization rate calculations
    - Comprehensive Coverage: Includes all days of the year, even when no activities occurred
    - Aggregated Totals: Sums all data across all time periods for each attorney
    - ACTIVE_FLAG: has value Y/N. This is useful to filter out inactive attorneys.
    Key Characteristics:
    - Attorney Grouping: One row per attorney with all their totals
    - Dual Categories: Both billable and non-billable hours
    - Utilization Metrics: Enables calculation of utilization rates
    - Complete Coverage: Includes all attorneys and all time periods
    filter fields: CUST_DATE,YR,MNT,QUARTER,PERIOD,WEEK,ISO_WEEK,DAY_NAME,WORKING_HOURS,NONBILLABLE_HOURS,BILLABLE_HOURS,ATTORNEY_ID,ATTORNEY_NAME,WEEK_COUNT,WEEKLY_HOURS,ACTIVITY_COUNT,BILLABLE_HRS,NON_BILLABLE_HRS,BILLABLE_PER,NON_BILLABLE_PER,SOURCES,ACTIVE_FLAG

    calculated fields:
    Billable Utilization Rate = (Actual Billable Hrs/ Target Billable Hrs) * 100
    Non-Billable Utilization Rate = (Actual Non-Billable Hrs/ Target Non-Billable Hrs) * 100
    Report Fields (in output):
    - C1 (ATTORNEY_NAME) - Name of the attorney
    - BILLABLE_HOURS - Sum of target billable hours
    - BILLABLE_HRS - Sum of actual billable hours worked
    - BILLABLE_HRS_2 - Sum of actual billable hours worked (duplicate for calculation)
    - NONBILLABLE_HOURS - Sum of target non-billable hours
    - NON_BILLABLE_HRS - Sum of actual non-billable hours worked
    - NON_BILLABLE_HRS_2 - Sum of actual non-billable hours worked (duplicate for calculation)
    - TOTAL_HOURS - Sum of total hours (billable + non-billable)
    Use Cases:
    - Attorney productivity comparison
    - Utilization rate analysis by attorney
    - Target vs actual hour performance
    - Attorney capacity assessment
    - Performance evaluation and goal setting
    - Attorney ranking and benchmarking
    - Time period comparisons (with YR/MNT filters)
    - Daily/weekly analysis (with CUST_DATE/WEEK filters)
    - Quarterly analysis (with QUARTER filters)
    NOT FOR:
    - Matter-level details
    - Client-specific analysis
    - Revenue analysis
    - Billing amount tracking
    
    """
    return _execute_report_query("Attorney Utilization Rate", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_monthly_revenue_performance_by_practice_area(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool gives you access to report Monthly Revenue Performance by Practice Area. 
    Purpose: Provides monthly revenue performance summary by practice area, showing billed amounts for each practice area across all time periods.
    Key Features:
    - Practice Area Focus: Groups all metrics by practice area
    - Monthly Granularity: Shows revenue trends by month
    - Time Entry Only: Focuses on time-based billing only
    - Revenue Tracking: Shows billed amounts by practice area
    - Aggregated Totals: Sums all data across all time periods for each practice area
    Key Characteristics:
    - Practice Area Grouping: One row per practice area per month
    - Monthly Trends: Enables month-over-month analysis
    - Revenue Focus: Tracks billed amounts, not collections
    - Time Entry Only: Excludes expense entries
    Filter fields: DATES, YEAR, MONTH, TYPE, MATTER_STATUS, PRACTICE_AREA, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, ATTORNEY_NAME, CUSTOMER_NAME, MATTER_ID, BILLING_METHOD, MATTER_NUMBER, INVOICE_NUMBER, TOTAL, BILLED_AMOUNT, COLLECTION_AMOUNT, CREDITS_USED, BILLED_ORIGINATOR, ROUND_QTY_HRS
    Report Fields (in output):
    - C1 (Month Start Date) - First day of the month (truncated date)
    - C2 (Month Name) - Full month name (e.g., "01 January", "02 February")
    - C3 (Formatted Date) - Short month and year format (e.g., "Jan,25", "Feb,25")
    - C4 (Practice Area) - Legal practice area/specialty
    - BILLED_AMOUNT - Sum of billed time amounts for the practice area in that month
    Use Cases:
    - Practice area revenue performance analysis
    - Monthly billing vs collection trends
    - Originating attorney revenue attribution
    - Practice area profitability analysis
    - BILLED_ORIGINATOR : Revenue attributed to originating attorney
    """
    return _execute_report_query("Monthly Revenue Performance by Practice Area", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_wip_matters_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool gives you access to WIP Matters report.
    
    Purpose: Provides matter-level work-in-progress summary showing unbilled work details for each matter, helping prioritize billing actions.
    Key Features:
    - Matter-focused: Groups all metrics by individual matter
    - WIP Tracking: Shows unbilled and draft time entries only
    - Billing Prioritization: Helps identify which matters need immediate billing attention
    - Time Entry Only: Excludes expense entries to focus on billable time
    - Aggregated Totals: Sums all data across all time periods for each matter
    - BILLING_METHOD: has value hourly/flat/contingency/null. This is useful to filter out matters with specific billing method.
    Key Characteristics:
    - Matter Grouping: One row per matter with all their WIP totals
    - WIP Focus: Tracks unbilled work that needs to be invoiced
    - Attorney Attribution: Shows responsible and originating attorneys
    - Time Entry Only: Excludes expense entries
    - Matter in specific date range can be selected by using MATTER_OPEN_DATE and MATTER_CLOSE_DATE filters.
    filter fields: ACTIVITY_YEAR, ACTIVITY_MONTH, MATTER_ID, MATTER_NUMBER, MATTER_DESCRIPTION, MATTER_STATUS, MATTER_OPEN_DATE, MATTER_CLOSE_DATE, ACTIVITY_DATE, DESCRIPTION, CUSTOMER_NAME, ROUND_QTY_HRS, RATE, FLAT_RATE, TYPE, TOTAL, STATE, ATTORNEY_ID, ATTORNEY_NAME, ENTRY_CATEGORY, ENTRY_TYPE, PRACTICE_AREA, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY,BILLING_METHOD
    calculated fields: Avg WIP Rate /Hr =WIP Amount / WIP Hrs
    Report Fields (in output):
    - C1 (MATTER_NUMBER) - Matter number
    - C2 (CUSTOMER_NAME) - Name of the client
    - C3 (MATTER_DESCRIPTION) - Combined matter number and description
    - C4 (MATTER_ID) - Unique matter identifier
    - TOTAL_HOURS - Sum of total hours
    - TOTAL_AMOUNT - Sum of total WIP amount
    - ROUND_QTY_HRS - Sum of rounded hours
    - TIME_ENTRY_HOURS - Sum of time entry hours only
    - C8 (RESPONSIBLE_ATTORNEY) - Attorney responsible for the matter
    - C9 (ORIGINATING_ATTORNEY) - Attorney who originated the matter
    Use Cases:
    - WIP amount tracking and monitoring
    - Billing prioritization and workflow management
    - Matter-level unbilled work identification
    - Attorney productivity on unbilled work
    - Practice area WIP analysis (excluding real estate)
    - Time entry billing status tracking
    - Client matter unbilled work review
    - Time period analysis (with ACTIVITY_YEAR/ACTIVITY_MONTH filters)
    - Attorney-specific WIP (with ATTORNEY_NAME filters)
    NOT FOR:
    - Billed work analysis
    - Collection tracking
    - Revenue analysis
    - Expense entry tracking
    - Flat fee matter analysis
    """
    return _execute_report_query("WIP Matters", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_avg_case_value_by_practice_area(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool gives you access to Average Case Value by Practice Area report with optional filters.
    Purpose: Provides practice area-level performance summary showing average case value and duration for closed matters within each practice area.
    
    Key Features:
    - Practice Area Focus: Groups all metrics by practice area for comparison
    - Closed Matters Only: Uses only completed cases for accurate performance assessment
    - Flexible Time Periods: Can be filtered by various time dimensions
    - Financial Analysis: Focuses on actual collected amounts rather than billed amounts
    - Efficiency Metrics: Includes case duration analysis for process improvement

    filter fields: MATTER_ID, MATTER_NUMBER, ORIGINATING_ATTORNEY, MATTER_OPEN_DATE, MATTER_CLOSE_DATE, PRACTICE_AREA, COLLECTION_TIME_AMOUNT, CASE_OPEN_MNT, CASE_CNT
    calculated fields: 
    Average Case Value = Collection_Time_Amount / Closed_Matters_Count
    Average Months Case Open = Avg((Matter_Closed_Date - Matter_Open_date) /30)
    Report Fields (in output):
    - C1 (PRACTICE_AREA) - Name of the practice area
    - CASE_CNT - Sum of total closed matters
    - TOTAL_COLLECTION_TIME_AMOUNT - Sum of total collections
    - AVG_COLLECTION_TIME_AMOUNT - Average collection per case
    - AVG_CASE_OPEN_MNT - Average case duration in months
    Use Cases:
    - Practice area profitability comparison
    - Average case value analysis by specialty
    - Case duration efficiency analysis
    - Strategic planning for practice area focus
    - Resource allocation decisions
    - Pricing strategy development
    - Process efficiency analysis
    - Practice area performance benchmarking
    - Time period analysis (with MATTER_OPEN_DATE/MATTER_CLOSE_DATE filters)
    - Attorney performance by practice area (with ORIGINATING_ATTORNEY filters)
    NOT FOR:
    - Open matter analysis
    - Billing amount tracking
    - WIP monitoring
    - Real-time performance metrics
    - Individual attorney utilization

    """
    return _execute_report_query("Average Case Value by Practice Area", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_rolling_avg_total_monthly_expenses_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool gives you access to Rolling Average Total Monthly Expenses report.
    Purpose: Provides monthly expense analysis with rolling average calculations to smooth out fluctuations and reveal spending trends over time.
    Key Features:
    - Monthly Granularity: Shows expense data by month and year
    - Rolling Average: Calculates cumulative average to smooth out monthly variations
    - Expense Focus: Tracks billed expense amounts only
    - Trend Analysis: Enables identification of spending patterns over time
    - Flexible Time Periods: Can be filtered by various time dimensions
    Key Characteristics:
    - Monthly Grouping: One row per month with expense totals and rolling average
    - Rolling Calculation: Uses window function to calculate cumulative average
    - Expense Only: Focuses on billed expense amounts, not time billing
    - Trend Smoothing: Rolling average helps identify underlying spending patterns 
    filter fields: MONTH, YEAR, TOTAL_BILLED_EXPENSE_AMOUNT, ROLLING_AVG_EXPENSE_AMOUNT
    Report Fields (in output):
    - C1 (MONTH) - Month name
    - TOTAL_BILLED_EXPENSE_AMOUNT - Sum of total billed expense amount
    - C3 (ROLLING_AVG_EXPENSE_AMOUNT) - Rolling average of expense amounts
    Use Cases:
    - Monthly expense trend analysis
    - Spending pattern identification
    - Budget planning and forecasting
    - Expense fluctuation monitoring
    - Financial decision making
    - Cost control analysis
    - Time period comparisons (with YEAR/MONTH filters)
    - Expense trend smoothing for reporting
    NOT FOR:
    - Time billing analysis
    - Individual attorney expenses
    - Matter-level expense details
    - Collection tracking
    - Revenue analysis
    """
    return _execute_report_query("Rolling Average Total Monthly Expenses", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_employee_head_count_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool gives you access to Employee Headcount Report with optional filters.
    Purpose: Provides monthly employee headcount summary showing workforce composition by role (attorneys, paralegals, operational staff) across all time periods.
    Key Features:
    - Monthly Granularity: Shows headcount data by month and year
    - Role-based Classification: Categorizes employees by job title (attorney, paralegal, other)
    - Workforce Tracking: Monitors staffing trends over time
    - Resource Planning: Helps with workforce composition analysis
    - Flexible Time Periods: Can be filtered by various time dimensions
    Key Characteristics:
    - Monthly Grouping: One row per month with headcount totals by role
    - Role Classification: Automatically categorizes based on job title keywords
    - Active Status: Includes both enabled and disabled employees
    - Comprehensive Coverage: Tracks all employees who have activity records   
    filter fields: YEAR, MONTH, ATTORNEY_NAME, ATTORNEY_ID, ENABLED, ATTORNEY_HEADCOUNT, PARALEGAL_HEADCOUNT, OPERATION_HEADCOUNT, TOTAL_HEADCOUNT, JOB_TITLE
    job_title is Associate aka Attorney,Partner,Other,Paralegal
    Report Fields (in output):
    - C1 (MONTH) - Month name
    - ATTORNEY_HEADCOUNT - Sum of attorney count
    - PARALEGAL_HEADCOUNT - Sum of paralegal count
    - OPERATION_HEADCOUNT - Sum of operational staff count
    - TOTAL_HEADCOUNT - Sum of total employee count
    Use Cases:
    - Workforce composition analysis
    - Monthly headcount trend tracking
    - Resource planning and allocation
    - Staffing level monitoring
    - Role distribution analysis
    - HR reporting and planning
    - Time period comparisons (with YEAR/MONTH filters)
    - Employee status analysis (with ENABLED filters)
    NOT FOR:
    - Individual employee performance
    - Revenue analysis
    - Billing tracking
    - Matter-level details
    - Attorney productivity analysis
    """
    return _execute_report_query("Employee Headcount Report", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_yoy_billed_and_collected_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool gives you access to YOY Billed and Collected report with optional filters.
    Purpose: Provides monthly billing and collection performance summary showing billed time hours, billed time amounts, collection time amounts, and expense amounts for both billing and collection. Enables year-over-year financial trend analysis and monthly revenue performance tracking.
    Key Features:
    - Monthly grouping with year and month breakdown
    - Separate tracking of time vs expense amounts
    - Billed vs collected comparison by month
    - Year-over-year trend analysis support
    - Includes only non-trust invoices with awaiting_payment or paid status
    Key Characteristics:
    - DO NOT use this for realization rate calculations as trust invoices are not included.
    - Groups by year and month
    - Billed data based on invoice_date
    - Collection data based on transaction_date (includes trust invoices)
    - Time entries and expense entries tracked separately
    - Credits issued included in collection totals
    filter fields: DATES,YEAR,MONTH,TYPE,RESPONSIBLE_ATTORNEY,ORIGINATING_ATTORNEY,ATTORNEY_NAME,CUSTOMER_NAME,matter_id,MATTER_NUMBER,matter_Status,PRACTICE_AREA,ENTRY_CATEGORY,INVOICE_NUMBER,INVOICE_DATE,TRANSACTION_DATE,QUANTITY,TOTAL,BILLED_TIME_HRS,BILLED_EXPENSE_HRS,BILLED_TIME_AMOUNT,BILLED_EXPENSE_AMOUNT,COLLECTION_TIME_AMOUNT,COLLECTION_EXPENSE_AMOUNT,CREDITS_ISSUED
    Report Fields (in output):
    - C1 (Month) - Month name (e.g., "01 January", "02 February")
    - C2 (Date) - First day of the month as a date value
    - C3 (Year) - Year value
    - BILLED_TIME_HRS - Sum of billed time entry hours
    - BILLED_TIME_AMOUNT - Sum of billed time entry amounts
    - COLLECTION_TIME_AMOUNT - Sum of collected time entry amounts
    - BILLED_EXPENSE_AMOUNT - Sum of billed expense entry amounts
    - COLLECTION_EXPENSE_AMOUNT - Sum of collected expense entry amounts
    - TOTAL_COLLECTION_AMOUNT - Sum of total collection amount (time + expense)
    """
    return _execute_report_query("YOY Billed & Collection", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_billed_and_collected_by_matters_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    this tool give you access to report Billed and Collected by Matters report with optional filters.
    Purpose: Provides matter-level financial performance summary showing billed and collected details for each matter, helping track financial performance at the matter level.
    Key Features:
    - Matter-focused: Groups all metrics by individual matter
    - Billing vs Collection: Shows both billed amounts and actual collections
    - Time and Expense Tracking: Separates time-based and expense-based billing/collections
    - Attorney Attribution: Shows responsible and originating attorneys
    - Client Association: Links matters to specific clients
    Key Characteristics:
    - Matter Grouping: One row per matter with all their financial totals
    - Dual Categories: Both time and expense billing/collections
    - Performance Metrics: Enables realization rate calculations per matter
    - Comprehensive Coverage: Includes all matters and all time periods
    filter fields: DATES,YEAR,MONTH,TYPE,RESPONSIBLE_ATTORNEY,ORIGINATING_ATTORNEY,ATTORNEY_NAME,CUSTOMER_NAME,matter_id,MATTER_NUMBER,matter_Status,PRACTICE_AREA,ENTRY_CATEGORY,INVOICE_NUMBER,INVOICE_DATE,TRANSACTION_DATE,QUANTITY,TOTAL,BILLED_TIME_HRS,BILLED_EXPENSE_HRS,BILLED_TIME_AMOUNT,BILLED_EXPENSE_AMOUNT,COLLECTION_TIME_AMOUNT,COLLECTION_EXPENSE_AMOUNT,CREDITS_ISSUED
    Report Fields (in output):
    - C1 - (ATTORNEY_NAME) Name of the attorney
    - C2 - (RESPONSIBLE_ATTORNEY) Attorney responsible for the matter
    - C3 - (ORIGINATING_ATTORNEY) Attorney who originated the matter
    - C4 - (CUSTOMER_NAME) Name of the client
    - C5 - (MATTER_NUMBER) Matter number
    - C6 - (MATTER_ID) Unique matter identifier
    - TOTAL_COLLECTION_AMOUNT - Sum of total collected amount (time + expense)
    - TOTAL_BILLED_AMOUNT - Sum of total billed amount (time + expense)
    - BILLED_TIME_HRS - Sum of billed time hours
    - BILLED_EXPENSE_HRS - Sum of billed expense hours
    - BILLED_TIME_AMOUNT - Sum of billed time amount
    - BILLED_TIME_HRS_2 - Sum of billed time hours (duplicate for calculation)
    - BILLED_EXPENSE_AMOUNT - Sum of billed expense amount
    - COLLECTION_TIME_AMOUNT - Sum of collected time amount
    - COLLECTION_EXPENSE_AMOUNT - Sum of collected expense amount
    - CREDITS_ISSUED - Sum of credits issued
    - TOTAL_COLLECTION_AMOUNT_2 - Sum of total collected amount (duplicate for calculation)
    calculated fields: Avg Billed Rate = Billed_time_amount /Billed_time_Hrs
    Use Cases:
    - Matter-level financial performance analysis
    - Billing vs collection efficiency per matter
    - Client matter profitability tracking
    - Attorney performance by matter
    - Matter realization rate analysis
    - Client relationship management
    - Time period analysis (with YEAR/MONTH filters)
    - Practice area analysis (with PRACTICE_AREA filters)
    - Attorney-specific matter analysis (with ATTORNEY_NAME filters)
    NOT FOR:
    - Firm-wide analysis
    - Attorney-level summaries
    - Practice area summaries
    - Time period trend analysis
    """
    return _execute_report_query("Billed & Collection by Matters", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)