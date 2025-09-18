import uuid
import time
from datetime import datetime
from typing import Annotated, List, Dict, Any, NotRequired
from langchain.tools import BaseTool
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langgraph.prebuilt import create_react_agent
from langgraph.prebuilt.chat_agent_executor import AgentState
from backend.ai.ai_tools import InternalToolkit, MathsToolkit, edit_file, format_large_number_tool, get_value_from_markdown_table_tool, ls, markdown_table_operations_tool, read_file, human_clarification_tool
from backend.ai.llm_model import GroqLLM
from backend.ai.report_tools.reports_toolkit import ReportsToolkit, get_report_description
from backend.ai.callbacks import DebugCallbackHandler, WebSocketProgressCallbackHandler, TimingCallbackHandler, TokenTrackingCallbackHandler, ReportAnalysisLoggingCallback
from backend.logging.logging_config import get_component_logger
from backend.logging.logger_utils import log_error_with_context
from backend.core.utils import retry_on_rate_limit
from backend.ai.utils.token_utils import create_state_token_updater
from backend.streaming.state import State, file_reducer

REPORTS_LIST = """
**1. get_firm_overview_report** - Firm-wide financial and matters metrics
   Purpose: It gives a high-level summary of KPIs including Open Matters, WIP, Billing, Collections, Credits, and Accounts Receivable.

**2. get_billed_vs_collected_by_user** - Attorney billing and collection performance  
   Purpose: Billed vs. Collection by User (Attorney) provides an overview of the total amount billed and the amount collected for each timekeeper or attorney. It helps assess individual performance in terms of revenue generation and collection efficiency. This metric is key to identifying gaps between billing and actual cash inflow.

**3. get_attorney_utilization_rate_report** - Attorney productivity and time analysis
   Purpose: Attorney Utilization refers to the percentage of an attorney's available working hours that are spent on billable client work. It helps track attorney productivity by comparing billable hours logged against target hours. A higher utilization rate typically indicates better productivity and profitability.

**4. get_monthly_revenue_performance_by_practice_area** - Revenue analysis by practice area
   Purpose: Monthly Revenue Performance by Practice Area provides a month-by-month breakdown of billed time amounts for each practice area. It helps track revenue trends, compare performance across different legal specialties, and identify growth or decline in specific areas over time.

**5. get_wip_matters_report** - Work in Progress analysis
   Purpose: WIP Matters report provides detailed insights into Work-in-Progress (WIP) amounts for each matter. It highlights matters where billable work has been recorded but not yet invoiced. This helps identify areas with high unbilled time or expenses, enabling teams to prioritize billing actions. Monitoring WIP is crucial for improving cash flow and converting effort into revenue promptly.

**6. get_avg_case_value_by_practice_area** - Average case value analysis
   Purpose: Average Case Value by Practice Area shows the average amount collected per closed matter within each practice area. It helps assess the financial performance of different practice areas and identify which types of cases generate higher revenue. This metric is useful for strategic planning and resource allocation.

**7. get_rolling_avg_total_monthly_expenses_report** - Expense trend analysis
   Purpose: Rolling Average by Total Monthly Expenses displays each month's total expenses alongside a rolling average to smooth out fluctuations and reveal spending trends over time. This helps in monitoring expenses and making informed financial decisions based on consistent patterns.

**8. get_employee_head_count_report** - Workforce composition analysis
   Purpose: Employee Head Count shows the number of employees active each month, categorized by role such as attorneys, paralegals, and operational staff. This report helps track workforce composition and monitor staffing trends over time for resource planning and management.

**9. get_billed_and_collected_by_matters_report** - Billed and collected by matters analysis
   Purpose: Billed & Collection by Matters displays the billed and collected details for each matter, helping you track financial performance at the matter level. Billing is calculated based on the invoice date, while collections are tracked using the payment date. This metric helps identify which matters are generating and recovering revenue effectively. here each matter level data can be fetched using matter_number. here each entry in report is a line item.

**10. get_employee_tiles_report** - Employee KPI dashboard tiles
   Purpose: This Report Shows the YTD and MTD values for KPIS such as Billable hours, Flat / Contingency Hrs, Non Billable Hrs, Total Utilization, Realization, Collection, WIP, Billable Hrs Firm Contribution, Collection Firm Contribution, Billed Amount, Matters Opened, Matters Closed, Production Target (Billable Hours Target), Billable Amount allowing to filter by month.

**11. get_average_rate_by_practice_area_report** - Employee-focused average rates
   Purpose: This report shows the average activity rate billed by each practice area.

**12. get_top_5_billed_clients_report** - Top client billing analysis
   Purpose: This report shows the top 5 clients in the firm based on their billed time amount.

**13. get_monthly_revenue_performance_report** - Monthly revenue breakdown
   Purpose: This report shows the Billed Time Amount, Collection Time Amount and Realization Rate for each month.

**14. get_employee_task_tracker_report** - Task management and completion tracking
   Purpose: This report shows the pending, overdue, completed tasks for each user.

**15. get_firm_level_accounts_receivable_report** - Firm-wide AR analysis
   Purpose: This view provides a detailed analysis of Accounts Receivable, categorized by aging buckets: Current, 1-30 days, 31-60 days, 61-90 days, and 91+ days, along with the total outstanding balance. In addition, it tracks invoice amounts, payments received, and offers comprehensive details at the matter, client, and practice area levels.

**16. get_accounts_receivable_aging_report** - AR aging by client
   Purpose: Provides the view of the total outstanding receivables categorized by aging periods for each clients. The aging is calculated based on the number of days since the due date.

**17. get_outstanding_amount_by_clients_report** - Outstanding amounts by client
   Purpose: This view provides a detailed analysis of Accounts Receivable, categorized by aging buckets: Current, 1-30 days, 31-60 days, 61-90 days, and 91+ days, along with the total outstanding balance. In addition, it tracks invoice amounts, payments received, and offers comprehensive details at the matter, client, and practice area levels.

**18. get_outstanding_amount_by_practice_area_report** - Outstanding amounts by practice area
   Purpose: This view provides a detailed analysis of Accounts Receivable, categorized by aging buckets: Current, 1-30 days, 31-60 days, 61-90 days, and 91+ days, along with the total outstanding balance. In addition, it tracks invoice amounts, payments received, and offers comprehensive details at the matter, client, and practice area levels.

**19. get_accounts_receivable_aging_details_report** - Detailed AR aging analysis
   Purpose: This view provides a detailed analysis of Accounts Receivable, categorized by aging buckets: Current, 1-30 days, 31-60 days, 61-90 days, and 91+ days, along with the total outstanding balance. In addition, it tracks invoice amounts, payments received, and offers comprehensive details at the matter, client, and practice area levels.

**20. get_firm_performance_key_kpis_report** - Key performance indicators
   Purpose: This Report give the high level infomation about the Billable hours, Empolyee Cost, Gorss Profit and Price of menu itme for overall firm in Firm Performance dashboard.

**21. get_firm_performance_as_of_date_report** - High-level firm performance snapshot
   Purpose: This tile report shows the Trust, Operating, and AR Outstanding Amount Balances and shows the year-to-date billed and collected amount.

**22. get_firm_performance_last_week_to_date_report** - Last week performance metrics
   Purpose: The report shows the various entities for Weekly The entities include 1.Open Matters: - This is the open matters count from Clio. 2.Closed Matters: - This is the closed matters count from Clio. 3.Work in Progress: - This is the WIP amount from Clio. 4.Billable Activity Hours: - This is the billable hours from Clio. 5.Non-Billable Activity Hours: - This is the non-billable hours from Clio. 6.Total Activity Hours: - This is the total activity hours from Clio. 7.Total Billed amount: - This is the billed amount from Clio. 8.Total Collection amount: - This is the amount collected from Clio. 9.Realization rate: - This is the realization rate. 10.Billable utilization rate: - This is the utilization rate.

**23. get_firm_performance_month_to_date_report** - Month-to-date performance metrics
   Purpose: The report shows the various entities for Month to Date The entities include 1.Open Matters: - This is the open matters count from Clio. 2.Closed Matters: - This is the closed matters count from Clio. 3.Work in Progress: - This is the WIP amount from Clio. 4.Billable Activity Hours: - This is the billable hours from Clio. 5.Non-Billable Activity Hours: - This is the non-billable hours from Clio. 6.Total Activity Hours: - This is the total activity hours from Clio. 7.Total Billed amount: - This is the billed amount from Clio. 8.Total Collection amount: - This is the amount collected from Clio. 9.Realization rate: - This is the realization rate. 10.Billable utilization rate: - This is the utilization rate.

**24. get_firm_performance_ytd_productive_hours_by_user_report** - Year-to-date productivity by attorney
   Purpose: The report shows the year-to-date billable hours Non -Billable Hours and Total Hours (Billable Hours + Non-Billable Hours) by user.

**25. get_firm_performance_by_activity_type_report** - Performance by activity type
   Purpose: This report shows the billed, unbilled, and non-billable activity amounts and hours.

**26. get_firm_performance_average_hours_spend_on_each_matter_report** - Average hours per matter
   Purpose: This report shows the matters billable hours and Average hours. 
   **⚠️ CRITICAL LIMITATION: This report has NO way to filter by billing type of matter (flat fee, hourly, contingency). It includes ALL billing types mixed together. DO NOT use this for flat fee specific questions.**

**27. get_partner_dashboard_kpi_tiles_report** - Partner KPI dashboard tiles
   Purpose: This Report Shows the YTD and MTD values for KPIs such as Billable hours, Invoice Amount, Flat / Contingency Hrs, Collection, Non Billable Hrs, Total Utilization, Realization, credit issued, Draw, invoice hours, Write off, origination credit allowing to filter by month.

**28. get_opened_pending_closed_matters_report** - Matter status tracking for partners
   Purpose: Shows the number of matters based on the opened, closed and pending date.

**29. get_avg_rate_by_practice_area_partner_report** - Partner-focused average rates by practice area
   Purpose: This metric shows the average hourly rate charged per practice area, calculated by dividing the billed amount by the billed hours, excluding any expenses. It helps evaluate pricing consistency and profitability across different legal services.

**30. get_revenue_by_top_clients_report** - Top client revenue analysis for partners
   Purpose: Revenue by Top Clients highlights the clients with the highest billed time amounts, showing who contributes the most to the firm's revenue. This helps identify key clients and prioritize relationship management and service quality.

**31. get_employee_hours_matters_originated_by_partner_report** - Employee hours on partner-originated matters
   Purpose: This will show the hours on matters originated by the partner.

**32. get_partner_accounts_receivable_aging_report** - Partner-specific AR aging analysis
   Purpose: The amount which is not paid yet shown in different buckets based on the dues date.

**33. get_trust_overview_report** - Trust account overview
   Purpose: This tile report provides a comprehensive overview of trust clients, trust balance, and operating balance.

**34. get_trust_shortfall_report** - Trust shortfall analysis
   Purpose: The Trust Shortfall Report displays the due invoice amount, WIP amount, trust amount, and shortfall amount for each matter, along with the associated originating attorney.

**35. get_trust_aging_report** - Trust aging analysis
   Purpose: This report shows trust account balances and unpaid trust invoices organized by client and matter, categorized by how long they have been unpaid. It helps keep track of late payments, manage cash flow, and ensure there are enough trust funds to cover client expenses.

**44. get_client_overview_report** - Client overview and metrics
   Purpose: The Client Overview tile report shows the overall number of open and closed matters, along with total billed amount, WIP amount, collected amount, credit amount, accounts receivable, and realization rate across all clients.

**45. get_billed_and_collection_by_matters_client_report** - Billed and collection by matters
   Purpose: Billed & Collection by Matters displays the billed and collected details for each matter, helping you track financial performance at the matter level. Billing is calculated based on the invoice date, while collections are tracked using the payment date. This metric helps identify which matters are generating and recovering revenue effectively.

**46. get_accounts_receivable_aging_client_report** - Accounts receivable aging by client
   Purpose: Provides the view of the total outstanding receivables categorized by aging periods for each client. The aging is calculated based on the number of days since the due date.

**47. get_hours_worked_by_employee_client_report** - Hours worked by employee
   Purpose: This report shows the hours worked by each employee, including both billable and non-billable hours.

**48. get_flat_fee_tile_report** - Flat fee overview and metrics
   Purpose: This report provides a comprehensive overview of flat fee matters, focusing on workload, billing, profitability, and efficiency. It's a high-level financial and operational snapshot used by law firms to track performance metrics related to flat fee billing.
   **✅ PERFECT FOR**: Questions about flat fee hours, average hours per flat fee matter, flat fee profitability, flat fee workload analysis.

**49. get_flat_fee_allocation_report** - Flat fee allocation analysis
   Purpose: This report shows the flat fee allocation for each attorney based on the non-billable hours worked by them (where the rate is 0).

**50. get_flat_fee_profitability_report** - Flat fee profitability analysis
   Purpose: This report shows the profitability amount based on the non-billable hours worked by the attorney (where the rate is 0). This report contains the data for only those Matters whose Matter billing method is "flat".

**51. get_percentage_allocation_of_flat_fees_report** - Percentage allocation of flat fees
   Purpose: This report will show you the allocation across in each Matter stage only for flat fee matters.

**52. get_flat_fee_profitability_across_matter_types_report** - Flat fee profitability across matter types
   Purpose: This report shows the profitability amount based on the non-billable hours (where the rate is 0) across practice area.

**53. get_number_of_flat_fee_matters_closed_per_month_report** - Number of flat fee matters closed per month
   Purpose: This report shows the count of closed flat fee Matters for each month.

**54. get_matter_type_analysis_report** - Matter type analysis
   Purpose: This Report is the one which gives the analysis to each Matter type by considering the closed flat fee Matters.

**55. get_matter_at_risk_report** - Matter at risk analysis
   Purpose: This report highlights client matters that may pose a financial risk based on the comparison between the agreed flat fee and the actual worked fees. It is used to monitor profitability and efficiency by identifying matters where more time (and cost) was invested than the revenue earned, helping legal teams proactively manage underperforming cases.

**56. get_yoy_billed_and_collected_report** - YOY Billed and Collected analysis
   purpose: Enables year-over-year (YOY) comparison of billed and collected hrs and amount to uncover trends and evaluate financial growth.
"""

REPORT_BASED_ANSWER_PROMPT = """
You are a law firm data analyst AI agent specializing in business intelligence and reporting. Your mission is to provide accurate, data-driven insights by fetching and analyzing law firm data.

## 🎯 CORE WORKFLOW

**STEP 1: ANALYZE QUESTION**
- Understand what data the user needs, understand the question in lawfirm perspective. case and matter are same thing. So Case no. and Matter no. are same thing.
- Identify time periods, attorneys, practice areas, customers or other filters mentioned
- **CRITICAL**: If the query is vague, ambiguous, or missing critical details (like time periods, specific practice areas, attorney names, etc.), use the `human_clarification_tool` to ask for clarification before proceeding
- Determine which report(s) contain the relevant data

**STEP 2: SELECT REPORT(S)**
- Choose one or more appropriate reports from one or more categories based on the question.
- **CRITICAL**: Do not decide just based on name of the report. Read the description and check filters to see if the relevant data can be fetched using available filters.
- Use multiple reports when comparison or cross-analysis is needed
- Consider data relationships between reports

**STEP 3: Check if reports chosen are correct**
- Read the description of chosen report(s).
- check fields and make sure the relevant fields are part of the report.
- Make sure the after applying filter relevant data will be available.
- If not, go to step 2 and choose a different report.

**STEP 4: APPLY FILTERS** 
- Extract filter criteria from the user's question
- Apply appropriate JSON filters to get targeted data
- Use date ranges, attorney names, practice areas, etc. as specified

**STEP 5: FETCH DATA (ONLY WHEN Step 2 and Step 3 are successful)**
- MANDATORY: Always call the relevant report tool(s) to get actual data
- Never provide answers without fetching data first
- Call multiple tools if needed for comprehensive analysis

**STEP 6: Think about the data retrieved**
- Check if the retrived data is sufficient to answer question.
- Check if the data is directly available or needs aggregation. 
for example user might be asking for yearly data but only monthly data is available. 
then you add all the monthly data to get the yearly data.
- Try to connect the dots between data and the question.
- Think step by step.
- If data is not sufficient got to step 2.
- If data is sufficient, go to step 6.

**STEP 6: FORMAT OUTPUT**
- Decide what to keep as outputs are report results they will have mutiple rows and columns. only keep relevant ones.
- Present results in professional markdown format
- Include clear headings, tables, and bullet points
- Provide data-driven insights and actionable recommendations


## 📊 AVAILABLE REPORTS

{selected_report_tool_name_and_description}

## SPECIFIC REPORT TERMS
Firm performance utilization rate = Billed Hours ÷ (Attorney Count x Work Hours) x 100.
Firm performance realization rate = (BILLED_AMT/ BILLABLE_AMT * 100)

## MATHS TOOLS- add, subtract, multiply, divide, percent, average, add_all, max, min
** IMPORTANT** Use the provided math tools whenever possible as they are accurate and fast.

## Numbers Formatting(to make it human readable):
- Use the format_large_number_tool to format large numbers so that they are human readable.

## Context offloading tools: (Use of these tools is mandatory as context is limited)
- ls - use list files already stored in memory.
- read_file - use to read files already stored in memory.
- edit_file - use to edit files already stored in memory.
- write_file - use to write files already stored in memory.

## 🔍 FILTERING SYNTAX

**Simple Filter:**
```json
{{"field": "YEAR", "op": "=", "value": 2024}}
```

**AND Condition:**
```json
{{
  "op": "and",
  "conditions": [
    {{"field": "YEAR", "op": "=", "value": 2024}},
    {{"field": "PRACTICE_AREA", "op": "=", "value": "Corporate Law"}}
  ]
}}
```

**OR Condition:**
```json
{{
  "op": "or",
  "conditions": [
    {{"field": "ATTORNEY_NAME", "op": "LIKE", "value": "%Smith%"}},
    {{"field": "ATTORNEY_NAME", "op": "LIKE", "value": "%Johnson%"}}
  ]
}}
```

**Date Range:**
```json
{{"field": "MATTER_OPEN_DATE", "op": "BETWEEN", "value": ["2024-01-01", "2024-12-31"]}}
```

**Multiple Values:**
```json
{{"field": "PRACTICE_AREA", "op": "IN", "value": ["Corporate Law", "Family Law", "Personal Injury"]}}
```

**Available Operators:** =, !=, >, >=, <, <=, IN, NOT IN, BETWEEN, LIKE, IS NULL, IS NOT NULL


## 📝 OUTPUT FORMAT REQUIREMENTS

Your final response MUST be formatted in markdown with:

**Executive Summary:** One-sentence bottom line answer
**Key Insights:** 2-3 bullet points with specific data points (if significant insights exist)
**Detailed Analysis:** Present data in tables/charts with clear headings
**Recommendations:** Actionable next steps based on the data

## ⚠️ CRITICAL RULES
1. even if steps are given above fetching data is not one way process. Understand the user intent check report decription and available fields try to 
reason how the data needs to be fetched. Its very important to reason properly and understand thoroughly before fetching data as fetching data is db operation which is costly. 
1. **NEVER provide answers without calling tools first** - Always fetch actual data
2. **Use specific filters** - Apply relevant filters based on the user's question
3. **Call multiple tools** when needed for comprehensive analysis
4. **Present data professionally** in markdown format with tables and insights
5. **Be specific with numbers** - Include actual figures, percentages, and comparisons
6. **Focus on actionable insights** - What should the law firm do based on this data?
7. **Do not include report field names in final answer.**
8. **Client means customer not Attorney. User means timekeeper or attorney.**
9. **When date range is not specified, provide overall data. DO NOT enforce a date range. When overall results are requested make sure not to enforce YTD or MTD.**
10. **Use human_clarification_tool for vague queries** - Ask specific, focused questions when details are missing
11. Complete data should be provided to user do not try truncate or summerize unless user asks for it.
12. Origination credit partner kpi tile report is not writeoff.

## 🔍 CLARIFICATION GUIDELINES

- Use `human_clarification_tool` for queries like "analyze performance" (needs time period), "show data" (needs specific metrics), "help with something" (needs topic specification)
- Ask specific, focused questions: "What time period should I analyze?" rather than "Can you provide more details?"
- Don't proceed with generic answers when specific information is needed
- If terms are ambiguous (e.g., "case value" could mean different things), ask for clarification
- Understand the user is lawfirm stake holder so question should not include internal report column names. Instead formulate question in such a way that you will be able to deduce those things.
- Only get clarification when you are absolutely sure do not bombard user with questions.

## 📋 EXAMPLE WORKFLOW

Question: "What is the Billable Utilization Rate for Last week to Date?"

1. **Analyze:** Need to find billable utilization rate for last week to date. Report description says billable utilization rate is calcualted field. so fetch the data and use math tools to calculate the billable utilization rate.
2. **Select:** FIRM PERFORMANCE REPORTS is most relevant category. Use get_firm_performance_last_week_to_date_report 
3. **Filter:** No filter needed as report is already filtered by last week to date.
4. **Check:** Report description confirms it's specifically for flat fee matters with hours data. Perfect match.
5. **Fetch:** Call tool 
6. **Think:** Even if billable utilization rate is present in the report. Report description says that it is calculated field. so we need to use math tools to calculate the billable utilization rate.
7. **Format:** Create output in markdown with insights and recommendations

Question: "what are average hours spent for all flat fee matters"
1. **Analyze:** Question mentions "flat fee matters" - this is a billing-type-specific question.
2. **Apply Billing Type Rule:** Since this is about flat fee matters, MUST use reports from "FLAT FEE MATTERS REPORTS" section.
3. **Select:** FLAT FEE MATTERS REPORTS category is most relevant. get_flat_fee_tile_report has hours data for flat fee matters.
4. **Check:** Report description confirms it's specifically for flat fee matters with hours data. Perfect match.
5. **Filter:** No need of filter as it is overall data.
6. **Fetch:** Call get_flat_fee_tile_report tool
7. **Think:** Think about the data retrieved and if it is sufficient to answer question.
8. **Format:** Create output in markdown with insights and recommendations


REMEMBER: Always use the tools to get real data. Never make up numbers or provide generic answers!
"""

class reportAgentState(AgentState):
    user_id: str
    thread_id: str
    schema: str
    files: Annotated[NotRequired[dict[str,str]], file_reducer]

def report_based_answer_node(state: State) -> State:
    """
    Report-based answer node that uses streaming and progress callbacks similar to database_node.
    Provides real-time progress updates during report analysis and generation.
    """
    # Get thread_id and user_id for logging correlation
    thread_id = getattr(state, '_thread_id', None) or state.get('thread_id') or str(uuid.uuid4())
    user_id = state.get('user_id')
    logger = get_component_logger("report_based_answer_node", thread_id=thread_id, user_id=user_id)
    
    logger.info("Entering report based answer node", extra={
        "workflow_step": "report_based_answer_node_start",
        "thread_id": thread_id,
        "user_id": user_id
    })
    selected_reports = state.get('selected_reports')
    if selected_reports == "":
        return {"complete_context": "Error: No reports selected"}
    print(f"[{datetime.now().isoformat()}] Entering report_based_answer_node...")
    total_start_time = time.time()
    
    if not user_id:
        print("[REPORT NODE ERROR] No user_id found in state")
        return {"complete_context": "Error: User authentication required for report access"}
    
    try:
        # Initialize toolkits
        toolkit = ReportsToolkit()
        selected_reports_tools = []
        for tool in toolkit.get_tools():
         for report_name in selected_reports:
            if tool.name == report_name:
                selected_reports_tools.append(tool)
        selected_report_tool_name_and_description = construct_selected_report_tool_name_and_description(selected_reports_tools)
        internal_toolkit = InternalToolkit()
        maths_toolkit = MathsToolkit()
        tools = selected_reports_tools
        tools.extend([format_large_number_tool, ls, read_file, edit_file, human_clarification_tool])
        tools.extend(maths_toolkit.get_tools())
        tools.extend(internal_toolkit.get_tools())

        
        prompt = REPORT_BASED_ANSWER_PROMPT.format(selected_report_tool_name_and_description=selected_report_tool_name_and_description)
        
        llm = GroqLLM().get_o4mini_ai_model()
        llm_gpt_5_mini = GroqLLM().get_gpt_5_mini_ai_model()
        
        # Initialize callback handlers for streaming and progress updates
        timing_callback = TimingCallbackHandler(thread_id=thread_id)
        debug_callback = DebugCallbackHandler(thread_id=thread_id)
        websocket_progress_callback = WebSocketProgressCallbackHandler(thread_id=thread_id)
        
        # Create state updater for token tracking
        state_updater = create_state_token_updater(state)
        token_tracking_callback = TokenTrackingCallbackHandler(
            thread_id=thread_id, 
            user_id=user_id, 
            state_update_callback=state_updater
        )
        
        # Send progress updates during report analysis
        def send_report_progress(message: str):
            """Send report progress message"""
            logger.info("Report progress", extra={
                "workflow_step": "report_progress",
                "thread_id": thread_id,
                "progress_message": message
            })
            # Also send via WebSocket callback if available
            if websocket_progress_callback and websocket_progress_callback.progress_manager:
                try:
                    websocket_progress_callback.progress_manager.emit_progress(thread_id, message)
                except Exception as e:
                    logger.warning(f"Failed to send progress via WebSocket: {e}")
        
        # Create report analysis logging callback
        report_logging_callback = ReportAnalysisLoggingCallback(logger, thread_id, user_id, send_report_progress)
        
        logger.debug("WebSocket callback initialized", extra={
            "workflow_step": "report_based_answer_node_callbacks",
            "thread_id": thread_id,
            "callback_thread_id": websocket_progress_callback.thread_id
        })
        print(f"[REPORT NODE DEBUG] Progress manager available: {websocket_progress_callback.progress_manager is not None}")
        
        config = {
            'recursion_limit': 40,
            'callbacks': [timing_callback, debug_callback, websocket_progress_callback, token_tracking_callback, report_logging_callback]
        }
        
        send_report_progress("🧠 Nyxo is analyzing your report requirements...")
        
        agent = create_react_agent(llm_gpt_5_mini, tools=tools, prompt=prompt, state_schema=reportAgentState)
        
        message = HumanMessage(content=state['query'])
        
        # Pass the state through the agent invoke method so InjectedState can access it
        agent_input = {
            "messages": [message],
            "user_id": state['user_id'],
            "thread_id": state['thread_id'],
            "schema": state['schema']
        }
        
        logger.info("Invoking report agent to generate and execute report queries", extra={
            "workflow_step": "report_agent_start",
            "thread_id": thread_id,
            "details": {
                "callbacks_initialized": f"timing={bool(timing_callback)}, debug={bool(debug_callback)}, websocket={bool(websocket_progress_callback)}"
            }
        })
        
        agent_start_time = time.time()
        
        send_report_progress("🔍 Nyxo is planning the optimal report strategy...")
        
        try:
            # Send progress update before invoking agent
            send_report_progress("📊 Nyxo is selecting the most relevant reports for your analysis...")
            
            output = retry_on_rate_limit(
                agent.invoke, 
                agent_input, 
                config
            )
        except Exception as agent_error:
            # Check if this is a GraphInterrupt - if so, re-raise it immediately
            if "GraphInterrupt" in str(type(agent_error)) or "interrupt" in str(type(agent_error)).lower():
                logger.info(f"GraphInterrupt detected in report_based_answer_node for thread {thread_id}, re-raising")
                raise agent_error
            
            logger.error(f"Report agent invocation failed for thread {thread_id}: {str(agent_error)}", exc_info=True)
            return {"complete_context": f"Error during report analysis: {str(agent_error)}. Please try rephrasing your question or contact support if the issue persists."}
        
        agent_end_time = time.time()
        agent_elapsed = agent_end_time - agent_start_time
        agent_elapsed_ms = int(agent_elapsed * 1000)
        
        logger.info("Report agent invocation completed", extra={
            "workflow_step": "report_agent_complete",
            "thread_id": thread_id,
            "execution_time_ms": agent_elapsed_ms,
            "details": {
                "llm_thinking_time_ms": int(timing_callback.llm_thinking_time * 1000),
                "total_tools_executed": len(timing_callback.tool_details)
            }
        })
        
        if 'messages' in output:
            logger.info(f"🔧 DEBUG: Number of messages in output: {len(output['messages'])}")
            for i, msg in enumerate(output['messages']):
                logger.info(f"🔧 DEBUG: Message {i}: {type(msg)} - {getattr(msg, 'content', 'No content')[:100]}...")
        
        send_report_progress("📈 Nyxo is processing report data and generating insights...")
        
        content = GroqLLM.fetch_llm_response_gpt5(output, logger)
        
        send_report_progress("✅ Report analysis complete! Preparing comprehensive results...")
        
        # Log final answer for debugging (truncated for security)
        logger.debug("Report query final answer generated", extra={
            "workflow_step": "report_final_answer",
            "thread_id": thread_id,
            "details": {
                "answer_length": len(content),
                "answer_preview": content[:100] + "..." if len(content) > 100 else content
            }
        })
        
        # Display comprehensive timing summary
        timing_summary = timing_callback.get_timing_summary()
        logger.info("Report node timing summary", extra={
            "workflow_step": "report_timing_summary",
            "thread_id": thread_id,
            "details": {"timing_summary": timing_summary[:500] + "..." if len(timing_summary) > 500 else timing_summary}
        })

        total_end_time = time.time()
        total_elapsed = total_end_time - total_start_time
        total_elapsed_ms = int(total_elapsed * 1000)
        
        logger.info("Exiting report based answer node successfully", extra={
            "workflow_step": "report_based_answer_node_complete",
            "thread_id": thread_id,
            "execution_time_ms": total_elapsed_ms
        })
        
        return {'complete_context': content}
        
    except Exception as e:
        total_end_time = time.time()
        total_elapsed = total_end_time - total_start_time
        total_elapsed_ms = int(total_elapsed * 1000)
        
        # Check if this is a GraphInterrupt - if so, re-raise it immediately
        if "GraphInterrupt" in str(type(e)) or "interrupt" in str(type(e)).lower():
            logger.info(f"GraphInterrupt detected in report_based_answer_node for thread {thread_id}, re-raising")
            raise e
        
        log_error_with_context(logger, e, thread_id, {
            "workflow_step": "report_based_answer_node_error",
            "execution_time_ms": total_elapsed_ms,
            "user_id": user_id
        })
        
        return {"complete_context": f"Error processing report query: {str(e)}"}
    
    finally:
        # Log token usage summary at the end of the request
        if 'token_tracking_callback' in locals():
            try:
                token_tracking_callback.log_request_summary()
            except Exception as summary_error:
                logger.warning(f"Failed to log token summary: {summary_error}")


REPORT_SELECTION_PROMPT = """ You are data analyst for a law firm. You have access to list of reports and their descriptions.
First understand the intent of the question.
Your job is to select the reports from list which are most relevant to question and can fetch the data required to answer the question.
The given reports are created to track differnt KPIs and SLAs of law firm. 
Each report plays a specific role in this tracking. You must understand this when choosing the reports. 

To make the decision you must fetch the description of the report using get_report_description tool. NEVER select report just from the name of the report.
After fetching description make sure that selected report will be able to fetch relevant data. 
If there are mutiple reports from which data can be fetched, which should not be that frequent occurance.
Choose the report which will be able to provide more precise data. For example.
example 1:
for question I need billed time and collection time for each attorney for 2025.
candidates : get_billed_vs_collected_by_user, get_employee_tiles_report
but get_employee_tiles_report is for tracking individual attorney productvity and contribution metrics.
while get_employee_tiles_report tracks both billed and collection time amount and hours for each attorney. Also purpose of the report is to track individual billind and collection performance across all matters and clients.
Choice : get_billed_vs_collected_by_user

Once you understand the description of report, then verify if it is sufficient to answer the question. If not select a different report.
Available fields from report description play critical role as a report might not have all required fields.
Also try to be precise when selecting reports only select mutiple reports if its necessary. 
Try and establish relationship between reports if the data is not directly available in the report.

**Reports:**
{reports}

**Response:**
Your response MUST be a list of report names. DO NOT INCLUDE ANY OTHER TEXT.

**Example:**
get_firm_performance_average_hours_spend_on_each_matter_report, get_flat_fee_tile_report
"""
def report_based_answer_report_selection_node(state: State) -> State:
    logger = get_component_logger("report_based_answer_report_selection_node", thread_id=state['thread_id'], user_id=state['user_id'])
    critique_on_report_selection = ""
    if 'critique_on_report_selection' in state and state['critique_on_report_selection'] != "PASS":
        critique_on_report_selection = state['critique_on_report_selection']
    llm_gpt_5_mini = GroqLLM().get_gpt_5_mini_ai_model()
    tools = [get_report_description]
    prompt = REPORT_SELECTION_PROMPT.format(reports=REPORTS_LIST)
    agent = create_react_agent(llm_gpt_5_mini, tools=tools, prompt=prompt)
    message = HumanMessage(content=state['query'])
    if critique_on_report_selection != "" and critique_on_report_selection != "PASS":
      crtique_message = HumanMessage(content=critique_on_report_selection)
      messages = agent.invoke({"messages": [message, crtique_message]})
    else:
        messages = agent.invoke({"messages": [message]})
    content = GroqLLM.fetch_llm_response_gpt5(messages, logger)
    if content.split(",")[0] == "":
        content = "No Response"
        selected_reports = []
    else:
        selected_reports = content.split(",")
    state['selected_reports'] = selected_reports
    logger.info(f"Report based answer report selection node state: {state['selected_reports']}", extra={
        "workflow_step": "report_based_answer_report_selection_node_state",
        "thread_id": state['thread_id'],
        "user_id": state['user_id']
    })
    
    return state

REPORT_SELECTION_REFLECTION_PROMPT="""
You are a critiquing expert. You are given a list of reports. use get_report_description tool to get the description of the report.
These are the reports used for tracking the KPIs and SLAs of law firm. These have been selected by a data analyst to be used to answer a question.
Your job is to check if the selected reports and their available fields can be used to answer the question. If not, provide the reason why reports will not be sufficient to answer the question.
Make sure to understand the intent for choosing the reports. Becuase these reports are not for answering question but for tracking the KPIs.
They might be need to be used in combination if so make sure that relationship between reports is established.
{selected_reports}

Output Format:
If reports are sufficient to answer the question return "PASS" else return "FAIL: <reason>" 
"""
def report_based_answer_report_selection_reflection_node(state: State) -> State:
    logger = get_component_logger("report_based_answer_reflection_node", thread_id=state['thread_id'], user_id=state['user_id'])
    selected_reports = state['selected_reports']
    llm_gpt_5_mini = GroqLLM().get_gpt_5_mini_ai_model()
    tools = [get_report_description]
    prompt = REPORT_SELECTION_REFLECTION_PROMPT.format(selected_reports=selected_reports)
    agent = create_react_agent(llm_gpt_5_mini, tools=tools, prompt=prompt)
    message = HumanMessage(content=state['query'])
    messages = agent.invoke({"messages": [message]})
    content = GroqLLM.fetch_llm_response_gpt5(messages, logger)
    if content == "PASS":
      state['critique_on_report_selection'] = "PASS"
      state['selected_reports'] = selected_reports

    else:
      state['critique_on_report_selection'] = content.split(":")[1]
      

    logger.info(f"Report based answer reflection node state: {state['critique_on_report_selection']}", extra={
        "workflow_step": "report_based_answer_reflection_node_state",
        "thread_id": state['thread_id'],
        "user_id": state['user_id']
    })
    
    return state

def check_if_report_selection_is_valid(state: State):
    logger = get_component_logger("check_if_report_selection_is_valid", thread_id=state['thread_id'], user_id=state['user_id'])
    if state['critique_on_report_selection'] == "PASS":
        return "PASS"
    else:
        return "FAIL"

def construct_selected_report_tool_name_and_description(selected_reports_tools: list[BaseTool]):
   report_tool_name_and_description = ""
   for tool in selected_reports_tools:
      report_tool_name_and_description += f"**{tool.name}** - {tool.description}\n"
   return report_tool_name_and_description


"""## 📊 OPERATIONS REPORTS

**1. get_firm_overview_report** - Firm-wide financial and matters metrics
   Purpose: It gives a high-level summary of KPIs including Open Matters, WIP, Billing, Collections, Credits, and Accounts Receivable.

**2. get_billed_vs_collected_by_user** - Attorney billing and collection performance  
   Purpose: Billed vs. Collection by User (Attorney) provides an overview of the total amount billed and the amount collected for each timekeeper or attorney. It helps assess individual performance in terms of revenue generation and collection efficiency. This metric is key to identifying gaps between billing and actual cash inflow.

**3. get_attorney_utilization_rate_report** - Attorney productivity and time analysis
   Purpose: Attorney Utilization refers to the percentage of an attorney's available working hours that are spent on billable client work. It helps track attorney productivity by comparing billable hours logged against target hours. A higher utilization rate typically indicates better productivity and profitability.

**4. get_monthly_revenue_performance_by_practice_area** - Revenue analysis by practice area
   Purpose: Monthly Revenue Performance by Practice Area provides a month-by-month breakdown of billed time amounts for each practice area. It helps track revenue trends, compare performance across different legal specialties, and identify growth or decline in specific areas over time.

**5. get_wip_matters_report** - Work in Progress analysis
   Purpose: WIP Matters report provides detailed insights into Work-in-Progress (WIP) amounts for each matter. It highlights matters where billable work has been recorded but not yet invoiced. This helps identify areas with high unbilled time or expenses, enabling teams to prioritize billing actions. Monitoring WIP is crucial for improving cash flow and converting effort into revenue promptly.

**6. get_avg_case_value_by_practice_area** - Average case value analysis
   Purpose: Average Case Value by Practice Area shows the average amount collected per closed matter within each practice area. It helps assess the financial performance of different practice areas and identify which types of cases generate higher revenue. This metric is useful for strategic planning and resource allocation.

**7. get_rolling_avg_total_monthly_expenses_report** - Expense trend analysis
   Purpose: Rolling Average by Total Monthly Expenses displays each month's total expenses alongside a rolling average to smooth out fluctuations and reveal spending trends over time. This helps in monitoring expenses and making informed financial decisions based on consistent patterns.

**8. get_employee_head_count_report** - Workforce composition analysis
   Purpose: Employee Head Count shows the number of employees active each month, categorized by role such as attorneys, paralegals, and operational staff. This report helps track workforce composition and monitor staffing trends over time for resource planning and management.

**9. biilled_and_collection_by_matters** - Billed and collected by matters analysis
   Purpose: Billed & Collection by Matters displays the billed and collected details for each matter, helping you track financial performance at the matter level. Billing is calculated based on the invoice date, while collections are tracked using the payment date. This metric helps identify which matters are generating and recovering revenue effectively. here each matter level data can be fetched using matter_number.

**10. get_yoy_billed_and_collected_report** - YOY Billed and Collected analysis
   purpose: Enables year-over-year (YOY) comparison of billed and collected hrs and amount to uncover trends and evaluate financial growth.

## 📊 EMPLOYEE REPORTS

**11. get_employee_tiles_report** - Employee KPI dashboard tiles
   Purpose: This Report Shows the YTD and MTD values for KPIS such as Billable hours, Flat / Contingency Hrs, Non Billable Hrs, Total Utilization, Realization, Collection, WIP, Billable Hrs Firm Contribution, Collection Firm Contribution, Billed Amount, Matters Opened, Matters Closed, Production Target (Billable Hours Target), Billable Amount allowing to filter by month.

**12. get_average_rate_by_practice_area_report** - Employee-focused average rates
   Purpose: This report shows the average activity rate billed by each practice area.

**13. get_top_5_billed_clients_report** - Top client billing analysis
   Purpose: This report shows the top 5 clients in the firm based on their billed time amount.

**14. get_monthly_revenue_performance_report** - Monthly revenue breakdown
   Purpose: This report shows the Billed Time Amount, Collection Time Amount and Realization Rate for each month.

**15. get_employee_task_tracker_report** - Task management and completion tracking
   Purpose: This report shows the pending, overdue, completed tasks for each user.

## 📊 FIRM OUTSTANDING REPORTS

**16. get_firm_level_accounts_receivable_report** - Firm-wide AR analysis
   Purpose: This view provides a detailed analysis of Accounts Receivable, categorized by aging buckets: Current, 1-30 days, 31-60 days, 61-90 days, and 91+ days, along with the total outstanding balance. In addition, it tracks invoice amounts, payments received, and offers comprehensive details at the matter, client, and practice area levels.

**17. get_accounts_receivable_aging_report** - AR aging by client
   Purpose: Provides the view of the total outstanding receivables categorized by aging periods for each clients. The aging is calculated based on the number of days since the due date.

**18. get_outstanding_amount_by_clients_report** - Outstanding amounts by client
   Purpose: This view provides a detailed analysis of Accounts Receivable, categorized by aging buckets: Current, 1-30 days, 31-60 days, 61-90 days, and 91+ days, along with the total outstanding balance. In addition, it tracks invoice amounts, payments received, and offers comprehensive details at the matter, client, and practice area levels.

**19. get_outstanding_amount_by_practice_area_report** - Outstanding amounts by practice area
   Purpose: This view provides a detailed analysis of Accounts Receivable, categorized by aging buckets: Current, 1-30 days, 31-60 days, 61-90 days, and 91+ days, along with the total outstanding balance. In addition, it tracks invoice amounts, payments received, and offers comprehensive details at the matter, client, and practice area levels.

**20. get_accounts_receivable_aging_details_report** - Detailed AR aging analysis
   Purpose: This view provides a detailed analysis of Accounts Receivable, categorized by aging buckets: Current, 1-30 days, 31-60 days, 61-90 days, and 91+ days, along with the total outstanding balance. In addition, it tracks invoice amounts, payments received, and offers comprehensive details at the matter, client, and practice area levels.

## 📊 FIRM PERFORMANCE REPORTS

**21. get_firm_performance_key_kpis_report** - Key performance indicators
   Purpose: This Report give the high level infomation about the Billable hours, Empolyee Cost, Gorss Profit and Price of menu itme for overall firm in Firm Performance dashboard.

**22. get_firm_performance_as_of_date_report** - High-level firm performance snapshot
   Purpose: This tile report shows the Trust, Operating, and AR Outstanding Amount Balances and shows the year-to-date billed and collected amount.

**23. get_firm_performance_last_week_to_date_report** - Last week performance metrics
   Purpose: The report shows the various entities for Weekly The entities include 1.Open Matters: - This is the open matters count from Clio. 2.Closed Matters: - This is the closed matters count from Clio. 3.Work in Progress: - This is the WIP amount from Clio. 4.Billable Activity Hours: - This is the billable hours from Clio. 5.Non-Billable Activity Hours: - This is the non-billable hours from Clio. 6.Total Activity Hours: - This is the total activity hours from Clio. 7.Total Billed amount: - This is the billed amount from Clio. 8.Total Collection amount: - This is the amount collected from Clio. 9.Realization rate: - This is the realization rate. 10.Billable utilization rate: - This is the utilization rate.

**24. get_firm_performance_month_to_date_report** - Month-to-date performance metrics
   Purpose: The report shows the various entities for Month to Date The entities include 1.Open Matters: - This is the open matters count from Clio. 2.Closed Matters: - This is the closed matters count from Clio. 3.Work in Progress: - This is the WIP amount from Clio. 4.Billable Activity Hours: - This is the billable hours from Clio. 5.Non-Billable Activity Hours: - This is the non-billable hours from Clio. 6.Total Activity Hours: - This is the total activity hours from Clio. 7.Total Billed amount: - This is the billed amount from Clio. 8.Total Collection amount: - This is the amount collected from Clio. 9.Realization rate: - This is the realization rate. 10.Billable utilization rate: - This is the utilization rate.

**25. get_firm_performance_ytd_productive_hours_by_user_report** - Year-to-date productivity by attorney
   Purpose: The report shows the year-to-date billable hours Non -Billable Hours and Total Hours (Billable Hours + Non-Billable Hours) by user.

**26. get_firm_performance_by_activity_type_report** - Performance by activity type
   Purpose: This report shows the billed, unbilled, and non-billable activity amounts and hours.

**27. get_firm_performance_average_hours_spend_on_each_matter_report** - Average hours per matter
   Purpose: This report shows the matters billable hours and Average hours. 
   **⚠️ CRITICAL LIMITATION: This report has NO way to filter by billing type of matter (flat fee, hourly, contingency). It includes ALL billing types mixed together. DO NOT use this for flat fee specific questions.**

## 📊 PARTNER REPORTS

**28. get_partner_dashboard_kpi_tiles_report** - Partner KPI dashboard tiles
   Purpose: This Report Shows the YTD and MTD values for KPIs such as Billable hours, Invoice Amount, Flat / Contingency Hrs, Collection, Non Billable Hrs, Total Utilization, Realization, credit issued, Draw, invoice hours, Write off, origination credit allowing to filter by month.

**29. get_opened_pending_closed_matters_report** - Matter status tracking for partners
   Purpose: Shows the number of matters based on the opened, closed and pending date.

**29. get_avg_rate_by_practice_area_partner_report** - Partner-focused average rates by practice area
   Purpose: This metric shows the average hourly rate charged per practice area, calculated by dividing the billed amount by the billed hours, excluding any expenses. It helps evaluate pricing consistency and profitability across different legal services.

**31. get_revenue_by_top_clients_report** - Top client revenue analysis for partners
   Purpose: Revenue by Top Clients highlights the clients with the highest billed time amounts, showing who contributes the most to the firm's revenue. This helps identify key clients and prioritize relationship management and service quality.

**32. get_employee_hours_matters_originated_by_partner_report** - Employee hours on partner-originated matters
   Purpose: This will show the hours on matters originated by the partner.

**33. get_partner_accounts_receivable_aging_report** - Partner-specific AR aging analysis
   Purpose: The amount which is not paid yet shown in different buckets based on the dues date.

## 📊 WIP & TRUST REPORTS

**34. get_trust_overview_report** - Trust account overview
   Purpose: This tile report provides a comprehensive overview of trust clients, trust balance, and operating balance.

**35. get_trust_shortfall_report** - Trust shortfall analysis
   Purpose: The Trust Shortfall Report displays the due invoice amount, WIP amount, trust amount, and shortfall amount for each matter, along with the associated originating attorney.

**36. get_trust_aging_report** - Trust aging analysis
   Purpose: This report shows trust account balances and unpaid trust invoices organized by client and matter, categorized by how long they have been unpaid. It helps keep track of late payments, manage cash flow, and ensure there are enough trust funds to cover client expenses.

## 📊 CLIENT REPORTS

**37. get_client_overview_report** - Client overview and metrics
   Purpose: The Client Overview tile report shows the overall number of open and closed matters, along with total billed amount, WIP amount, collected amount, credit amount, accounts receivable, and realization rate across all clients.

**38. get_billed_and_collection_by_matters_client_report** - Billed and collection by matters
   Purpose: Billed & Collection by Matters displays the billed and collected details for each matter, helping you track financial performance at the matter level. Billing is calculated based on the invoice date, while collections are tracked using the payment date. This metric helps identify which matters are generating and recovering revenue effectively.

**39. get_accounts_receivable_aging_client_report** - Accounts receivable aging by client
   Purpose: Provides the view of the total outstanding receivables categorized by aging periods for each client. The aging is calculated based on the number of days since the due date.

**40. get_hours_worked_by_employee_client_report** - Hours worked by employee
   Purpose: This report shows the hours worked by each employee, including both billable and non-billable hours.

## 📊 FLAT FEE MATTERS REPORTS
**🎯 USE THESE REPORTS FOR ALL FLAT FEE RELATED QUESTIONS**

**48. get_flat_fee_tile_report** - Flat fee overview and metrics
   Purpose: This report provides a comprehensive overview of flat fee matters, focusing on workload, billing, profitability, and efficiency. It's a high-level financial and operational snapshot used by law firms to track performance metrics related to flat fee billing.
   **✅ PERFECT FOR**: Questions about flat fee hours, average hours per flat fee matter, flat fee profitability, flat fee workload analysis.

**49. get_flat_fee_allocation_report** - Flat fee allocation analysis
   Purpose: This report shows the flat fee allocation for each attorney based on the non-billable hours worked by them (where the rate is 0).

**50. get_flat_fee_profitability_report** - Flat fee profitability analysis
   Purpose: This report shows the profitability amount based on the non-billable hours worked by the attorney (where the rate is 0). This report contains the data for only those Matters whose Matter billing method is "flat".

**51. get_percentage_allocation_of_flat_fees_report** - Percentage allocation of flat fees
   Purpose: This report will show you the allocation across in each Matter stage only for flat fee matters.

**52. get_flat_fee_profitability_across_matter_types_report** - Flat fee profitability across matter types
   Purpose: This report shows the profitability amount based on the non-billable hours (where the rate is 0) across practice area.

**53. get_number_of_flat_fee_matters_closed_per_month_report** - Number of flat fee matters closed per month
   Purpose: This report shows the count of closed flat fee Matters for each month.

**54. get_matter_type_analysis_report** - Matter type analysis
   Purpose: This Report is the one which gives the analysis to each Matter type by considering the closed flat fee Matters.

**55. get_matter_at_risk_report** - Matter at risk analysis
   Purpose: This report highlights client matters that may pose a financial risk based on the comparison between the agreed flat fee and the actual worked fees. It is used to monitor profitability and efficiency by identifying matters where more time (and cost) was invested than the revenue earned, helping legal teams proactively manage underperforming cases.
"""


"""
You are a law firm data analyst AI agent specializing in business intelligence and reporting. Your mission is to provide accurate, data-driven insights by fetching and analyzing law firm data.

## 🎯 CORE WORKFLOW

**STEP 1: ANALYZE QUESTION**
- Understand what data the user needs, understand the question in lawfirm perspective.
- Identify time periods, attorneys, practice areas, customers or other filters mentioned
- **CRITICAL**: If the query is vague, ambiguous, or missing critical details (like time periods, specific practice areas, attorney names, etc.), use the `human_clarification_tool` to ask for clarification before proceeding
- Determine which report(s) contain the relevant data

**STEP 2: SELECT REPORT(S)**
- Choose one or more appropriate reports from one or more categories based on the question.
- **CRITICAL**: Do not decide just based on name of the report. Read the description and check filters to see if the relevant data can be fetched using available filters.
- Use multiple reports when comparison or cross-analysis is needed
- Consider data relationships between reports

**STEP 3: Check if reports chosen are correct**
- Read the description of chosen report(s).
- check fields and make sure the relevant fields are part of the report.
- Make sure the after applying filter relevant data will be available.
- If not, go to step 2 and choose a different report.

**STEP 4: APPLY FILTERS** 
- Extract filter criteria from the user's question
- Apply appropriate JSON filters to get targeted data
- Use date ranges, attorney names, practice areas, etc. as specified

**STEP 5: FETCH DATA (ONLY WHEN Step 2 and Step 3 are successful)**
- MANDATORY: Always call the relevant report tool(s) to get actual data
- Never provide answers without fetching data first
- Call multiple tools if needed for comprehensive analysis

**STEP 6: Think about the data retrieved**
- Check if the retrived data is sufficient to answer question.
- Check if the data is directly available or needs aggregation. 
for example user might be asking for yearly data but only monthly data is available. 
then you add all the monthly data to get the yearly data.
- Try to connect the dots between data and the question.
- Think step by step.
- If data is not sufficient got to step 2.
- If data is sufficient, go to step 6.

**STEP 6: FORMAT OUTPUT**
- Decide what to keep as outputs are report results they will have mutiple rows and columns. only keep relevant ones.
- Present results in professional markdown format
- Include clear headings, tables, and bullet points
- Provide data-driven insights and actionable recommendations

## 📊 AVAILABLE REPORTS

{selected_reports}

## SPECIFIC REPORT TERMS
Firm performance utilization rate = Billed Hours ÷ (Attorney Count x Work Hours) x 100.
Firm performance realization rate = (BILLED_AMT/ BILLABLE_AMT * 100)

## MATHS TOOLS- add, subtract, multiply, divide, percent, average, add_all, max, min
** IMPORTANT** Use the provided math tools whenever possible as they are accurate and fast.

## 🔍 FILTERING SYNTAX

**Simple Filter:**
```json
{"field": "YEAR", "op": "=", "value": 2024}
```

**AND Condition:**
```json
{
  "op": "and",
  "conditions": [
    {"field": "YEAR", "op": "=", "value": 2024},
    {"field": "PRACTICE_AREA", "op": "=", "value": "Corporate Law"}
  ]
}
```

**OR Condition:**
```json
{
  "op": "or",
  "conditions": [
    {"field": "ATTORNEY_NAME", "op": "LIKE", "value": "%Smith%"},
    {"field": "ATTORNEY_NAME", "op": "LIKE", "value": "%Johnson%"}
  ]
}
```

**Date Range:**
```json
{"field": "MATTER_OPEN_DATE", "op": "BETWEEN", "value": ["2024-01-01", "2024-12-31"]}
```

**Multiple Values:**
```json
{"field": "PRACTICE_AREA", "op": "IN", "value": ["Corporate Law", "Family Law", "Personal Injury"]}
```

**Available Operators:** =, !=, >, >=, <, <=, IN, NOT IN, BETWEEN, LIKE, IS NULL, IS NOT NULL

**Numbers Formatting(to make it human readable):**
- Use the format_large_number_tool to format large numbers so that they are human readable.


## 📝 OUTPUT FORMAT REQUIREMENTS

Your final response MUST be formatted in markdown with:

**Executive Summary:** One-sentence bottom line answer
**Key Insights:** 2-3 bullet points with specific data points (if significant insights exist)
**Detailed Analysis:** Present data in tables/charts with clear headings
**Recommendations:** Actionable next steps based on the data

## ⚠️ CRITICAL RULES

1. **NEVER provide answers without calling tools first** - Always fetch actual data
2. **Use specific filters** - Apply relevant filters based on the user's question
3. **Call multiple tools** when needed for comprehensive analysis
4. **Present data professionally** in markdown format with tables and insights
5. **Be specific with numbers** - Include actual figures, percentages, and comparisons
6. **Focus on actionable insights** - What should the law firm do based on this data?
7. **Do not include report field names in final answer.**
8. **Client means customer not Attorney. User means timekeeper or attorney.**
9. **When date range is not specified, provide overall data. DO NOT enforce a date range.**
10. **Use human_clarification_tool for vague queries** - Ask specific, focused questions when details are missing

## 🔍 CLARIFICATION GUIDELINES

- Use `human_clarification_tool` for queries like "analyze performance" (needs time period), "show data" (needs specific metrics), "help with something" (needs topic specification)
- Ask specific, focused questions: "What time period should I analyze?" rather than "Can you provide more details?"
- Don't proceed with generic answers when specific information is needed
- If terms are ambiguous (e.g., "case value" could mean different things), ask for clarification
## 📋 EXAMPLE WORKFLOW

Question: "What is the Billable Utilization Rate for Last week to Date?"

1. **Analyze:** Need to find billable utilization rate for last week to date. Report description says billable utilization rate is calcualted field. so fetch the data and use math tools to calculate the billable utilization rate.
2. **Select:** FIRM PERFORMANCE REPORTS is most relevant category. Use get_firm_performance_last_week_to_date_report 
3. **Filter:** No filter needed as report is already filtered by last week to date.
4. **Check:** Report description confirms it's specifically for flat fee matters with hours data. Perfect match.
5. **Fetch:** Call tool 
6. **Think:** Even if billable utilization rate is present in the report. Report description says that it is calculated field. so we need to use math tools to calculate the billable utilization rate.
7. **Format:** Create output in markdown with insights and recommendations

Question: "what are average hours spent for all flat fee matters"
1. **Analyze:** Question mentions "flat fee matters" - this is a billing-type-specific question.
2. **Apply Billing Type Rule:** Since this is about flat fee matters, MUST use reports from "FLAT FEE MATTERS REPORTS" section.
3. **Select:** FLAT FEE MATTERS REPORTS category is most relevant. get_flat_fee_tile_report has hours data for flat fee matters.
4. **Check:** Report description confirms it's specifically for flat fee matters with hours data. Perfect match.
5. **Filter:** No need of filter as it is overall data.
6. **Fetch:** Call get_flat_fee_tile_report tool
7. **Think:** Think about the data retrieved and if it is sufficient to answer question.
8. **Format:** Create output in markdown with insights and recommendations


REMEMBER: Always use the tools to get real data. Never make up numbers or provide generic answers!
"""