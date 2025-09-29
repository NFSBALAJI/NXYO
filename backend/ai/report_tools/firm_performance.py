from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.ai.report_tools.report_tools_common import _execute_report_query

@tool
def get_firm_performance_key_kpis_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Firm performance Key KPIs report with optional filters.
    
    Purpose: Give a single-row snapshot of firm performance and cash positions with YTD billed/collection vs targets and current Trust/Operating balances and AR outstanding.
    Key features
    - Single snapshot totals; no grouping.
    - YTD targets and actuals for billing and collections.
    - Current Trust, Operating, and AR Outstanding balances.
    Key characteristics
    - Point-in-time snapshot; values come from the latest weekly snapshot/YTD selection.
    - No filters or breakdowns are supported by the underlying view.
    - Totals are single values; summations in the output equal the same single values (fixed).
    
    Available fields: ACTIVITY_DATE, YEAR, MONTH, MATTER_ID, MATTER_NUMBER, MATTER_STATUS, 
    ATTORNEY_NAME, ORIGINATING_ATTORNEY, RESPONSIBLE_ATTORNEY, PRACTICE_AREA, TYPE, 
    ACTIVITY_CATEGORY, BILLABLE_AMOUNT, TIME_HOURS, EMPLOYEE_RATE, EMPLOYEE_COST, 
    GROSS_PROFIT, MATTER_COUNT
    calculated fields: Price of menu Item = Gross Profit / Matter Count
    
    Report fields
    - Billed Target (YTD): Target amount billed year to date.
    - Billed Amount (YTD): Actual billed amount year to date.
    - Operating Balance: Current operating account balance.
    - Collection Amount (YTD): Actual collections year to date.
    - Collection Target (YTD): Target collections year to date.
    - Trust Balance: Current trust account balance.
    - AR Outstanding: Current total outstanding accounts receivable.
    """
    return _execute_report_query("Key KPIs", filters, state)

@tool
def get_firm_performance_as_of_date_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the As of Date report with optional filters.
    Purpose: Provide a KPI snapshot across time horizons (As of Date, Last Week, Month to Date, Year to Date), showing metric name, value, target, and target achievement percentage, with appropriate currency/number formatting.
    Key features
    - Displays period label with correct date range per row.
    - Shows both formatted and raw numeric fields for value and target.
    - Calculates target achievement %; returns 0 when target is 0.
    - Applies currency formatting for monetary metrics; integer formatting otherwise.
    Key characteristics
    - Period label formatting:
    - As of Date: uses end date only.
    - Other horizons: uses start date to end date.
    - Currency formatting applied when NAME contains “Amount” or is one of: Trust Deposit, Average Fees, Trust, Operating, AR Outstanding, Work In Progress.
    - Non-currency metrics are rounded to whole numbers for the formatted columns.
    - Output is row-per-metric within the selected horizon(s).
    Available fields: TRUST, OPERATING, AR_OUSTANDING, BILLED_AMT, BILLED_TARGET, 
    COLLECTION_AMT, COLLECTION_TARGET
    Report fields
    - Period Label: Text label combining the horizon and its date range.
    - ID: Identifier for the metric row.
    - Name: Metric name (e.g., Trust, Operating, AR Outstanding, …).
    - Value (Formatted): Display-formatted value (currency for monetary metrics; otherwise rounded number).
    - Target (Formatted): Display-formatted target (currency for monetary metrics; otherwise rounded number).
    - Value (Raw): Unformatted numeric value.
    - Target (Raw): Unformatted numeric target.
    - Target Achievement %: 0 when target is 0; otherwise (Value / Target) × 100.
    """
    return _execute_report_query("As of Date", filters, state)

@tool
def get_firm_performance_last_week_to_date_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Firm performance Last Week to Date report with optional filters.
    
    Purpose: Show a Last Week KPI snapshot with metric name, value, target, and achievement %, with proper currency/number formatting.
    Key features
    - Only Last Week horizon (fixed); period label shows start–end dates.
    - Both formatted and raw numeric fields for value/target.
    - Target achievement % computed; returns 0 when target is 0.
    Key characteristics
    - Period label includes HTML centering tags and uses Start Date to End Date for Last Week.
    - Currency formatting applied when the metric name contains “Amount” or is one of: Trust Deposit, Average Fees, Trust, Operating, AR Outstanding, Work In Progress.
    - Non-currency metrics are rounded to whole numbers in formatted columns.
    - Output is row-per-metric within Last Week only.
    
    Available fields: ATTRIBUTE, ID, NAME, START_DATE, END_DATE, VALUE, TARGET
    calculated fields: Utilization Rate = Billed Hours ÷ (Attorney Count x Work Hours) x 100.
    Report fields
    - Period Label: Text/HTML label: “Last Week: <Start Date> to <End Date>”.
    - ID: Identifier for the metric row.
    - Name: KPI name (e.g., Trust, Operating, AR Outstanding, etc.).
    - Value (Formatted): Display-formatted value (currency or rounded integer).
    - Target (Formatted): Display-formatted target (currency or rounded integer).
    - Value (Raw): Unformatted numeric value.
    - Target (Raw): Unformatted numeric target.
    - Target Achievement %: 0 if Target is 0; else (Value / Target) × 100.
    """
    return _execute_report_query("Last Week to Date", filters, state)

@tool
def get_firm_performance_month_to_date_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Firm performance Month to Date report with optional filters.
    Purpose : Present a Month to Date KPI snapshot with metric name, value, target, and achievement %, using appropriate currency/number formatting.
    Key features
    - Fixed to Month to Date; period label shows start–end dates for the month.
    - Shows both formatted and raw numeric value/target.
    - Computes achievement %; returns 0 when target is 0.
    Key characteristics
    - Period label: “Month to Date: <Start Date> to <End Date>”.
    - Currency formatting when the metric name contains “Amount” or is one of: Trust Deposit, Average Fees, Trust, Operating, AR Outstanding, Work In Progress.
    - Non-currency metrics are rounded in formatted columns.
    - One row per KPI within Month to Date.
    
    Available fields: ATTRIBUTE, ID, NAME, START_DATE, END_DATE, VALUE, TARGET
    calculated fields: Utilization Rate = Billed Hours ÷ (Attorney Count x Work Hours) x 100.
    Report fields
    - Period Label: Text/HTML label combining horizon and date range.
    - ID: Identifier for the KPI row.
    - Name: KPI name (e.g., Work In Progress, Total Billed Amount, Total Collection Amount, Billable/Non-Billable/Total Activity Hours, Leads, Leads by Referral, Realization Rate, Billable Utilization Rate).
    - Value (Formatted): Display-formatted value (currency for monetary metrics; rounded integer otherwise).
    - Target (Formatted): Display-formatted target (currency for monetary metrics; rounded integer otherwise).
    - Value (Raw): Unformatted numeric value.
    - Target (Raw): Unformatted numeric target.
    - Target Achievement %: 0 if Target is 0; else (Value / Target) × 100.
    """
    return _execute_report_query("Month to Date", filters, state)

@tool
def get_firm_performance_ytd_productive_hours_by_user_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Firm performance YTD Productive Hours by User report with optional filters.
    
    Purpose: Provide attorney-wise workload totals, splitting billable vs non-billable hours, plus a derived total, adjustable by filters from the activity view.
    Key features
    - Groups by attorney; one row per ATTORNEY_NAME.
    - Sums billable hours, non-billable hours, and a derived total (billable + non-billable).
    - Respects filters on activity/matter/attorney/time attributes from the view.
    Key characteristics
    - Billable hours exclude flat-rate time and include only billable work types 1.
    - Non-billable hours include hours marked as non-billable (time entries only).
    - Expense quantities are not part of hours.
    - “Total Hours” is a fixed derivation: always equals Billable + Non‑Billable.
    
    Available fields: ATTORNEY_NAME, ATTORNEY_ID, YEAR, ACTIVITY_DATE, MATTER_ID, MATTER_NUMBER, 
    ACTIVITY_ID, MATTER_DESCRIPTION, MATTER_STATUS, MATTER_OPEN_DATE, MATTER_CLOSE_DATE, 
    DESCRIPTION, CUSTOMER_NAME, ACTIVITY_CATEGORY, RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, 
    MATTER_BILLING_METHOD, PRACTICE_AREA, TYPE, RATE, TOTAL_HRS, TIME_ENTRY_HOURS, 
    FLAT_TIME_ENTRY_HOURS, EXPENSE_ENTRY_QTY, TOTAL, BILLABLE_HOURS, BILLABLE_AMT, WIP_AMT, 
    WIP_HRS, NON_BILLABLE_AMT, NON_BILLABLE_HRS, BILLED_AMT, BILLED_HRS
    
    Report fields
    - Attorney Name: Grouping key.
    - Billable Hours: Sum of billable time-entry hours (excludes flat-rate) 1.
    - Non-Billable Hours: Sum of non-billable time-entry hours.
    - Total Hours: Fixed as Billable Hours + Non‑Billable Hours.
    """
    return _execute_report_query("YTD Productive Hours by User", filters, state)

@tool
def get_firm_performance_by_activity_type_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Firm Performance by Activity Type report with optional filters.
    
    Summarize activity economics by billing class, showing totals before/after discounts and time-entry hours (excluding flat-rate), grouped by billing status.
    Key features
    - Groups rows by a derived billing class: BILLABLE (BILLED/UNBILLED/DRAFT) vs NON-BILLABLE, and by detailed TYPE.
    - Sums monetary totals both before discounts and after discounts.
    - Sums time-entry hours excluding flat-rate entries.
    Key characteristics
    - BILLABLE class is fixed: TYPE in (BILLED, UNBILLED, DRAFT) → BILLABLE; all other TYPE → NON-BILLABLE.
    - Totals reflect current filters from the view; no additional grouping beyond billing class and TYPE.
    - Time hours include only ENTRY_CATEGORY = 'TimeEntry' with FLAT_RATE = 0 (flat-rate time is excluded).
    - Monetary values are summed in report currency.
    Available fields: INVOICE_YEAR, INVOICE_MONTH, TYPE, INVOICE_TYPE, ACTIVITY_ID, 
    INVOICE_NUMBER, INVOICE_LINE_NUMBER, MATTER_ID, MATTER_NUMBER, MATTER_DESCRIPTION, 
    STATUS, MATTER_STATUS, MATTER_BILLING_METHOD, MATTER_OPEN_DATE, MATTER_CLOSE_DATE, 
    INVOICE_DATE, ACTIVITY_DATE, ACTIVITY_DATE2, DESCRIPTION, CUSTOMER_ID, CUSTOMER_NAME, 
    ROUND_QTY_HRS, RATE, FLAT_RATE, NON_BILLABLE, TOTAL, TOTAL_WITHOUT_DISCOUNT, 
    TAX_AMOUNT, PRIMARY_TAX, SECONDARY_TAX, DISCOUNT_AMOUNT, LINE_DISCOUNT, INVOICE_DISCOUNT, 
    NON_BILLABLE_TOTAL, STATE, ATTORNEY_ID, ATTORNEY_NAME, PAID, PAID_AT, DUE_DATE, 
    PAID_YEAR, PAID_MONTH, PAID_QTR, ENTRY_CATEGORY, ENTRY_TYPE, PRACTICE_AREA, 
    RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, SOURCE, ACTIVITY_CATEGORY, CATEGORY_TYPE, EXCLUDE_FLAG
    
    Report fields
    - Billing Class: Fixed derivation from TYPE (BILLABLE if TYPE in BILLED/UNBILLED/DRAFT; else NON-BILLABLE).
    - Type: Detailed billing status (e.g., BILLED, UNBILLED, DRAFT, NON-BILLABLE).
    - Total (Pre-Discount): Sum of totals before discounts.
    - Total (After Discount): Sum of totals after discounts are applied.
    - Time Hours (Non‑Flat): Sum of ROUND_QTY_HRS where ENTRY_CATEGORY = 'TimeEntry' and FLAT_RATE = 0.
    """
    return _execute_report_query("Firm Performance by Activity Type", filters, state)

@tool
def get_firm_performance_average_hours_spend_on_each_matter_report(filters: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Average Hours Spend on Each Matter report with optional filters.
    
    Purpose: Matter-level workload summary showing total billable hours, billed hours, and a derived hours ratio per matter number.
    Key features
    - One row per matter number.
    - Sums billable time-entry hours (excludes flat‑rate) and billed time-entry hours.
    - Derived Hours Ratio = Billable Hours ÷ Billed Hours; if billed hours = 0, returns Billable Hours instead.
    Key characteristics
    - Billable Hours include only billable types (BILLED/UNBILLED/DRAFT) and exclude flat‑rate time; non‑time entries are excluded 1.
    - Billed Hours include only time-entry hours with TYPE = BILLED.
    - Filters from the view (e.g., dates, attorneys, practice area, status, matter number) adjust the aggregated hours.
    - Open/closed counts exist in the view but are not reported here.
    Available fields: YEAR, MONTH, DATES, MATTER_NUMBER, ORIGINATING_ATTORNEY, PRACTICE_AREA, 
    STATUS, OPEN_CNT, CLOSE_CNT, BILLABLE_HOURS, BILLED_HOURS
    
    Report fields
    - Matter Number: Identifier used for grouping.
    - Billable Hours: Sum of billable time-entry hours, excluding flat‑rate 1.
    - Billed Hours: Sum of time-entry hours that were billed.
    - Hours Ratio: Billable Hours ÷ Billed Hours; if Billed Hours = 0, equals Billable Hours.
    """
    return _execute_report_query("Average Hours Spend on Each Matter", filters, state)
