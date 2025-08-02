from typing import List, Any, Dict
import uuid
from backend.ai.llm_model import GroqLLM
from backend.ai.Prompts import CREATE_REPORT_SECTIONS_PROMPT, DATA_BASE_NODE_PROMPT, THINGS_TOCONSIDER_FOR_DB, THINGS_TOCONSIDER_FOR_DB_OPTIMIZED, WORKER_PROMPT, FINAL_ANSWER_PROMPT, FINAL_ANSWER_DATABASE_PROMPT, CREATE_CHART_PROMPT, PLAN_AND_ANSWER_PROMPT, SUGGEST_FURTHER_QUESTIONS_PROMPT
from backend.streaming.state import WorkerState, State
from backend.core.utils import get_description_from_role_json
from backend.logging.logging_config import get_component_logger, log_workflow_start, log_workflow_end
from backend.logging.logger_utils import log_llm_interaction, log_database_query, PerformanceMonitor, log_error_with_context
from langchain_tavily import TavilySearch
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.prebuilt import create_react_agent
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.globals import set_verbose, set_debug
from langchain_core.callbacks import BaseCallbackHandler
import time
from datetime import datetime
from typing import Any, Dict, List, Union
from langchain_core.agents import AgentAction, AgentFinish
from langchain_core.outputs import LLMResult

# Import refactored modules
from backend.ai.callbacks import TimingCallbackHandler, DebugCallbackHandler, WebSocketProgressCallbackHandler
from backend.ai.workflow_nodes import (
    explorer_node,
    database_node,
    create_planned_answer_node,
    create_sections_node,
    synthesizer_node,
    final_answer_node,
    final_answer_node_data_base,
    further_questions_node,
    create_grpah_node,
    answer_query_with_search_context,
    assign_steps_node,
    enhance_query_with_terminology,
    get_vector_terminology_enhancer,
    VectorTerminologyEnhancer,
    create_plan
)

set_verbose(True)

# Initialize logger for exploration module
exploration_logger = get_component_logger("exploration")

# Re-export all functions for backward compatibility
__all__ = [
    'TimingCallbackHandler',
    'DebugCallbackHandler', 
    'WebSocketProgressCallbackHandler',
    'explorer_node',
    'database_node',
    'create_planned_answer_node',
    'create_sections_node',
    'synthesizer_node',
    'final_answer_node',
    'final_answer_node_data_base',
    'further_questions_node',
    'create_grpah_node',
    'answer_query_with_search_context',
    'assign_steps_node',
    'enhance_query_with_terminology',
    'get_vector_terminology_enhancer',
    'VectorTerminologyEnhancer',
    'create_plan'
]

"""TODO: customer_contacts table has PII information.
matter_activities exclude flag y or n.
"""