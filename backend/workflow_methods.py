import os
from dotenv import load_dotenv
from langchain.tools import tool
from backend.category_decision import make_category_decision, make_query_type_decision, choose_role_to_answer_query
from backend.plan import create_plan_to_answer_query, create_plan_to_answer_query_v2, get_user_input_and_improve_plan
from backend.db_tools import get_sql_toolkit, get_db_dialect, get_info_from_db
from backend.exploration import explorer_node, assign_steps_node, synthesizer_node, final_answer_node, final_answer_node_data_base, create_grpah_node, create_planned_answer_node, further_questions_node
from backend.utils import get_description_from_role_json, check_if_general_or_law, check_if_data_or_analysis

load_dotenv()
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

@tool
def current_date_tool() -> str:
    """
    Returns the current date in YYYY-MM-DD format.
    """
    from datetime import datetime
    return datetime.now().strftime("%Y-%m-%d")

