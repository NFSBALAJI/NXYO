import uuid

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph, START, END

from backend.category_decision import choose_role_to_answer_query, make_category_decision, make_query_type_decision, retrun_fall_back, validate_output_of_query
from backend.db_tools import get_info_from_db
from backend.exploration import answer_query_with_search_context, assign_steps_node, create_grpah_node, create_planned_answer_node, create_sections_node, database_node, explorer_node, final_answer_node, final_answer_node_data_base, further_questions_node, synthesizer_node
from backend.hybrid_database_execution import hybrid_database_execution_node
from backend.plan import create_plan_to_answer_query, get_user_input_and_improve_plan
from backend.state import State
from backend.utils import check_if_data_or_analysis, check_if_general_or_law, check_if_is_valid
from backend.workflow_methods import *


def get_workflow(checkpointer=None):
    """
    Creates a workflow for the LLM to process queries.
    
    Args:
        checkpointer: Optional checkpointer instance. If None, creates a new unified checkpointer.
                     This allows for efficient reuse of checkpointer instances.
    """

    # Define the workflow
    workflow = StateGraph(State)
    
    # Note: For async checkpointer, initialization is handled in main.py
    # The checkpointer parameter is expected to be already initialized
    
    # Add nodes
    workflow.add_node("choose_category", make_category_decision)
    workflow.add_node("general_query_answer", answer_query_with_search_context)
    workflow.add_node("choose_role_to_answer_query", choose_role_to_answer_query)
    workflow.add_node("create_plan_to_answer_query", create_plan_to_answer_query)
    workflow.add_node("get_user_input_and_improve_plan", get_user_input_and_improve_plan)
    workflow.add_node("explorer_node", explorer_node)
    workflow.add_node("assign_steps_node", assign_steps_node)
    workflow.add_node("synthesizer_node", synthesizer_node)
    workflow.add_node("final_answer_node", final_answer_node)
    workflow.add_node("final_answer_node_data_base", final_answer_node_data_base)
    workflow.add_node("get_info_from_db", get_info_from_db)
    workflow.add_node("database_node", database_node)
    workflow.add_node("choose_query_type", make_query_type_decision)
    workflow.add_node("create_grpah_node", create_grpah_node)
    workflow.add_node("create_planned_answer_node", create_planned_answer_node)
    workflow.add_node("further_questions_node", further_questions_node)
    workflow.add_node("create_sections_node", create_sections_node)
    workflow.add_node("validate_output_of_query", validate_output_of_query)
    workflow.add_node("retrun_fall_back", retrun_fall_back)
    
    
    workflow.add_edge(START, "choose_category")
    workflow.add_conditional_edges("choose_category", check_if_general_or_law,{"GENERAL": "general_query_answer", "LAW_KPI": "choose_role_to_answer_query"})
    workflow.add_edge("general_query_answer", END)
    workflow.add_edge("choose_role_to_answer_query", "choose_query_type")
    workflow.add_conditional_edges("choose_query_type", check_if_data_or_analysis, {"DATABASE": "database_node", "ANALYSIS": "create_planned_answer_node", "REPORT": "create_sections_node"})
    
    # New database workflow edges

    # workflow.add_edge("create_plan_to_answer_query_v2", END)
    # workflow.add_edge("data_node", END)
    # workflow.add_conditional_edges(
    #     "create_plan_to_answer_query",
    #     assign_steps_node,
    #     ["explorer_node"]
    # )
    workflow.add_edge("explorer_node","synthesizer_node")
    # workflow.add_edge("synthesizer_node", "final_answer_node")
    workflow.add_edge("database_node","create_grpah_node")
    workflow.add_edge("create_grpah_node", "final_answer_node_data_base")
    workflow.add_edge("final_answer_node_data_base", "validate_output_of_query")
    workflow.add_conditional_edges("validate_output_of_query",check_if_is_valid,{"VALID":"further_questions_node","INVALID":"retrun_fall_back"})
    workflow.add_edge("further_questions_node",END)
    workflow.add_edge("retrun_fall_back",END)

    workflow.add_edge("further_questions_node", END)
    # workflow.add_edge("final_answer_node", END)
    workflow.add_edge("create_planned_answer_node", "further_questions_node")
    workflow.add_edge("final_answer_node", "further_questions_node")
    workflow.add_edge("further_questions_node", END)

    workflow.add_edge("create_sections_node", END)
    
    return workflow.compile(checkpointer=checkpointer)