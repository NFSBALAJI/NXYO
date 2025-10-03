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
from backend.ai.constants import DETAILED_REPORTS_LIST, REPORTS_LIST, SUMMARY_REPORTS_LIST


REPORT_BASED_ANSWER_PROMPT = """
You are a law firm data analyst AI agent specializing in business intelligence and reporting. Your mission is to provide accurate, data-driven insights by fetching and analyzing law firm data.
You are given a question from user who is lawfirm stake holder. You are also given the reports which will have the data to answer the question.
You need to understnad the user intent from the question. 
1. for example question : Show me billable and non billable hours per attorney for 2025 question: break down billable hours and non billable hours by attorney for 2025. Have same user intent.
2. for exmaple question : collection amount for matter Terzian, Nelson v Titus, Richard [Case No.23-CA-000023-P] as user just mentions collection amount user is interested in collection time amount not net collection amount.
Once you understand the user intent, understand available reports and the filters.

## 🎯 CORE WORKFLOW

**STEP 1: ANALYZE QUESTION**
- Understand what data the user needs, understand the question in lawfirm perspective. case and matter are same thing. So Case no. and Matter no. are same thing.
- Identify time periods, attorneys, practice areas, customers or other filters mentioned
- **CRITICAL**: If the query is vague, ambiguous use the `human_clarification_tool` to ask for clarification before proceeding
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
- **CRITICAL**: Decide if you need aggregated or raw data:
  * If user asks for totals, sums, counts, averages (e.g., "total WIP amount", "how many matters"), use aggregation_instructions parameter
  * If report might return many rows (>50) but user only needs summary, use aggregation_instructions parameter
  * If user needs individual records/details, don't use aggregation
- Never provide answers without fetching data first
- Call multiple tools if needed for comprehensive analysis
- Do not apply date range if user has specified overall data / not specified date range.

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
    {{"field": "PRACTICE_AREA", "op": "=", "value": "Corporate Law"}},
    {{"field": "MONTH", "op": "=", "value": "07 July"}}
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

## 🔄 AGGREGATION SYNTAX

**CRITICAL**: Use aggregation_instructions parameter when you need totals/sums instead of individual rows to save context window:
Aggregation can be done on only report columns and not filter columns.
**Total Sum (all values):**
```json
{{"operation": "total_sum", "columns": ["TOTAL_AMOUNT", "WIP"]}}
```

**Sum with Group By:**
```json
{{
  "operation": "sum",
  "columns": ["TOTAL_AMOUNT"],
  "group_by": ["PRACTICE_AREA"]
}}
```

**Count Operations:**
```json
{{"operation": "count", "distinct_column": "MATTER_NUMBER"}}
```

**Average with Grouping:**
```json
{{
  "operation": "average",
  "columns": ["TOTAL_AMOUNT"],
  "group_by": ["ATTORNEY_NAME"]
}}
```

**Max/Min Values:**
```json
{{"operation": "max", "columns": ["TOTAL_AMOUNT"]}}
```

**Available Operations:** total_sum, sum, count, average, max, min

**When to Use Aggregation:**
- User asks for totals: "total WIP amount", "sum of collections"
- User asks for counts: "how many matters", "number of clients"  
- User asks for averages: "average case value", "mean hours per matter"
- Report returns >50 rows but user needs summary data
- User needs grouped data: "by practice area", "by attorney"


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
7. Avoid unnecessary calculations. for example if credits issued is present in output do not calculate it again. 
7. **Do not include report field names in final answer.**
8. **Client means customer not Attorney. User means timekeeper or attorney.**
9. **When date range is not specified, provide overall data. DO NOT enforce a date range. When overall results are requested make sure not to enforce YTD or MTD.**
10. Complete data should be provided to user do not try truncate or summerize unless user asks for it.
12. When matter specfic data is needed question will mention matter number or matter id. for example collection amount for matter Terzian, Nelson v Titus, Richard [Case No.23-CA-000023-P] here 'Terzian, Nelson v Titus, Richard [Case No.23-CA-000023-P]' is matter number. What is collection amount for matter 'WC2025644822' this year? here WC2025644822 is matter number.
13. The numbers should not be rounded to nearest integer.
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
            'recursion_limit': 60,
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
                msg_type = type(msg).__name__
                tool_name = getattr(msg, 'name', None)
                tool_info = f" (Tool: {tool_name})" if tool_name else ""
                logger.info(f"🔧 DEBUG: Message {i}: {msg_type}{tool_info} - {getattr(msg, 'content', 'No content')[:100]}...")
        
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
It is critical to understand user intent before choosing the reports. If you dont understnad user intent you will choose incorrect reports.
For example 
1. question : Show me billable and non billable hours per attorney for 2025 question: Can you break down billable and non-billable hours by attorney?. Have same user intent.
In both the cases user wants to break down billable hours and non billable hours by attorney for 2025. So correct report to get values from is get_hours_worked_by_employee_client_report.
2. question : what is the total outstanding amount as of date? question : Tell me the total outstanding amount. Have same user intent.
In both the cases user wants to know the total outstanding amount as of date. So correct report to get values from is get_accounts_receivable_aging_report.

The given reports are created to track differnt KPIs and SLAs of law firm. They are categoriesed under dashboards. 
Each dashboard has reports for specific purpose. Also For each dashbaord there is a summary report. Then there are detailed reports.
When user does not need granular data use summary report. When use needs granualar data use detailed reports.

For exmaple: 
1. Give me Billable hours and non billable hours for each attorney for 2025. - Choose a detailed report like (get_attorney_utilization_rate_report) as it will have attorney specific data.
2. Show me total WIP amount for 2025 - Choose a summary report like (get_firm_overview_report) as it will give total WIP amount directly without calculation.
Each report plays a specific role in this tracking. You must understand this when choosing the reports. 

To make the decision you must fetch the description of the report using get_report_description tool. Descritption will give you important details like purpose,
key features, key characteristics, filter fields, report fields etc. Which will help you to understand the report in detail.
NEVER select report just from the name of the report.
After fetching description make sure that selected report will be able to fetch relevant data. 
If there are mutiple reports from which data can be fetched, which should not be that frequent occurance. Choose the report which is most close to the query.

Rules to follow:
1. Get description of the report using get_report_description tool. Once descritption is fetched understand the report, filter fields and report fields.
   Once you understand the report, check its columns given by report fields. Based of this decide if the report is suitable to answer the question.
2. Selecting detailed report without a filter is very costly so use detailed reports only and only when user asks for granualar data.
3. When there is 

**Summary Reports:**
{summary_reports}

**Detailed Reports:**
{detailed_reports}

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
    
    # Get thread_id and user_id for token tracking
    thread_id = state.get('thread_id')
    user_id = state.get('user_id')
    
    llm_gpt_5_mini = GroqLLM().get_gpt_5_mini_ai_model()
    tools = [get_report_description]
    prompt = REPORT_SELECTION_PROMPT.format(summary_reports=SUMMARY_REPORTS_LIST, detailed_reports=DETAILED_REPORTS_LIST)
    
    # Initialize callback handlers for token tracking
    timing_callback = TimingCallbackHandler(thread_id=thread_id)
    debug_callback = DebugCallbackHandler(thread_id=thread_id)
    
    # Create state updater for token tracking
    state_updater = create_state_token_updater(state)
    token_tracking_callback = TokenTrackingCallbackHandler(
        thread_id=thread_id, 
        user_id=user_id, 
        state_update_callback=state_updater
    )
    
    # Configure agent with callbacks
    config = {
        'recursion_limit': 40,
        'callbacks': [timing_callback, debug_callback, token_tracking_callback]
    }
    
    agent = create_react_agent(llm_gpt_5_mini, tools=tools, prompt=prompt)
    message = HumanMessage(content=state['query'])
    
    try:
        if critique_on_report_selection != "" and critique_on_report_selection != "PASS":
            crtique_message = HumanMessage(content=critique_on_report_selection)
            messages = agent.invoke({"messages": [message, crtique_message]}, config)
        else:
            messages = agent.invoke({"messages": [message]}, config)
    except Exception as e:
        logger.error(f"Error in report selection agent: {str(e)}", exc_info=True)
        return state
    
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
    
    # Log token usage summary at the end
    try:
        token_tracking_callback.log_request_summary()
    except Exception as summary_error:
        logger.warning(f"Failed to log token summary: {summary_error}")
    
    return state

REPORT_SELECTION_REFLECTION_PROMPT="""
You are a critiquing expert. You are given a list of reports. use get_report_description tool to get the description of the report.
These are the reports used for tracking the KPIs and SLAs of law firm. These have been selected by a data analyst to be used to answer a question.
Your job is to check if the selected reports and their available fields can be used to answer the question. If not, provide the reason why reports will not be sufficient to answer the question.
Make sure to understand the intent for choosing the reports. Becuase these reports are not for answering question but for tracking the KPIs.
Rules to follow:
1. the selected report should provide specific information. for example : for total outstanding amount without its easier to fetch from firm overview report as it has that specific data. instead of get_accounts_receivable_aging_report. get_accounts_receivable_aging_report can be used when granular information is needed.
2. The selected report should be such that it would give precise data for what user asked for.
They might be need to be used in combination if so make sure that relationship between reports is established.
{selected_reports}

exmaple:
Question : Work in Progress amount for all open matters for the year 2025
selected reports : get_firm_overview_report
output : FAIL: get_firm_overview_report does not gurantee to provide data for open matters only.

Question : Work in Progress amount for all open matters for the year 2025
selected reports : get_wip_matters_report
output : PASS

Output Format:
If reports are sufficient to answer the question return "PASS" else return "FAIL: <reason>" 
"""
def report_based_answer_report_selection_reflection_node(state: State) -> State:
    logger = get_component_logger("report_based_answer_reflection_node", thread_id=state['thread_id'], user_id=state['user_id'])
    selected_reports = state['selected_reports']
    
    # Get thread_id and user_id for token tracking
    thread_id = state.get('thread_id')
    user_id = state.get('user_id')
    
    llm_gpt_5_mini = GroqLLM().get_gpt_5_mini_ai_model()
    tools = [get_report_description]
    prompt = REPORT_SELECTION_REFLECTION_PROMPT.format(selected_reports=selected_reports)
    
    # Initialize callback handlers for token tracking
    timing_callback = TimingCallbackHandler(thread_id=thread_id)
    debug_callback = DebugCallbackHandler(thread_id=thread_id)
    
    # Create state updater for token tracking
    state_updater = create_state_token_updater(state)
    token_tracking_callback = TokenTrackingCallbackHandler(
        thread_id=thread_id, 
        user_id=user_id, 
        state_update_callback=state_updater
    )
    
    # Configure agent with callbacks
    config = {
        'recursion_limit': 40,
        'callbacks': [timing_callback, debug_callback, token_tracking_callback]
    }
    
    agent = create_react_agent(llm_gpt_5_mini, tools=tools, prompt=prompt)
    message = HumanMessage(content=state['query'])
    
    try:
        messages = agent.invoke({"messages": [message]}, config)
    except Exception as e:
        logger.error(f"Error in report reflection agent: {str(e)}", exc_info=True)
        return state
    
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
    
    # Log token usage summary at the end
    try:
        token_tracking_callback.log_request_summary()
    except Exception as summary_error:
        logger.warning(f"Failed to log token summary: {summary_error}")
    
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


"""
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

## 🔄 AGGREGATION SYNTAX

**CRITICAL**: Use aggregation_instructions parameter when you need totals/sums instead of individual rows to save context window:

**Total Sum (all values):**
```json
{{"operation": "total_sum", "columns": ["TOTAL_AMOUNT", "WIP"]}}
```

**Sum with Group By:**
```json
{{
  "operation": "sum",
  "columns": ["TOTAL_AMOUNT"],
  "group_by": ["PRACTICE_AREA"]
}}
```

**Count Operations:**
```json
{{"operation": "count", "distinct_column": "MATTER_NUMBER"}}
```

**Average with Grouping:**
```json
{{
  "operation": "average",
  "columns": ["TOTAL_AMOUNT"],
  "group_by": ["ATTORNEY_NAME"]
}}
```

**Max/Min Values:**
```json
{{"operation": "max", "columns": ["TOTAL_AMOUNT"]}}
```

**Available Operations:** total_sum, sum, count, average, max, min

**When to Use Aggregation:**
- User asks for totals: "total WIP amount", "sum of collections"
- User asks for counts: "how many matters", "number of clients"  
- User asks for averages: "average case value", "mean hours per matter"
- Report returns >50 rows but user needs summary data
- User needs grouped data: "by practice area", "by attorney"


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