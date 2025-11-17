from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from typing_extensions import Annotated
from backend.ai.report_tools.report_tools_common import _execute_report_query

@tool
def get_firm_level_accounts_receivable_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Firm Level Accounts Receivable report with optional filters.
    
    Purpose:Provide a firm-level Accounts Receivable (AR) aging summary as total outstanding amounts in fixed aging buckets, based on invoice-level outstanding balances, limited to invoices in the awaiting_payment state.

    Key features
    - Aged AR totals across fixed buckets: Current, 1-30, 31-60, 6190, 91+ days.
    - Grand total as the sum of all bucket totals.
    - Outstanding-only: Excludes fully paid invoices (ROUND(TOTAL_DUE, 0) != 0).
    - Null-safe calculations via NVL(...).
    - Filterable on view fields (e.g., client, matter, attorneys, practice area, invoice), while output remains aggregated bucket totals.
    Key characteristics
    - Source scope: Only invoices whose state is awaiting_payment (from ar_invoice_details).
    - Outstanding definition: Line-level outstanding computed as LINE_INVOICED - LINE_PAID, rolled up to invoice (TOTAL_DUE).
    - Aging basis: Buckets determined by DUE_DAYS = ROUND(SYSDATE - INVOICE_DATE, 0) (per the note in the view).
    - Bucket rules (fixed):
    - DAYSCURRENT: DUE_DAYS <= 0
    - DAYS1_30: 1 ≤ DUE_DAYS ≤ 30
    - DAYS31_60: 31 ≤ DUE_DAYS ≤ 60
    - DAYS61_90: 61 ≤ DUE_DAYS ≤ 90
    - DAYS91PLUS: DUE_DAYS > 90
    - Null handling: Missing amounts treated as 0 via NVL(...).
    - Deduplication: Report uses aggregate sums from EZX_LAW_AR_AGING; output is one row of totals.

    Available fields: MATTER_ID, CUSTOMER_NAME, PRACTICE_AREA, MATTER_NAME, ORIGINATING_ATTORNEY, 
    RESPONSIBLE_ATTORNEY, INVOICE_NUMBER, INVOICE_TOTAL, INVOICE_MATTER_TOTAL, TAX_AMOUNT, DUE_DATE, 
    INVOICE_PAID, INVOICE_MATTER_PAID, CREDITS_ISSUED, DUE_AMOUNT, DUE_DAYS, TOTAL_DUE, DAYSCURRENT, 
    DAYS1_30, DAYS31_60, DAYS61_90, DAYS91PLUS, BUCKET
    
    Report fields
    - DAYSCURRENT: Total outstanding where DUE_DAYS <= 0 (current bucket).
    - DAYS1_30: Total outstanding aged 1-30 days.
    - DAYS31_60: Total outstanding aged 31-60 days.
    - DAYS61_90: Total outstanding aged 61-90 days.
    - DAYS91PLUS: Total outstanding aged 91+ days.
    - TOTAL_OUTSTANDING: Grand total = DAYSCURRENT + DAYS1_30 + DAYS31_60 + DAYS61_90 + DAYS91PLUS (fixed calculation).
    """
    return _execute_report_query("Firm Level Accounts Receivable", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_accounts_receivable_aging_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Accounts Receivable Aging report with optional filters.
    Purpose:Provide customer-wise AR aging totals, aggregating outstanding amounts into standard aging buckets for each customer based on applied filters.
    Key features
    - Aggregates outstanding balances into five aging buckets per customer: Current, 1-30, 31-60, 61-90, 91+ days.
    - Includes only invoices currently awaiting payment and with non-zero outstanding balance.
    - Output is one row per customer with bucket totals and a grand total.
    Key characteristics
    - Aging buckets are determined by the view's aging-days logic (current date versus invoice/due date as defined in the view).
    - Fully paid invoices are excluded.
    - “Total Outstanding AR” per customer is a fixed derivation: it always equals the sum of the five buckets.
    - Monetary values reflect your system's currency.
    Available fields: MATTER_ID, CUSTOMER_NAME, PRACTICE_AREA, MATTER_NAME, ORIGINATING_ATTORNEY, 
    RESPONSIBLE_ATTORNEY, INVOICE_NUMBER, INVOICE_TOTAL, INVOICE_MATTER_TOTAL, TAX_AMOUNT, DUE_DATE, 
    INVOICE_PAID, INVOICE_MATTER_PAID, CREDITS_ISSUED, DUE_AMOUNT, DUE_DAYS, TOTAL_DUE, DAYSCURRENT, 
    DAYS1_30, DAYS31_60, DAYS61_90, DAYS91PLUS, BUCKET
    
    Report fields
    - C1 - Name of the client/customer for the invoice
    - C2 - Name of the matter associated with the invoice
    - C3 - Attorney responsible for managing the matter
    - C4 - Attorney who originated the matter
    - C5 - Unique invoice identifier
    - C6 - Earliest invoice date for this invoice number
    - C7 - Payment due date for the invoice
    - SUM(DAYSCURRENT) - Total outstanding amount that is current (0 or negative days overdue)
    - SUM(DAYS1_30) - Total outstanding amount overdue by 1-30 days
    - SUM(DAYS31_60) - Total outstanding amount overdue by 31-60 days
    - SUM(DAYS61_90) - Total outstanding amount overdue by 61-90 days
    - SUM(DAYS91PLUS) - Total outstanding amount overdue by more than 90 days
    - Total Outstanding - Sum of all aging buckets (DAYSCURRENT + DAYS1_30 + DAYS31_60 + DAYS61_90 + DAYS91PLUS)
    """
    return _execute_report_query("Accounts Receivable Aging", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_outstanding_amount_by_clients_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Outstanding Amount by Clients report with optional filters.
    
    Purpose: Customer-wise AR summary showing total invoiced, paid, and outstanding amounts for invoices awaiting payment, based on applied filters.
    Key features
    - Aggregates at customer level: total invoiced, total paid, and total due.
    - Excludes fully paid invoices; only awaiting-payment items are considered.
    - Single grouping: one row per customer reflecting current filters.
    Key characteristics
    - Totals reflect point-in-time amounts from the filtered view.
    - “Total Due” is not fixed; it changes with filters and equals sum of outstanding per customer.
    - Currency and rounding follow system defaults.
    - No fixed-value columns.
    Available fields: MATTER_ID, CUSTOMER_NAME, PRACTICE_AREA, MATTER_NAME, ORIGINATING_ATTORNEY, 
    RESPONSIBLE_ATTORNEY, INVOICE_NUMBER, INVOICE_TOTAL, INVOICE_MATTER_TOTAL, TAX_AMOUNT, DUE_DATE, 
    INVOICE_PAID, INVOICE_MATTER_PAID, CREDITS_ISSUED, DUE_AMOUNT, DUE_DAYS, TOTAL_DUE, DAYSCURRENT, 
    DAYS1_30, DAYS31_60, DAYS61_90, DAYS91PLUS, BUCKET
    
    Report fields
    - Customer Name: Grouping key; client associated with the invoices.
    - Total Invoiced: Sum of invoice amounts for the customer within filters.
    - Total Paid: Sum of payments applied to those invoices.
    - Total Due: Sum of outstanding amounts (invoiced minus paid) for the customer.
    """
    return _execute_report_query("Outstanding Amount by Clients", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_outstanding_amount_by_practice_area_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Outstanding Amount by Practice Area report with optional filters.
    
    Purpose: Provide practice-area-by-customer AR totals for invoices awaiting payment, summarizing total invoiced, total paid, and total due per practice area and customer.
    Key features
    - Groups by practice area and customer; one row per (Practice Area, Customer).
    - Sums three metrics: invoiced, paid, and due.
    - Excludes fully paid items; only awaiting-payment invoices with non-zero outstanding are included.
    - Filters from the view adjust the grouped totals.
    Key characteristics
    - “Total Due” equals “Total Invoiced − Total Paid” within the applied filters.
    - Point-in-time rollup; amounts reflect current outstanding balances.
    - If practice area is missing, it appears as “N/A”.
    - Currency/rounding follow system defaults; no fixed totals beyond the group sums.

    Key highlights: Shows invoice-level AR details with aging buckets (Current, 1-30, 31-60, 61-90, 91+ days) grouped by practice area, calculates due amounts and days overdue from invoice date, and provides comprehensive matter-level breakdown with attorney assignments. 
    Available fields: MATTER_ID, CUSTOMER_NAME, PRACTICE_AREA, MATTER_NAME, ORIGINATING_ATTORNEY, 
    RESPONSIBLE_ATTORNEY, INVOICE_NUMBER, INVOICE_TOTAL, INVOICE_MATTER_TOTAL, TAX_AMOUNT, DUE_DATE, 
    INVOICE_PAID, INVOICE_MATTER_PAID, CREDITS_ISSUED, DUE_AMOUNT, DUE_DAYS, TOTAL_DUE, DAYSCURRENT, 
    DAYS1_30, DAYS31_60, DAYS61_90, DAYS91PLUS, BUCKET
    
    Report fields
    - Practice Area: Practice grouping for the customer’s invoices; shows “N/A” when unavailable.
    - Customer Name: The client/customer; the second grouping key.
    - Total Invoiced: Sum of invoice amounts for the group.
    - Total Paid: Sum of payments applied within the group.
    - Total Due: Sum of outstanding amounts for the group.
    """
    return _execute_report_query("Outstanding Amount by Practice Area", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)

@tool
def get_accounts_receivable_aging_details_report(filters: str = '', aggregation_instructions: str = '', ordering_instructions: str = '', limit_instructions: str = '', state: Annotated[dict, InjectedState]=None):
    """
    Return rows from the Accounts Receivable Aging Details report with optional filters.
    Purpose: Invoice-level AR aging breakdown by customer, matter, and attorneys, showing aging bucket amounts and total outstanding for each invoice that is still awaiting payment.
    Key features
    - One row per invoice with context: customer, matter, responsible and originating attorneys, invoice/date/due date.
    - Sums aging amounts into five standard buckets plus a total.
    - Excludes fully paid/zero-balance items; only awaiting-payment invoices are included.
    - Results change based on filters applied on the underlying view fields.
    Key characteristics
    - Aging buckets are derived from the view’s aging-days logic (based on its invoice/due date calculation).
    - “Total Outstanding AR” is fixed as the sum of the five bucket amounts.
    - Currency/rounding follow system defaults.
    - Practice area in the view may be used as a filter but is not a report column here.
    Available fields: MATTER_ID, CUSTOMER_NAME, PRACTICE_AREA, MATTER_NAME, ORIGINATING_ATTORNEY, 
    RESPONSIBLE_ATTORNEY, INVOICE_NUMBER, INVOICE_TOTAL, INVOICE_MATTER_TOTAL, TAX_AMOUNT, DUE_DATE, 
    INVOICE_PAID, INVOICE_MATTER_PAID, CREDITS_ISSUED, DUE_AMOUNT, DUE_DAYS, TOTAL_DUE, DAYSCURRENT, 
    DAYS1_30, DAYS31_60, DAYS61_90, DAYS91PLUS, BUCKET
    
    Report fields
    - Customer Name: Client associated with the invoice.
    - Matter Name: Matter tied to the invoice.
    - Responsible Attorney: Attorney responsible for the matter/invoice.
    - Originating Attorney: Attorney who originated the matter.
    - Invoice Number: Unique invoice identifier.
    - Invoice Date: Posted date for the invoice (uses the earliest date when multiple exist).
    - Due Date: Payment due date for the invoice.
    - Current Due Amount: Sum of outstanding amounts with aging days ≤ 0 for the invoice.
    - 1–30 Days Due Amount: Sum where aging days are between 1 and 30.
    - 31–60 Days Due Amount: Sum where aging days are between 31 and 60.
    - 61–90 Days Due Amount: Sum where aging days are between 61 and 90.
    - 91+ Days Due Amount: Sum where aging days > 90.
    - Total Outstanding AR: Fixed as the sum of the five bucket columns above.
    """
    return _execute_report_query("Accounts Receivable Aging Details", filters, state, aggregation_instructions, ordering_instructions, limit_instructions)
