from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.ai.report_tools.report_tools_common import _execute_report_query

@tool
def get_partner_dashboard_kpi_tiles_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Partner Dashboard KPI Tiles Report with optional filters.
    Purpose: Provides comprehensive partner-level performance dashboard showing Month-to-Date (MTD) and Year-to-Date (YTD) aggregated metrics for all partners including billable hours, targets, invoicing, collections, and financial performance across the firm.
    Key Features:
    - Partner-focused: Aggregates metrics across all partners with partner job title
    - MTD vs YTD Analysis: Shows both month-to-date and year-to-date performance
    - Comprehensive KPIs: Covers billable hours, targets, invoicing, collections, and financial metrics
    - Target Tracking: Includes billable hours targets for performance evaluation
    - Financial Overview: Shows invoicing, collections, credits, and write-offs
    Key Characteristics:
    - Single Row Output: One summary row representing entire partner group performance
    - Dual Time Periods: Both MTD and YTD metrics for comparative analysis
    - Partner-only Data: Filters for users with 'Partner' job title
    - Target Comparison: Includes both actual and target billable hours
    - Complete Financial View: Covers all revenue and collection metrics
    Available fields: YEAR, MONTH, MONTH2, ATTORNEY_NAME, ATTORNEY_ID, MTD_BILLABLE_HOURS_TARGET, 
    YTD_BILLABLE_HOURS_TARGET, MTD_BILLABLE_HOURS, YTD_BILLABLE_HOURS, MTD_FLAT_CONTIN_HRS, 
    YTD_FLAT_CONTIN_HRS, MTD_NON_BILLABLE_HOURS, YTD_NON_BILLABLE_HOURS, MTD_INVOICE_HOURS, 
    YTD_INVOICE_HOURS, MTD_INVOICE_AMOUNT, YTD_INVOICE_AMOUNT, MTD_BILLABLE_AMOUNT, 
    YTD_BILLABLE_AMOUNT, MTD_WRITE_OFF, YTD_WRITE_OFF, MTD_COLLECTION, YTD_COLLECTION, 
    MTD_CREDITS, YTD_CREDITS, MTD_DRAW, YTD_DRAW, MTD_ORIGINATION_CREDIT, YTD_ORIGINATION_CREDIT
    
    Report Fields (in output):
    - MTD_BILLABLE_HOURS - Sum of MTD billable hours for all partners
    - YTD_BILLABLE_HOURS - Sum of YTD billable hours for all partners
    - MTD_BILLABLE_HOURS_TARGET - Sum of MTD billable hours targets for all partners
    - YTD_BILLABLE_HOURS_TARGET - Sum of YTD billable hours targets for all partners
    - MTD_INVOICE_HOURS - Sum of MTD invoice hours for all partners
    - YTD_INVOICE_HOURS - Sum of YTD invoice hours for all partners
    - MTD_INVOICE_AMOUNT - Sum of MTD invoice amounts for all partners
    - YTD_INVOICE_AMOUNT - Sum of YTD invoice amounts for all partners
    - MTD_FLAT_CONTIN_HRS - Sum of MTD flat/contingency hours for all partners
    - YTD_FLAT_CONTIN_HRS - Sum of YTD flat/contingency hours for all partners
    - MTD_COLLECTION - Sum of MTD collections for all partners
    - YTD_COLLECTION - Sum of YTD collections for all partners
    - MTD_NON_BILLABLE_HOURS - Sum of MTD non-billable hours for all partners
    - YTD_NON_BILLABLE_HOURS - Sum of YTD non-billable hours for all partners
    - MTD_CREDITS - Sum of MTD credits for all partners
    - YTD_CREDITS - Sum of YTD credits for all partners
    - MTD_DRAW - Sum of MTD draws for all partners
    - YTD_DRAW - Sum of YTD draws for all partners
    - MTD_ORIGINATION_CREDIT - Sum of MTD origination credits for all partners
    - YTD_ORIGINATION_CREDIT - Sum of YTD origination credits for all partners
    - MTD_WRITE_OFF - Sum of MTD write-offs for all partners
    - YTD_WRITE_OFF - Sum of YTD write-offs for all partners
    - MTD_BILLABLE_AMOUNT - Sum of MTD billable amounts for all partners
    - YTD_BILLABLE_AMOUNT - Sum of YTD billable amounts for all partners
    """
    return _execute_report_query("Partner Dashboard KPI Tiles Report", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_partners_opened_pending_closed_matters_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool gives you access to Partner Opened, Pending and Closed Matters report with optional filters.
    
    Purpose: Provides monthly matter status tracking showing counts of opened, pending, and closed matters originated by partners, enabling monthly workflow monitoring and partner origination performance analysis.
    Key Features:
    - Monthly Focus: Groups all metrics by month for trend analysis
    - Partner-originated: Analyzes only matters originated by partners
    - Matter Status Tracking: Covers opened, pending, and closed matter counts
    - Workflow Monitoring: Tracks matter lifecycle progression monthly
    - Partner Performance: Shows partner origination activity by month
    Key Characteristics:
    - Monthly Grouping: One row per month with matter status counts
    - Partner Filter: Includes only matters originated by users with 'Partner' job title
    - Status Classification: Separates matters into opened, pending, and closed categories
    - Date-based Analysis: Uses open date, pending date, and close date respectively
    - Count Aggregation: Sums matter counts across all partners per month
    Available fields: MATTER_ID, DATES, MONTH, YEAR, OPEN_DATE, CLOSE_DATE, MATTER_NUMBER, 
    DESCRIPTION, STATUS, BILLING_METHOD, CLIENT_NAME, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, 
    PRACTICE_AREA, OPENED_MATTERS, CLOSED_MATTERS, PENDING_MATTERS, INITIALS, NAME, ENABLED
    
    Report Fields (in output):
    - MONTH - Month name (e.g., "01 January")
    - TOTAL_OPENED_MATTERS - Sum of matters opened per month by partners
    - TOTAL_PENDING_MATTERS - Sum of matters pending per month by partners
    - TOTAL_CLOSED_MATTERS - Sum of matters closed per month by partners
    """
    return _execute_report_query("Opened, Pending and Closed Matters", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_avg_rate_by_practice_area_partner_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    
    This report give you access to Avg. Rate by Practice Area report for Partner with optional filters.
    Purpose: Provides practice area-level average hourly rate analysis for partners only, showing the average billing rate charged per practice area by partners, calculated by dividing total billed amount by total billed hours, enabling partner pricing strategy evaluation and practice area rate comparison.
    Key Features:
    - Practice Area Focus: Groups all metrics by practice area for comparison
    - Partner-only Analysis: Analyzes only billing activities by partners
    - Rate Calculation: Automatically calculates average hourly rates
    - Time Entry Only: Focuses on time-based billing, excludes expense entries
    - Pricing Strategy: Enables evaluation of partner pricing across practice areas
    Key Characteristics:
    - Practice Area Grouping: One row per practice area with calculated partner average rate
    - Partner Filter: Includes only billing by users with 'Partner' job title
    - Rate Calculation: Uses CASE statement to avoid division by zero
    - Time Entry Focus: Excludes expense entries and non-time activities
    - Billed Only: Uses only billed transactions for rate calculations
    Available fields: INVOICE_DATE, YEAR, MONTH, MATTER_NUMBER, MATTER_STATUS, RESPONSIBLE_ATTORNEY, 
    ORIGINATING_ATTORNEY, ENTRY_CATEGORY, CUSTOMER_NAME, ATTORNEY_NAME, INVOICE_NUMBER, 
    PRACTICE_AREA, BILLED_TIME_HRS, BILLED_TIME_AMOUNT
    
    Report Fields (in output):
    - PRACTICE_AREA - Practice area name
    - AVERAGE_PARTNER_RATE - Calculated average hourly rate per practice area for partners
    """
    return _execute_report_query("Avg. Rate by Practice Area", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_revenue_by_top_clients_for_partner_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool gives you access to Revenue by Top Clients for partner report with optional filters.
    Purpose: Provides client-level financial performance summary for partner billing activities, showing total billed amounts, matter counts, billable hours, and collection amounts for each client from partner work, enabling identification of top revenue-generating clients from partner activities.
    Key Features:
    - Client-focused: Groups all metrics by individual client
    - Partner-only Analysis: Analyzes only billing and collection activities by partners
    - Financial Overview: Shows billing, collection, and hours data per client from partners
    - Matter Count Tracking: Displays number of distinct matters per client handled by partners
    - Revenue Analysis: Enables identification of top revenue clients from partner work
    Key Characteristics:
    - Client Grouping: One row per client with aggregated partner totals
    - Partner Filter: Includes only activities by users with 'Partner' job title
    - Revenue Focus: Tracks both billed amounts and collections from partners
    - Matter Counting: Shows distinct matter count per client from partner work
    - Time Entry Only: Focuses on time-based billing and collections
    Available fields: DATES, YEAR, MONTH, TYPE, MATTER_STATUS, PRACTICE_AREA, RESPONSIBLE_ATTORNEY, 
    ORIGINATING_ATTORNEY, ATTORNEY_NAME, CUSTOMER_NAME, MATTER_ID, BILLING_METHOD, MATTER_NUMBER, 
    INVOICE_NUMBER, TOTAL, BILLED_AMOUNT, COLLECTION_AMOUNT, CREDITS_USED, BILLED_ORIGINATOR, 
    ROUND_QTY_HRS
    
    Report Fields (in output):
    - TOTAL_BILLED_AMOUNT - Sum of total billed amount per client from partners
    - CUSTOMER_NAME - Name of the client
    - MATTER_COUNT - Count of distinct matters per client handled by partners
    - TOTAL_BILLABLE_HOURS - Sum of billable hours per client from partners
    - TOTAL_COLLECTION_AMOUNT - Sum of total collection amount per client from partners
    """
    return _execute_report_query("Revenue by Top Clients", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_employee_hours_matters_originated_by_partner_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool gives yo uaccess to Employee and Hours on Matters Originated by Partner report with optional filters.
    Purpose: Provides attorney-level hours summary showing total billed, flat/contingency, non-billable, and WIP hours worked by each attorney on matters originated by partners, enabling tracking of employee workload and hour distribution on partner-generated business.
    Key Features:
    - Attorney-focused: Groups metrics by individual attorney working on partner-originated matters
    - Partner-originated Filter: Analyzes only matters originated by partners
    - Hour Category Breakdown: Separates hours into billed, flat/contingency, non-billable, and WIP categories
    - Total Hours Calculation: Provides calculated total hours worked per attorney
    - Workload Analysis: Shows employee hour distribution on partner business
    Key Characteristics:
    - Dual Grouping: One row per attorney-originating partner combination
    - Partner Filter: Includes only matters originated by users with 'Partner' job title
    - Hour Classification: Categorizes all hours into four distinct types
    - Total Calculation: Sums all hour categories for total hours worked
    - Time Entry Focus: Analyzes only time-based activities
    Available fields: DATE_RANGE, YEAR, MONTH, MATTER_NUMBER, MATTER_DESCRIPTION, RESPONSIBLE_ATTORNEY, 
    MATTER_BILLING_METHOD, CUSTOMER_NAME, STATUS, PRACTICE_AREA, TYPE, ORIGINATING_ATTORNEY, 
    ROUND_QTY_HRS, RATE, DESCRIPTION, ENTRY_CATEGORY, ATTORNEY_NAME, BILLED_HOURS, FLAT_CONTIN_HRS, 
    NON_BILLABLE_HOURS, WIP_HOURS, INITIALS
    
    Report Fields (in output):
    - ORIGINATING_ATTORNEY - Partner who originated the matter
    - ATTORNEY_NAME - Attorney who worked on the matter
    - TOTAL_BILLED_HOURS - Sum of billed hours per attorney on partner-originated matters
    - TOTAL_FLAT_CONTIN_HRS - Sum of flat/contingency hours per attorney on partner-originated matters
    - TOTAL_NON_BILLABLE_HOURS - Sum of non-billable hours per attorney on partner-originated matters
    - TOTAL_WIP_HOURS - Sum of WIP hours per attorney on partner-originated matters
    - TOTAL_HOURS - Sum of all hours worked per attorney on partner-originated matters
    """
    return _execute_report_query("Employee and Hours on Matters Originated by Partner", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_partner_accounts_receivable_aging_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Account Receivable Aging report with optional filters.
    Purpose: Provides client-level accounts receivable aging analysis for partner-originated matters, showing outstanding amounts categorized by aging periods (Current, 1-30 days, 31-60 days, 61-90 days, 91+ days) for each client on matters originated by partners.
    Key Features:
    - Client-focused: Groups all metrics by individual client
    - Partner-originated Filter: Analyzes only AR from matters originated by partners
    - Aging Analysis: Categorizes outstanding amounts by aging buckets
    - Outstanding Tracking: Shows unpaid amounts by client and aging period
    - Collection Priority: Enables identification of overdue amounts by client
    Key Characteristics:
    - Client Grouping: One row per client with aggregated AR aging amounts
    - Partner Filter: Includes only matters originated by users with 'Partner' job title
    - Aging Buckets: Separates amounts into five aging categories
    - Outstanding Focus: Tracks only unpaid invoice amounts
    - Collection Management: Enables client-specific collection prioritization
    
    Available fields: MATTER_ID, CUSTOMER_NAME, PRACTICE_AREA, MATTER_NAME, ORIGINATING_ATTORNEY, 
    RESPONSIBLE_ATTORNEY, INVOICE_NUMBER, INVOICE_DATE, INVOICE_TOTAL, INVOICE_MATTER_TOTAL, 
    TAX_AMOUNT, DUE_DATE, INVOICE_PAID, INVOICE_MATTER_PAID, CREDITS_ISSUED, DUE_AMOUNT, DUE_DAYS, 
    TOTAL_DUE, DAYSCURRENT, DAYS1_30, DAYS31_60, DAYS61_90, DAYS91PLUS, BUCKET
    
    Report Fields (in output):
    - CUSTOMER_NAME - Name of the client
    - TOTAL_CURRENT - Sum of current outstanding amounts per client (0 days past due)
    - TOTAL_DAYS1_30 - Sum of 1-30 days past due amounts per client
    - TOTAL_DAYS31_60 - Sum of 31-60 days past due amounts per client
    - TOTAL_DAYS61_90 - Sum of 61-90 days past due amounts per client
    - TOTAL_DAYS91PLUS - Sum of 91+ days past due amounts per client
    - TOTAL_DUE_AMOUNT - Sum of total outstanding amounts per client
    """
    return _execute_report_query("Account Receivable Aging", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)
