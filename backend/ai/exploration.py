
from backend.logging.logging_config import get_component_logger

from langchain_core.globals import set_verbose


# Import refactored modules
from backend.ai.callbacks import TimingCallbackHandler, DebugCallbackHandler, WebSocketProgressCallbackHandler
from backend.ai.workflow_nodes import (
    create_planned_answer_node,
    final_answer_node_data_base,
    further_questions_node,
    create_grpah_node,
    answer_query_with_search_context
)
# database_node removed - no longer used in workflow

set_verbose(True)

# Initialize logger for exploration module
exploration_logger = get_component_logger("exploration")

# Re-export all functions for backward compatibility
__all__ = [
    'TimingCallbackHandler',
    'DebugCallbackHandler', 
    'WebSocketProgressCallbackHandler',
    'database_node',
    'create_planned_answer_node',
    'final_answer_node_data_base',
    'further_questions_node',
    'create_grpah_node',
    'answer_query_with_search_context'
]

"""TODO: customer_contacts table has PII information.
matter_activities exclude flag y or n.
"""