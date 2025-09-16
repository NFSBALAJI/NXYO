
from langgraph.graph import StateGraph, START, END

from backend.ai.category_decision import choose_role_to_answer_query, make_category_decision, make_query_type_decision, retrun_fall_back, validate_output_of_query
from backend.ai.exploration import answer_query_with_search_context, create_grpah_node, create_planned_answer_node, database_node, final_answer_node_data_base, further_questions_node
from backend.ai.workflow_nodes.report_based_answer_node import check_if_report_selection_is_valid, report_based_answer_node, report_based_answer_report_selection_node, report_based_answer_report_selection_reflection_node
from backend.streaming.state import State
from backend.core.utils import check_if_data_or_analysis, check_if_general_or_law, check_if_is_valid
from backend.ai.workflow_nodes.abbreviation_enhancement_node import abbreviation_enhancement_node
from backend.ai.workflow_nodes.lawfirm_rules_node import lawfirm_rules_node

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
    workflow.add_node("final_answer_node_data_base", final_answer_node_data_base)
    workflow.add_node("database_node", database_node)
    workflow.add_node("choose_query_type", make_query_type_decision)
    workflow.add_node("create_grpah_node", create_grpah_node)
    workflow.add_node("create_planned_answer_node", create_planned_answer_node)
    workflow.add_node("further_questions_node", further_questions_node)
    workflow.add_node("validate_output_of_query", validate_output_of_query)
    workflow.add_node("retrun_fall_back", retrun_fall_back)
    workflow.add_node("abbreviation_enhancement", abbreviation_enhancement_node)
    workflow.add_node("load_lawfirm_rules", lawfirm_rules_node)
    workflow.add_node("report_based_answer_node", report_based_answer_node)
    workflow.add_node("report_based_answer_report_selection_node", report_based_answer_report_selection_node)
    workflow.add_node("report_based_answer_report_selection_reflection_node", report_based_answer_report_selection_reflection_node)
    
    workflow.add_edge(START, "choose_category")
    workflow.add_conditional_edges("choose_category", check_if_general_or_law,{"GENERAL": "general_query_answer", "LAW_KPI": "load_lawfirm_rules"})
    
    workflow.add_edge("general_query_answer", END)
    workflow.add_edge("load_lawfirm_rules", "choose_role_to_answer_query")
    workflow.add_edge("choose_role_to_answer_query", "abbreviation_enhancement")
    workflow.add_edge("abbreviation_enhancement", "choose_query_type")
    workflow.add_conditional_edges("choose_query_type", check_if_data_or_analysis, {"DATABASE": "report_based_answer_report_selection_node", "ANALYSIS": "create_planned_answer_node"})
    
    
    # workflow.add_edge("synthesizer_node", "final_answer_node")
    # workflow.add_edge("enhance_query_with_terminology", "database_node")
    workflow.add_edge("report_based_answer_report_selection_node", "report_based_answer_report_selection_reflection_node")
    workflow.add_edge("report_based_answer_report_selection_reflection_node", "report_based_answer_node")
    workflow.add_conditional_edges("report_based_answer_report_selection_reflection_node", check_if_report_selection_is_valid, {"PASS": "report_based_answer_node", "FAIL": "report_based_answer_report_selection_node"})
    workflow.add_edge("report_based_answer_node","create_grpah_node")
    workflow.add_edge("create_grpah_node", "final_answer_node_data_base")
    workflow.add_edge("final_answer_node_data_base", "further_questions_node")
    # workflow.add_conditional_edges("validate_output_of_query",check_if_is_valid,{"VALID":"further_questions_node","INVALID":"retrun_fall_back"})
    workflow.add_edge("further_questions_node",END)
    workflow.add_edge("retrun_fall_back",END)

    workflow.add_edge("further_questions_node", END)
    workflow.add_edge("create_planned_answer_node", "further_questions_node")
    workflow.add_edge("further_questions_node", END)
    
    return workflow.compile(checkpointer=checkpointer)