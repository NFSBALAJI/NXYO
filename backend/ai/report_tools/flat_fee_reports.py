from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.ai.report_tools.report_tools_common import _execute_report_query

@tool
def get_flat_fee_tile_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool gives access to Flat Fee Tile report with optional filters.
    Purpose: Provides comprehensive flat fee matter performance summary showing total matter counts, hours worked, fees collected, average metrics, and profitability analysis for all flat fee billing matters across the firm.
    Key Features:
    - Flat Fee Focus: Analyzes only matters with flat fee billing method
    - Comprehensive Metrics: Covers matter counts, hours, fees, and profitability
    - Average Calculations: Provides calculated averages for key performance indicators
    - Profitability Analysis: Shows overall profitability of flat fee practice
    - Firm-wide Summary: Aggregates all flat fee matters into single metrics
    Key Characteristics:
    - Single Row Output: One summary row representing entire flat fee practice performance
    - Calculated Averages: Uses division to calculate per-matter averages
    - Matter Status Tracking: Distinguishes between open and closed matters
    - Time Analysis: Includes hours worked and turnaround time metrics
    - Financial Overview: Covers fees collected and profitability
    
    filter fields: MATTER_NAME, MATTER_ID, MATTER_STATUS, MATTER_OPEN_DATE, YEAR, MONTH, 
    MATTER_CLOSE_DATE, PRACTICE_AREA, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, 
    FLAT_FEE, HOURS, TOTAL_CHARGE, PROFITABILITY, TOTAL_FLAT_FEE_MATTERS, 
    OPEN_FLAT_FEE_MATTERS, CLOSE_FLAT_FEE_MATTERS, TURNAROUND_DAYS
    calculated fields these are already calculated in the report:
    - Average Hours per Matter = Total Hours / Total Flat Fee Matters
    - Average Fee per Matter = Total Flat Fee / Total Flat Fee Matters
    - Average Turnaround Days = Total Turnaround Days / Closed Flat Fee Matters
    Report Fields (in output):
    - TOTAL_FLAT_FEE_MATTERS - Sum of total flat fee matters
    - OPEN_FLAT_FEE_MATTERS - Sum of open flat fee matters
    - TOTAL_HOURS - total non-billable hours for flat fee matters.
    - TOTAL_FLAT_FEE - Total billed amount for flat fee matters.
    - AVERAGE_HOURS_PER_MATTER - Calculated average hours per matter
    - AVERAGE_FEE_PER_MATTER - Calculated average fee per matter
    - AVERAGE_TURNAROUND_DAYS - Calculated average turnaround days for closed matters
    - TOTAL_PROFITABILITY - Sum of profitability across all flat fee matters
    """
    return _execute_report_query("Flat Fee Tile", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_flat_fee_allocation_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool gives you access to Flat Fee Allocation report with optional filters.
    Purpose: Provides detailed flat fee matter performance analysis showing average fees, hours, billing and collection amounts, along with attorney-specific non-billable hours and fee allocations for individual flat fee matters.This report shows the flat fee allocation for each attorney based on the non-billable hours worked by them (where the rate is 0).
    Key Features:
    - Matter-focused: Groups metrics by individual matter and attorney
    - Dual Aggregation: Shows both averages and sums for different metrics
    - Fee Allocation Analysis: Tracks flat fee allocation calculations
    - Attorney Attribution: Shows attorney-specific contributions per matter
    - Time and Financial Metrics: Covers hours worked, fees, billing, and collections
    Key Characteristics:
    - Matter and Attorney Grouping: One row per matter-attorney combination
    - Mixed Calculations: Uses AVG for fees/amounts and SUM for hours/allocations
    - Flat Fee Focus: Analyzes only flat fee billing matters
    - Comprehensive Coverage: Includes billing, collection, and allocation data
    - Performance Analysis: Enables matter-level profitability assessment
    filter fields: MATTER_ID, MATTER_NUMBER, ATTORNEY_NAME, MATTER_OPEN_DATE, 
    MATTER_STATUS, MATTER_BILLING_METHOD, RESPONSIBLE_ATTORNEY, PRACTICE_AREA, 
    ORIGINATING_ATTORNEY, NON_BILLABLE_HRS, NON_BILLABLE_AMT, FLAT_FEE, TOTAL_HRS, 
    TOTAL_NONBILLABLE_AMT, HOURS_PEC, FLAT_FEE_ALLOCATION1, NON_BILL_AMT_PEC, 
    FLAT_FEE_ALLOCATION2, COLLECTION_TIME_AMT, BILLED_TIME_AMT, PROJECT_MANAGER
    
    Report Fields (in output):
    - MATTER_NUMBER - Matter number
    - MATTER_STATUS - Matter status
    - MATTER_OPEN_DATE - Matter open date
    - AVERAGE_FLAT_FEE - Average billed flat fee per matter
    - AVERAGE_TOTAL_HRS - Average total hours per matter
    - AVERAGE_BILLED_TIME_AMT - Average billed time amount per matter
    - AVERAGE_COLLECTION_TIME_AMT - Average collection time amount per matter 
    - ATTORNEY_NAME - Attorney name
    - TOTAL_NON_BILLABLE_HRS - Total non-billable hours for the attorney on the matter (TimeEntry Category only)
    - TOTAL_NON_BILLABLE_AMT - Total non-billable amount for the attorney on the matter (TimeEntry Category only)
    - TOTAL_FLAT_FEE_ALLOCATION - Total flat fee allocation based on hours proportion for the attorney (TimeEntry Category only)
    """
    return _execute_report_query("Flat Fee Allocation", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_flat_fee_profitability_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool gives you access to Flat Fee Profitability report with optional filters.
    Purpose: Provides detailed flat fee matter profitability analysis showing flat fees collected, hours worked, total charges, and calculated profitability for individual matters, enabling matter-level financial performance assessment and project management tracking.
    Key Features:
    - Matter-focused: Groups metrics by individual matter with detailed attributes
    - Profitability Analysis: Calculates profitability by comparing flat fees to total charges
    - Project Management Integration: Includes project manager assignments
    - Attorney Attribution: Shows both originating and responsible attorneys
    - Comprehensive Details: Covers practice area, matter status, and timeline information
    Key Characteristics:
    - Matter Grouping: One row per matter with all associated details
    - Financial Calculations: Sums flat fees, hours, charges, and profitability
    - Time Entry Focus: Analyzes only time-based flat fee activities
    - Complete Matter View: Includes open/close dates and current status
    - Multi-dimensional Analysis: Enables analysis by practice area, attorney, and project manager
    
    filter fields: MATTER_NAME, MATTER_ID, MATTER_STATUS, MATTER_OPEN_DATE, 
    PRACTICE_AREA, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, MATTER_CLOSE_DATE, 
    FLAT_FEE, HOURS, TOTAL_CHARGE, PROFITABILITY, PROJECT_MANAGER
    calculated fields already present in the report:
    - Profitability = Flat Fee - Total Charge
    Report Fields (in output):
    - PRACTICE_AREA - Practice area name
    - MATTER_NAME - Matter name
    - MATTER_STATUS - Matter status
    - MATTER_OPEN_DATE - Matter open date
    - MATTER_CLOSE_DATE - Matter close date
    - PROJECT_MANAGER - Project manager assigned
    - ORIGINATING_ATTORNEY - Originating attorney
    - RESPONSIBLE_ATTORNEY - Responsible attorney
    - TOTAL_FLAT_FEE - Sum of flat fees per matter
    - TOTAL_HOURS - Sum of hours worked per matter
    - TOTAL_CHARGE - Sum of total charges per matter
    - TOTAL_PROFITABILITY - Sum of profitability per matter
    """
    return _execute_report_query("Flat Fee Profitability", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_percentage_allocation_of_flat_fees_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool gives you acces to Percentage Allocation of Flat Fees report with optional filters.
    Purpose: Provides matter stage-level flat fee analysis showing total flat fee amounts collected for each matter stage, enabling workflow and stage-based financial performance tracking for flat fee matters.
    Key Features:
    - Stage-focused: Groups all metrics by matter stage
    - Flat Fee Only: Analyzes only flat fee billing matters
    - Workflow Analysis: Tracks financial performance by matter stage
    - Stage Performance: Shows flat fee collection by workflow stage
    - Process Monitoring: Enables stage-based revenue tracking
    Key Characteristics:
    - Stage Grouping: One row per matter stage with aggregated flat fees
    - Flat Fee Focus: Uses only billed flat fee transactions
    - Workflow Integration: Links matter stages to financial performance
    - Revenue Tracking: Sums flat fees collected per stage
    - Process Analysis: Enables stage-based efficiency assessment
    
    filter fields: MATTER_ID, STAGE_NAME, MATTER_NUMBER, ATTORNEY_NAME, 
    MATTER_OPEN_DATE, MATTER_STATUS, MATTER_BILLING_METHOD, RESPONSIBLE_ATTORNEY, 
    PRACTICE_AREA, ORIGINATING_ATTORNEY, FLAT_FEE
    
    Report Fields (in output):
    - STAGE_NAME - Matter stage name
    - TOTAL_FLAT_FEE - Sum of flat fees per stage
    """
    return _execute_report_query("Percentage Allocation of Flat Fees", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_flat_fee_profitability_across_matter_types_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This tool give you access to Flat Fee Profitability across different Matter types report with optional filters.
    Purpose: Provides practice area-level flat fee profitability analysis showing total flat fees, hours worked, charges, profitability amounts, and calculated profit margin percentages for each practice area, enabling practice area financial performance comparison and pricing strategy evaluation.
    Key Features:
    - Practice Area Focus: Groups all metrics by practice area for comparison
    - Profitability Analysis: Calculates both absolute profitability and profit margin percentages
    - Comprehensive Metrics: Covers fees, hours, charges, and profitability
    - Profit Margin Calculation: Shows profitability as percentage of total charges
    - Financial Performance: Enables practice area profitability assessment
    Key Characteristics:
    - Practice Area Grouping: One row per practice area with aggregated totals
    - Calculated Profit Margin: Uses CASE statement to avoid division by zero
    - Flat Fee Focus: Analyzes only flat fee billing matters
    - Complete Financial View: Includes all relevant profitability metrics
    - Performance Comparison: Enables cross-practice area analysis
    filter fields: MATTER_NAME, MATTER_ID, MATTER_STATUS, MATTER_OPEN_DATE, 
    PRACTICE_AREA, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, MATTER_CLOSE_DATE, 
    FLAT_FEE, HOURS, TOTAL_CHARGE, PROFITABILITY, PROJECT_MANAGER
    calculated fields already calculated in the report:
    - Profitability = Flat Fee - Total Charge
    - Profit Margin % = (Profitability / Total Charge) * 100
    Report Fields (in output):
    - PRACTICE_AREA - Practice area name
    - TOTAL_FLAT_FEE - Sum of flat fees per practice area
    - TOTAL_HOURS - Sum of hours worked per practice area
    - TOTAL_CHARGE - Sum of total charges per practice area
    - TOTAL_PROFITABILITY - Sum of profitability per practice area
    - PROFIT_MARGIN_PERCENTAGE - Calculated profit margin percentage
    """
    return _execute_report_query("Flat Fee Profitability across different Matter types", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_number_of_flat_fee_matters_closed_per_month_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Number of Flat Fee Matters Closed Per Month report with optional filters.
    Purpose: Provides monthly closed flat fee matter count analysis showing the number of flat fee matters closed each month, enabling monthly completion tracking and workflow performance monitoring for flat fee practice.
    Key Features:
    - Monthly Focus: Groups all metrics by month for trend analysis
    - Closed Matters Only: Analyzes only completed flat fee matters
    - Flat Fee Specific: Focuses exclusively on flat fee billing method
    - Completion Tracking: Monitors matter closure rates by month
    - Workflow Performance: Enables monthly productivity assessment
    Key Characteristics:
    - Monthly Grouping: One row per month with closed matter counts
    - Closed Status Filter: Uses only matters with 'Closed' status
    - Flat Fee Focus: Analyzes only flat fee billing matters
    - Count Aggregation: Sums closed matter counts per month
    - Temporal Analysis: Enables monthly trend identification
    
    filter fields: MATTER_ID, DATES, MONTH, YEAR, OPEN_DATE, CLOSE_DATE, 
    MATTER_NUMBER, DESCRIPTION, STATUS, BILLING_METHOD, CLIENT_NAME, 
    RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, PRACTICE_AREA, CLOSED_MATTERS
    
    Report Fields (in output):
    - MONTH - Month name (e.g., "01 January")
    - TOTAL_CLOSED_MATTERS - Sum of closed flat fee matters per month
    """
    return _execute_report_query("Number of Flat Fee Matters Closed Per Month", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_flat_fee_matter_type_analysis_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This report give you access to Matter Type Analysis report with optional filters.
    Purpose: Provides practice area-level flat fee matter analysis showing open and closed matter counts with calculated average fees per matter, average hours per matter, and average fee per hour for each practice area, enabling practice area efficiency and pricing
    Key Features:
    - Practice Area Focus: Groups all metrics by practice area for comparison
    - Matter Count Tracking: Shows both open and closed flat fee matter counts
    - Average Calculations: Provides calculated averages for key performance indicators
    - Efficiency Metrics: Enables comparison of hours and fees across practice areas
    - Pricing Analysis: Shows average fee per hour by practice area
    Key Characteristics:
    - Practice Area Grouping: One row per practice area with aggregated totals and averages
    - Calculated Averages: Uses CASE statements to avoid division by zero
    - Flat Fee Focus: Analyzes only flat fee billing matters
    - Dual Matter Status: Tracks both open and closed matters
    - Performance Ratios: Calculates efficiency and pricing metrics
    filter fields: MATTER_NUMBER, MATTER_OPEN_DATE, MATTER_CLOSE_DATE, 
    PRACTICE_AREA, MATTER_BILLING_METHOD, MATTER_STATUS, RESPONSIBLE_ATTORNEY, 
    ORIGINATING_ATTORNEY, OPEN_FLAT_FEE_MATTERS, CLOSE_FLAT_FEE_MATTERS, 
    HOURS, FLAT_FEE
    
    Report Fields (in output):
    - PRACTICE_AREA - Practice area name
    - TOTAL_OPEN_FLAT_FEE_MATTERS - Sum of open flat fee matters per practice area
    - TOTAL_CLOSED_FLAT_FEE_MATTERS - Sum of closed flat fee matters per practice area
    - AVERAGE_FEE_PER_CLOSED_MATTER - Calculated average flat fee per closed matter
    - AVERAGE_HOURS_PER_CLOSED_MATTER - Calculated average hours per closed matter
    - AVERAGE_FEE_PER_HOUR - Calculated average fee per hour
    """
    return _execute_report_query("Matter Type Analysis", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_flat_fee_matter_at_risk_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    This report gives you access to Matter At Risk report with optional filters.
    Purpose: Provides individual matter risk assessment showing flat fee amounts, fee thresholds, actual worked fees, over/under budget variances, and calculated risk levels for each matter, enabling proactive matter management and budget monitoring.
    Key Features:
    - Matter-focused: Groups metrics by individual matter with detailed risk analysis
    - Risk Assessment: Calculates risk levels based on actual worked fees vs fee thresholds
    - Budget Monitoring: Shows over/under budget variances for each matter
    - Stage Tracking: Includes matter stage and completion percentage
    - Proactive Management: Enables early identification of at-risk matters
    Key Characteristics:
    - Matter Grouping: One row per matter with all risk assessment metrics
    - Risk Calculation: Categorizes matters as Low Risk or High Risk based on fee thresholds
    - Budget Variance: Shows over/under amounts relative to thresholds
    - Stage Integration: Links matter stages to completion percentages
    - Flat Fee Focus: Analyzes only flat fee billing matters
    filter fields: MATTER_NUMBER, DESCRIPTION, MATTER_STATUS, OPEN_DATE, CLOSE_DATE, 
    PRACTICE_AREA, ORIGINATING_ATTORNEY, RESPONSIBLE_ATTORNEY, FLAT_FEE, 
    ACTUAL_WORKED_FEE, FEE_THRESHOLD, OVER_UNDER, STAGE_NAME, PERCENT_COMPLETE, RISK
    calculated fields:
    - Over/Under = Fee Threshold - Actual Worked Fee
    - Risk Level = Low Risk (if Actual Worked Fee <= Fee Threshold) or High Risk (if Actual Worked Fee > Fee Threshold)
    Report Fields (in output):
    - MATTER_NUMBER - Matter number
    - DESCRIPTION - Matter description
    - TOTAL_FLAT_FEE - Sum of flat fees per matter
    - TOTAL_FEE_THRESHOLD - Sum of fee thresholds per matter
    - TOTAL_ACTUAL_WORKED_FEE - Sum of actual worked fees per matter
    - TOTAL_OVER_UNDER - Sum of over/under budget variance per matter
    - STAGE_NAME - Matter stage name
    - TOTAL_PERCENT_COMPLETE - Sum of completion percentage per matter
    - RISK - Risk level (Low Risk or High Risk)
    """
    return _execute_report_query("Matter At Risk", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)
