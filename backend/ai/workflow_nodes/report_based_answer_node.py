import uuid
import time
from datetime import datetime
from typing import Annotated, List, Dict, Any, NotRequired
from langchain.tools import BaseTool, tool
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage, human
from langgraph.prebuilt import create_react_agent
from langgraph.prebuilt.chat_agent_executor import AgentState
from backend.ai.Prompts import REPORT_BASED_ANSWER_PROMPT, REPORT_BASED_ANSWER_PROMPT_V2, REPORT_SELECTION_PROMPT, REPORT_SELECTION_REFLECTION_PROMPT
from backend.ai.ai_tools import InternalToolkit, MathsToolkit, calculate, edit_file, format_large_number_tool, ls, read_file, human_clarification_tool, todays_date_tool
from backend.ai.llm_model import GroqLLM
from backend.ai.report_tools.reports_toolkit import ReportsToolkit, get_report_description
from backend.ai.callbacks import DebugCallbackHandler, WebSocketProgressCallbackHandler, TimingCallbackHandler, TokenTrackingCallbackHandler, ReportAnalysisLoggingCallback
from backend.logging.logging_config import get_component_logger
from backend.logging.logger_utils import log_error_with_context
from backend.core.utils import retry_on_rate_limit
from backend.ai.utils.token_utils import create_state_token_updater
from backend.streaming.state import State, file_reducer
from backend.ai.constants import DETAILED_REPORTS_LIST, REPORTS_LIST, SUMMARY_REPORTS_LIST


class reportAgentState(AgentState):
    user_id: str
    thread_id: str
    schema: str
    files: Annotated[NotRequired[dict[str,str]], file_reducer]

@tool
def report_based_answer_subagent(query: str, critique_on_report_selection: str):
    """ 
    This is a subagent that is used to select the report that are needed to answer the question.
    arguements:
    - query: the question to answer
    - critique_on_report_selection: the critique on the report selection (only  if the reason does not match the report description)
    return: the selected report1: REASON: reason for selecting the report1, report2: REASON: reason for selecting the report2, ...
    """
    logger = get_component_logger("report_based_answer_subagent")
    llm_gpt_5_mini = GroqLLM().get_gpt_5_mini_ai_model()
    tools = [get_report_description, human_clarification_tool, todays_date_tool]
    prompt = REPORT_SELECTION_PROMPT.format(summary_reports=SUMMARY_REPORTS_LIST, detailed_reports=DETAILED_REPORTS_LIST)
    agent = create_react_agent(llm_gpt_5_mini, tools=tools, prompt=prompt)
    message = HumanMessage(content=query)
    config = {
        'recursion_limit': 40
    }
    if critique_on_report_selection != "" and critique_on_report_selection != "PASS":
        crtique_message = HumanMessage(content=critique_on_report_selection)
        messages = agent.invoke({"messages": [message, crtique_message]}, config)
    else:
        messages = agent.invoke({"messages": [message]}, config)
    content = GroqLLM.fetch_llm_response_gpt5(messages, logger)
    return content

def report_based_answer_node(state: State) -> State:
    """
    Report-based answer node that uses streaming and progress callbacks similar to database_node.
    Provides real-time progress updates during report analysis and generation.
    """
    # Get thread_id and user_id for logging correlation
    thread_id = getattr(state, '_thread_id', None) or state.get('thread_id') or str(uuid.uuid4())
    user_id = state.get('user_id')
    logger = get_component_logger("report_based_answer_node", thread_id=thread_id, user_id=user_id)
    # Get lawfirm rules - handle case where lawfirm_rules might be None or missing
    lawfirm_rules_dict = state.get('lawfirm_rules') or {}
    lawfirm_rules = lawfirm_rules_dict.get('rules', []) if isinstance(lawfirm_rules_dict, dict) else []
    
    # Safely extract mandatory and intelligently rules
    mandatory_rules = [rule for rule in lawfirm_rules if isinstance(rule, dict) and rule.get('apply') == 'always']
    mandatory_rules_string = "\n".join([f"- {rule.get('description', '')}" for rule in mandatory_rules]) if mandatory_rules else "None"
    intelligently_rules = [rule for rule in lawfirm_rules if isinstance(rule, dict) and rule.get('apply') == 'intelligently']
    intelligently_rules_string = "\n".join([f"- {rule.get('description', '')}" for rule in intelligently_rules]) if intelligently_rules else "None"

    logger.info("Entering report based answer node", extra={
        "workflow_step": "report_based_answer_node_start",
        "thread_id": thread_id,
        "user_id": user_id
    })
    # selected_reports = state.get('selected_reports')
    # if selected_reports == "":
    #     return {"complete_context": "Error: No reports selected"}
    print(f"[{datetime.now().isoformat()}] Entering report_based_answer_node...")
    total_start_time = time.time()
    
    if not user_id:
        print("[REPORT NODE ERROR] No user_id found in state")
        return {"complete_context": "Error: User authentication required for report access"}
    
    try:
        # Initialize toolkits
        report_toolkit = ReportsToolkit()
        # selected_reports_tools = []
        # for tool in toolkit.get_tools():
        #  for report_name in selected_reports:
        #     new_tool_name = report_name.split(":Reason:")[0]
        #     if tool.name == new_tool_name:
        #         selected_reports_tools.append(tool)
        # selected_report_tool_name_and_description = construct_selected_report_tool_name_and_description(selected_reports_tools)
        internal_toolkit = InternalToolkit()
        maths_toolkit = MathsToolkit()
        # tools = 
        tools = report_toolkit.get_tools()
        tools.extend([ ls, read_file, edit_file, human_clarification_tool,get_report_description,report_based_answer_subagent,calculate])
        # tools.extend(maths_toolkit.get_tools())
        tools.extend(internal_toolkit.get_tools())

        
        prompt = REPORT_BASED_ANSWER_PROMPT_V2.format(mandatory_rules=mandatory_rules_string, intelligent_rules=intelligently_rules_string)
        
        llm_gpt_5 = GroqLLM().get_gpt_5_ai_model()
        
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
            'recursion_limit': 100,
            'callbacks': [timing_callback, debug_callback, websocket_progress_callback, token_tracking_callback, report_logging_callback]
        }
        
        send_report_progress("🧠 Nyxo is analyzing your report requirements...")
        
        agent = create_react_agent(llm_gpt_5, tools=tools, prompt=prompt, state_schema=reportAgentState)
        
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
        
        return {'answer': content}
        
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



def report_based_answer_report_selection_node(state: State) -> State:
    logger = get_component_logger("report_based_answer_report_selection_node", thread_id=state['thread_id'], user_id=state['user_id'])
    critique_on_report_selection = ""
    if 'critique_on_report_selection' in state and state['critique_on_report_selection'] != "PASS":
        critique_on_report_selection = state['critique_on_report_selection']
    
    # Get thread_id and user_id for token tracking
    thread_id = state.get('thread_id')
    user_id = state.get('user_id')
    selection_failure_count = state.get('selection_failure_count')
    if not selection_failure_count:
        selection_failure_count = 0

    llm_gpt_5_mini = GroqLLM().get_gpt_5_mini_ai_model()
    tools = [get_report_description, human_clarification_tool, todays_date_tool]
    prompt = REPORT_SELECTION_PROMPT.format(summary_reports=SUMMARY_REPORTS_LIST, detailed_reports=DETAILED_REPORTS_LIST, selection_failure_count=selection_failure_count)
    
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
    state['selection_failure_count'] = selection_failure_count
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

def report_based_answer_report_selection_reflection_node(state: State) -> State:
    logger = get_component_logger("report_based_answer_reflection_node", thread_id=state['thread_id'], user_id=state['user_id'])
    selected_reports = state['selected_reports']
    
    # Get thread_id and user_id for token tracking
    thread_id = state.get('thread_id')
    user_id = state.get('user_id')
    selection_failure_count = state.get('selection_failure_count')
    llm_gpt_5_mini = GroqLLM().get_gpt_5_mini_ai_model()
    tools = [get_report_description,todays_date_tool]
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
        state['selection_failure_count'] = selection_failure_count + 1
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
      report_tool_name_and_description += f"Name **{tool.name}** - Description \n{tool.description}\n"
   return report_tool_name_and_description


def report_tool_node(state: State) -> State:
    """
    Report tool node that processes ToolMessage inputs from LLM for reports tool
    and returns tool output. This node handles individual report tool execution
    without being part of the main workflow.
    """
    # Get thread_id and user_id for logging correlation
    thread_id = getattr(state, '_thread_id', None) or state.get('thread_id') or str(uuid.uuid4())
    user_id = state.get('user_id')
    logger = get_component_logger("report_tool_node", thread_id=thread_id, user_id=user_id)
    
    logger.info("Entering report tool node", extra={
        "workflow_step": "report_tool_node_start",
        "thread_id": thread_id,
        "user_id": user_id
    })
    
    if not user_id:
        logger.error("No user_id found in state")
        return {"complete_context": "Error: User authentication required for report access"}
    
    try:
        # Initialize the reports toolkit
        toolkit = ReportsToolkit()
        available_tools = toolkit.get_tools()
        
        # Get the tool message from state
        tool_message = state.get('tool_message')
        if not tool_message or not isinstance(tool_message, ToolMessage):
            logger.error("No valid ToolMessage found in state")
            return {"complete_context": "Error: No valid tool message provided"}
        
        # Extract tool name and arguments from the ToolMessage
        tool_name = tool_message.name
        tool_args = tool_message.content if isinstance(tool_message.content, dict) else {}
        
        logger.info(f"Processing report tool: {tool_name}", extra={
            "workflow_step": "report_tool_execution",
            "thread_id": thread_id,
            "tool_name": tool_name,
            "tool_args": tool_args
        })
        
        # Find the matching tool in the toolkit
        target_tool = None
        for tool in available_tools:
            if tool.name == tool_name:
                target_tool = tool
                break
        
        if not target_tool:
            logger.error(f"Report tool not found: {tool_name}")
            return {"complete_context": f"Error: Report tool '{tool_name}' not found"}
        
        # Execute the tool with the provided arguments
        logger.info(f"Executing report tool: {tool_name}")
        tool_output = target_tool.invoke(tool_args)
        
        logger.info(f"Report tool execution completed: {tool_name}", extra={
            "workflow_step": "report_tool_complete",
            "thread_id": thread_id,
            "tool_name": tool_name,
            "output_length": len(str(tool_output)) if tool_output else 0
        })
        
        # Return the tool output
        return {
            "complete_context": str(tool_output),
            "tool_output": tool_output,
            "tool_name": tool_name,
            "execution_successful": True
        }
        
    except Exception as e:
        logger.error(f"Error in report tool node: {str(e)}", exc_info=True)
        return {
            "complete_context": f"Error executing report tool: {str(e)}",
            "execution_successful": False,
            "error": str(e)
        }