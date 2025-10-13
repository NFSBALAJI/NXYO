from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.ai.report_tools.report_tools_common import _execute_report_query

@tool
def get_trust_overview_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Trust Overview report with optional filters.
    
    Purpose:Provide a single-row trust/operating overview: total client count, trust balance, operating balance, unallocated funds, and trust WIP.
    Key features
    - Firm-wide rollup; no grouping.
    - Combines client count from trust transactions with account balances.
    - Reflects current balances; outputs one set of totals.
    Key characteristics
    - Client Count is distinct clients from trust transaction data.
    - Trust/Operating balances are summed from bank accounts.
    - Unallocated Funds and Trust WIP are fixed to 0 with the current view.
    - Monetary values are totals in system currency.
    Available fields: CLIENT_COUNT, TRUST_BAL, OPERATING_BAL, UNALLOCATED_FUNDS, TRUST_WIP
    
    Report fields
    - Client Count: Distinct number of clients with trust activity in scope.
    - Trust Balance: Sum of balances for trust accounts.
    - Operating Balance: Sum of balances for operating accounts.
    - Unallocated Funds: Fixed 0 (not calculated in this view).
    - Trust WIP: Fixed 0 (not calculated in this view).
    """
    return _execute_report_query("Trust Overview", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_trust_shortfall_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Trust Shortfall report with optional filters.
    
    Purpose: Identify potential trust shortfalls at the matter level by comparing each matter’s trust balance against its outstanding AR and WIP.
    Key features
    - Groups by Matter Number, Date, and Originating Attorney.
    - Sums Outstanding AR, WIP, and Trust Balance per group.
    - Derives Trust Coverage = Trust Balance − Outstanding AR − WIP.
    Key characteristics
    - Outstanding AR reflects due invoice amounts per matter.
    - WIP includes unbilled/draft items (excludes flat-rate where flagged).
    - Trust balance is summed per matter across trust accounts.
    - Trust Coverage is a fixed derivation and can be negative (shortfall) or positive (surplus).
    - Monetary values are in system currency.
    Available fields: DATES, YEAR, MONTH, MATTER_ID, MATTER_NUMBER, MATTER_DESCRIPTION, 
    MATTER_STATUS, MATTER_BILLING_METHOD, CUSTOMER_NAME, PRACTICE_AREA, 
    RESPONSIBLE_ATTORNEY, ORIGINATING_ATTORNEY, MATTER_TRUST_BALANCE, 
    INVOICE_AMOUNT, WIP_AMOUNT
    
    Report fields
    - Matter Number: Grouping key.
    - Date: Matter open date associated with the row.
    - Originating Attorney: Attorney associated with the matter.
    - Outstanding AR: Sum of due invoice amounts for the group.
    - WIP Amount: Sum of unbilled/draft amounts (non–flat-rate).
    - Matter Trust Balance: Sum of trust balances for the group.
    - Trust Coverage: Trust Balance − Outstanding AR − WIP.
    """
    return _execute_report_query("Trust Shortfall", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_trust_aging_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Trust Aging Report with optional filters.
    
    Purpose: Show trust-backed AR aging by matter and client, summarizing aging bucket amounts and due totals alongside the average matter trust balance.
    Key features
    - Groups by Customer, Matter ID, and Matter Number.
    - Sums aging buckets and total due; uses average trust balance per group.
    - Includes only trust-kind invoices in awaiting payment with non-zero trust balance.
    Key characteristics
    - Aging buckets derive from due days; amounts roll into Current, 1–30, 31–60, 61–90, 91+.
    - “Average Trust Balance” avoids double-counting when multiple rows exist per matter.
    - Values reflect point-in-time status; monetary figures in system currency.
    
    Available fields: MATTER_ID, MATTER_NUMBER, MATTER_DESCRIPTION, MATTER_STATUS, 
    MATTER_OPEN_DATE, MATTER_CLOSE_DATE, MATTER_TYPE, RESPONSIBLE_ATTORNEY, 
    ORIGINATING_ATTORNEY, PRACTICE_AREA, INVOICE_ID, INVOICE_NUMBER, INVOICE_DATE, 
    DUE_DATE, INVOICE_STATUS, INVOICE_KIND, CUSTOMER_NAME, INVOICE_AMOUNT, PAID, 
    THRESHOLD_AMOUNT, DUE_AMOUNT, DUE_DAYS, DAYSCURRENT, DAYS1_30, DAYS31_60, 
    DAYS61_90, DAYS91PLUS, TRUST_BALANCE
    
    Report fields
    - Customer Name: Client associated with the matter.
    - Matter ID: Unique matter identifier.
    - Matter Number: Display matter identifier.
    - Average Trust Balance: Mean trust balance across rows in the group.
    - Current Due Amount: Sum where aging days ≤ 0.
    - 1–30 Days Due Amount: Sum where 1–30 days past due.
    - 31–60 Days Due Amount: Sum where 31–60 days past due.
    - 61–90 Days Due Amount: Sum where 61–90 days past due.
    - 91+ Days Due Amount: Sum where > 90 days past due.
    - Total Due Amount: Sum of all outstanding amounts for the group.
    """
    return _execute_report_query("Trust Aging Report", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)
