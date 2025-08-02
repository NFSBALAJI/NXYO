"""
Nyxo Backend Package

This package contains all the backend modules organized by functionality.
"""

# Core modules
from .core.config import *
from .core.auth import *
from .core.utils import *

# Database modules
from .database.sqlite_db import SQLiteDB
from .database.oracle_db import OracleDB
from .database.unified_sqlite_checkpointer import create_unified_checkpointer
from .database.unified_db_manager import create_database_manager

# AI modules
from .ai.llm_model import GroqLLM
from .ai.workflow import get_workflow
from .ai.plan import create_plan_to_answer_query, get_user_input_and_improve_plan
from .ai.category_decision import choose_role_to_answer_query, make_category_decision, make_query_type_decision
from .ai.exploration import database_node, create_planned_answer_node, answer_query_with_search_context

# User management modules
from .user_management.user_agent_pool import *
from .user_management.user_connection_pool import *
from .user_management.user_pool_utils import UserPoolUtils

# Streaming modules
from .streaming.progress_streaming import *
from .streaming.state import *

# Logging modules
from .logging.logging_config import *
from .logging.logger_utils import *

# Version info
__version__ = "1.0.0"
