from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.ai.report_tools.report_tools_common import _execute_report_query

@tool
def get_employee_tiles_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool gives you access to report Employee Dashboard Tiles Report with optional filters.
    
    Purpose: Provides comprehensive employee-level performance dashboard showing Month-to-Date (MTD) and Year-to-Date (YTD) metrics for key performance indicators including billable hours, collections, matter counts, utilization rates, matters opened and closed counts, and firm contribution percentages.

    Key Features:
    - Employee-focused: Groups all metrics by individual employee/attorney
    - MTD vs YTD Analysis: Shows both month-to-date and year-to-date performance
    - Comprehensive KPIs: Covers billable hours, collections, WIP, matter counts, and targets
    - Utilization Tracking: Enables calculation of utilization and realization rates
    - Firm Contribution: Shows employee contribution to overall firm performance 
    - Includes matters opened and closed counts for YTD and MTD.
    Key Characteristics:
    - Single Row Output: One summary row representing entire employee performance across all time periods
    - Dual Time Periods: Both MTD and YTD metrics for comparative analysis
    - Performance Metrics: Enables calculation of utilization and realization rates
    - Target Tracking: Includes production targets for performance evaluation  
    - As base view of this query is per month and the YTD value is running value by month, so to select correct YTD value month needs to be selected first.

    Available fields: YEAR, MONTH, ATTORNEY_NAME, MTD_BILLABLE_HOURS, YTD_BILLABLE_HOURS, 
    MTD_BILLABLE_AMOUNT, YTD_BILLABLE_AMOUNT, MTD_FLAT_CONTIN_HRS, YTD_FLAT_CONTIN_HRS, 
    MTD_NON_BILLABLE_HOURS, YTD_NON_BILLABLE_HOURS, MTD_COLL_TIME, YTD_COLL_TIME, MTD_COLL_EXPENSE, 
    YTD_COLL_EXPENSE, MTD_BILLED_TIME_HRS, YTD_BILLED_TIME_HRS, MTD_BIILED_TIME, YTD_BIILED_TIME, 
    MTD_BILLED_EXPENSE, YTD_BILLED_EXPENSE, WIP, MTD_OPEN_MATTERS, YTD_OPEN_MATTERS, 
    MTD_CLOSE_MATTERS, YTD_CLOSE_MATTERS, PRODUCTION_MTD_TARGET, PRODUCTION_YTD_TARGET, 
    MTD_ATTORNEY_COLLECTION, MTD_FIRM_COLLECTION, MTD_FIRM_COLL_CONT, YTD_ATTORNEY_COLLECTION, 
    YTD_FIRM_COLLECTION, YTD_FIRM_COLL_CONT, MTD_ATTORNEY_BILLABLE_HOURS, MTD_FIRM_BILLABLE_HOURS, 
    MTD_FIRM_CONT, YTD_ATTORNEY_BILLABLE_HOURS, YTD_FIRM_BILLABLE_HOURS, YTD_FIRM_CONT
    Report Fields (in output):
    - MTD_FLAT_CONTIN_HRS - Total month-to-date hours for flat fee and contingency matters
    - YTD_FLAT_CONTIN_HRS - Total year-to-date hours for flat fee and contingency matters
    - MTD_NON_BILLABLE_HOURS - Total month-to-date non-billable hours
    - YTD_BILLED_TIME_HRS - Total year-to-date billed time hours
    - YTD_NON_BILLABLE_HOURS - Total year-to-date non-billable hours
    - MTD_BILLABLE_HOURS - Total month-to-date billable hours (excludes flat-rate activities)
    - YTD_BILLABLE_HOURS - Total year-to-date billable hours (excludes flat-rate activities)
    - YTD_REALIZATION_RATE - Calculated percentage of collections received vs amounts billed year-to-date (returns 0 if billed total is 0)
    - MTD_UTILIZATION_RATE - Calculated percentage of MTD billable hours vs MTD production target (returns 0 if target is 0)
    - YTD_UTILIZATION_RATE - Calculated percentage of YTD billable hours vs YTD production target (returns 0 if target is 0)
    - WIP - Total work in progress amount (cumulative unbilled work)
    - YTD_TOTAL_COLLECTION - Sum of YTD collections from time and expense combined
    - MTD_TOTAL_COLLECTION - Sum of MTD collections from time and expense combined
    - YTD_FIRM_CONT - Year-to-date attorney contribution percentage to firm billable hours
    - MTD_FIRM_CONT - Month-to-date attorney contribution percentage to firm billable hours
    - YTD_FIRM_COLL_CONT - Year-to-date attorney contribution percentage to firm collections
    - MTD_FIRM_COLL_CONT - Month-to-date attorney contribution percentage to firm collections
    - MTD_TOTAL_BILLED - Sum of MTD billed time and billed expense amounts combined
    - YTD_TOTAL_BILLED - Sum of YTD billed time and billed expense amounts combined
    - MTD_OPEN_MATTERS - Total matters opened month-to-date
    - YTD_OPEN_MATTERS - Total matters opened year-to-date
    - MTD_CLOSE_MATTERS - Total matters closed month-to-date
    - MTD_BILLED_TIME_HRS - Total month-to-date billed time hours
    - YTD_CLOSE_MATTERS - Total matters closed year-to-date
    - PRODUCTION_MTD_TARGET - Month-to-date production target (billable hours goal)
    - PRODUCTION_YTD_TARGET - Year-to-date production target (billable hours goal)
    - MTD_BILLABLE_AMOUNT - Total month-to-date billable amount (before discounts)
    - YTD_BILLABLE_AMOUNT - Total year-to-date billable amount (before discounts)

    """
    return _execute_report_query("Tiles Report", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_average_rate_by_practice_area_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This report give you access to report Average Rate by Practice Area report with optional filters.
    
    Purpose: Provides practice area-level average hourly rate analysis showing the average billing rate charged per practice area, calculated by dividing the total billed amount by total billed hours, helping evaluate pricing consistency and profitability across different legal services.
    Key Features:
    - Practice Area Focus: Groups all metrics by practice area for comparison
    - Rate Calculation: Automatically calculates average hourly rates
    - Time Entry Only: Focuses on time-based billing, excludes expense entries
    - Billed Transactions: Uses only billed time entries for accurate rate analysis
    - Pricing Analysis: Enables evaluation of pricing consistency across practice areas
    Key Characteristics:
    - Practice Area Grouping: One row per practice area with calculated average rate
    - Rate Calculation: Uses CASE statement to avoid division by zero
    - Time Entry Focus: Excludes expense entries and non-time activities
    - Billed Only: Uses only billed transactions for rate calculations
    Active Attorneys: Excludes ex-employees from calculations
    Available fields: INVOICE_DATE, YEAR, MONTH, MATTER_NUMBER, MATTER_STATUS, RESPONSIBLE_ATTORNEY, 
    ORIGINATING_ATTORNEY, ENTRY_CATEGORY, CUSTOMER_NAME, ATTORNEY_NAME, INVOICE_NUMBER, 
    PRACTICE_AREA, BILLED_TIME_HRS, BILLED_TIME_AMOUNT
    Report Fields (in output):
    - PRACTICE_AREA - Name of the practice area
    - AVERAGE_RATE - Calculated average hourly rate per practice area
    """
    return _execute_report_query("Average Rate by Practice Area", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_top_5_billed_clients_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool gives access to report Top 5 Billed Clients report with optional filters.
    
    Purpose: Provides client-level financial performance summary showing total billed amounts, matter counts, billable hours, and collection amounts for each client, helping identify top revenue-generating clients and track client relationship performance.
    Key Features:
    - Client-focused: Groups all metrics by individual client
    - Financial Overview: Shows billing, collection, and hours data per client
    - Matter Count Tracking: Displays number of distinct matters per client
    - Time Entry Only: Focuses on time-based billing and collections
    - Revenue Analysis: Enables identification of top revenue clients
    Key Characteristics:
    - Client Grouping: One row per client with aggregated totals
    - Revenue Focus: Tracks both billed amounts and collections
    - Matter Counting: Shows distinct matter count per client
    - Hours Tracking: Includes billable hours worked per client
    - Active Clients: Excludes ex-employees from calculations
    
    Available fields: DATES, YEAR, MONTH, TYPE, MATTER_STATUS, PRACTICE_AREA, RESPONSIBLE_ATTORNEY, 
    ORIGINATING_ATTORNEY, ATTORNEY_NAME, CUSTOMER_NAME, MATTER_ID, BILLING_METHOD, MATTER_NUMBER, 
    INVOICE_NUMBER, TOTAL, BILLED_AMOUNT, COLLECTION_AMOUNT, CREDITS_USED, BILLED_ORIGINATOR, 
    ROUND_QTY_HRS
    Report Fields (in output):
    - TOTAL_BILLED_AMOUNT - Sum of total billed amount per client
    - CUSTOMER_NAME - Name of the client
    - MATTER_COUNT - Count of distinct matters per client
    - TOTAL_BILLABLE_HOURS - Sum of billable hours per client
    - TOTAL_COLLECTION_AMOUNT - Sum of total collection amount per client
    """
    return _execute_report_query("Top 5 Billed Clients", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_monthly_revenue_performance_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool gives you access to report Monthly Revenue Performance report with optional filters.
    Purpose: Provides monthly revenue performance summary showing total billed amounts and collection amounts for each month, enabling month-by-month financial performance tracking and trend analysis across the firm.
    Key Features:
    - Monthly Granularity: Groups all metrics by month for trend analysis
    - Revenue Tracking: Shows both billing and collection performance monthly
    - Time Entry Only: Focuses on time-based billing and collections
    - Firm-wide Summary: Aggregates all attorneys and matters by month
    - Trend Analysis: Enables identification of monthly revenue patterns
    Key Characteristics:
    - Monthly Grouping: One row per month with aggregated totals
    - Dual Revenue Metrics: Tracks both billed amounts and collections
    - Date Formatting: Multiple date format outputs for reporting flexibility
    - Active Attorneys: Excludes ex-employees from calculations
    - Comprehensive Coverage: Includes all matters and time periods
    
    Available fields: Same as Top 5 Billed Clients - DATES, YEAR, MONTH, TYPE, MATTER_STATUS, 
    PRACTICE_AREA, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, ATTORNEY_NAME, CUSTOMER_NAME, 
    MATTER_ID, BILLING_METHOD, MATTER_NUMBER, INVOICE_NUMBER, TOTAL, BILLED_AMOUNT, 
    COLLECTION_AMOUNT, CREDITS_USED, BILLED_ORIGINATOR, ROUND_QTY_HRS
    
    Report Fields (in output):
    - MONTH_DATE - Truncated month date
    - MONTH - Month name (e.g., "01 January")
    - MONTH_YEAR - Formatted month and year (e.g., "Jan,24")
    - TOTAL_BILLED_AMOUNT - Sum of total billed amount per month
    - TOTAL_COLLECTION_AMOUNT - Sum of total collection amount per month
    """
    return _execute_report_query("Monthly Revenue Performance", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_employee_task_tracker_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool gives you access to report Employee Task Tracker report with optional filters.
    Purpose: Provides employee-level task management summary showing pending, overdue, completed, and total task counts for each user, helping track individual workload and task completion performance across the firm.
    Key Features:
    - Employee-focused: Groups all metrics by individual task user
    - Task Status Tracking: Categorizes tasks by completion status
    - Workload Analysis: Shows task distribution and completion rates per employee
    - Performance Monitoring: Enables tracking of task completion efficiency
    - Active Users Only: Excludes ex-employees from tracking
    Key Characteristics:
    - User Grouping: One row per task user with aggregated task counts
    - Status Classification: Separates tasks into pending, overdue, completed categories
    - Count Aggregation: Sums task counts across all time periods
    - Performance Metrics: Enables calculation of completion rates and efficiency
    - Current Status: Uses real-time status calculations based on due dates
    Available fields: TASK_ID, TASK_NAME, TASK_STATUS, TASK_DESCRIPTION, TASK_PRIORITY, 
    TIME_ESTIMATED, TASK_MATTER_ID, MATTER_NUMBER, MATTER_STATUS, BILLING_METHOD, TASK_USER_ID, 
    TASK_USER, JOB_TITLE_NAME, DUE_DATE, COMPLETED_DATE, CREATED_DATE, UPDATED_DATE, YEAR, 
    TASK_COMPLETED, TASK_PENDING, TASK_OVERDUE, STATUS, TOTAL_TASK
    Report Fields (in output):
    - TASK_USER - Name of the task user/employee
    - TOTAL_PENDING_TASKS - Sum of pending tasks per user
    - TOTAL_OVERDUE_TASKS - Sum of overdue tasks per user
    - TOTAL_COMPLETED_TASKS - Sum of completed tasks per user
    - TOTAL_TASKS - Sum of total tasks per user
    """
    return _execute_report_query("Employee Task Tracker", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)
