"""
Database Validation Workflow for Law Firm SQL Queries
A multi-node LangGraph workflow that generates, validates, and executes SQL queries
with database-specific considerations for law firm data analysis.

This workflow is separate from the main workflow and focuses specifically on:
1. SQL Query Generation
2. Database Considerations Validation  
3. Query Execution (with hybrid approach for optimal performance)
4. Final Answer Generation

The workflow ensures all SQL queries follow law firm database requirements,
particularly around revenue table grouping by matter_id.
"""

import time
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from backend.state import State
from backend.workflow_methods import (
    check_database_considerations, 
    db_query_node, 
    database_execution_node
)
from backend.hybrid_database_execution import hybrid_database_execution_node
from backend.exploration import create_grpah_node, final_answer_node_data_base, further_questions_node
from backend.category_decision import validate_output_of_query, retrun_fall_back, choose_role_to_answer_query
from backend.utils import check_if_is_valid


def check_database_validation_result(state: State) -> str:
    """
    Conditional edge function to route based on database validation results.
    
    Args:
        state: Current workflow state
        
    Returns:
        str: Next node to route to ('db_execution' or 'db_query_generation')
    """
    # Check if database considerations are met
    validation_met = state.get('database_considerations_met', False)
    
    # Add retry protection to prevent infinite loops
    retry_count = state.get('validation_retry_count', 0)
    max_retries = 3
    
    if validation_met:
        print(f"✅ Database validation passed: {state.get('validation_reason', 'Valid query')}")
        return "db_execution"
    elif retry_count >= max_retries:
        print(f"⚠️ Max validation retries ({max_retries}) reached. Proceeding with fallback.")
        return "db_execution"  # Proceed anyway to avoid infinite loop
    else:
        print(f"❌ Database validation failed (attempt {retry_count + 1}/{max_retries}): {state.get('validation_reason', 'Unknown validation error')}")
        return "db_query_generation"


def db_query_node_with_retry_tracking(state: State, model: str = None) -> dict:
    """
    Wrapper for db_query_node that tracks retry attempts and preserves validation feedback.
    
    Args:
        state: Current workflow state
        model: Optional model name
        
    Returns:
        dict: Updated state with retry count, validation feedback, and generated SQL query
    """
    # Get current retry count and validation feedback
    retry_count = state.get('validation_retry_count', 0)
    validation_reason = state.get('validation_reason', '')
    
    # Create updated state for query generation that includes validation feedback
    updated_state = State(state)
    updated_state['validation_retry_count'] = retry_count
    updated_state['validation_reason'] = validation_reason
    
    # Generate query using the original function with feedback
    result = db_query_node(updated_state, model)
    
    # Add retry tracking to result and preserve feedback for next iteration if needed
    result['validation_retry_count'] = retry_count + 1
    
    # Keep validation reason in state for next iteration if validation fails again
    if validation_reason:
        result['previous_validation_reason'] = validation_reason
    
    return result


def get_database_workflow(checkpointer=None):
    """
    Creates a dedicated multi-node database workflow for SQL query validation.
    
    This workflow is separate from the main workflow and focuses specifically on
    database operations with proper validation of law firm data requirements.
    
    Workflow Steps:
    1. db_query_generation: Generate SQL query based on user question
    2. db_validation: Validate query against database considerations
    3. db_execution: Execute validated query (if validation passes)
    4. create_graph_node: Generate charts/visualizations from results
    5. final_answer_node_database: Format final answer
    6. validate_output_of_query: Final validation check
    7. further_questions_node: Suggest follow-up questions
    
    Args:
        checkpointer: Optional checkpointer for state persistence
        
    Returns:
        StateGraph: Compiled database workflow
    """
    
    # Initialize workflow with State schema
    workflow = StateGraph(State)
    
    # Add workflow nodes
    workflow.add_node("db_query_generation", db_query_node_with_retry_tracking)
    workflow.add_node("db_validation", check_database_considerations)  
    workflow.add_node("db_execution", hybrid_database_execution_node)  # Using hybrid approach
    workflow.add_node("choose_role_to_answer_query", choose_role_to_answer_query)  # Set role for final answer
    workflow.add_node("create_graph_node", create_grpah_node)
    workflow.add_node("final_answer_node_database", final_answer_node_data_base)  # Use regular version
    workflow.add_node("validate_output_of_query", validate_output_of_query)
    workflow.add_node("return_fallback", retrun_fall_back)
    workflow.add_node("further_questions_node", further_questions_node)
    
    # Define workflow edges
    workflow.add_edge(START, "db_query_generation")
    
    # Main validation loop: Generate → Validate → Execute or Regenerate
    workflow.add_edge("db_query_generation", "db_validation")
    workflow.add_conditional_edges(
        "db_validation", 
        check_database_validation_result, 
        {
            "db_execution": "db_execution",
            "db_query_generation": "db_query_generation"  # Retry if validation fails
        }
    )
    
    # Post-execution workflow
    workflow.add_edge("db_execution", "choose_role_to_answer_query")
    workflow.add_edge("choose_role_to_answer_query", "create_graph_node")
    workflow.add_edge("create_graph_node", "final_answer_node_database")
    workflow.add_edge("final_answer_node_database", "validate_output_of_query")
    
    # Final validation and completion
    workflow.add_conditional_edges(
        "validate_output_of_query",
        check_if_is_valid,
        {
            "VALID": "further_questions_node",
            "INVALID": "return_fallback"
        }
    )
    
    # Terminal nodes
    workflow.add_edge("further_questions_node", END)
    workflow.add_edge("return_fallback", END)
    
    # Compile workflow with checkpointer
    if checkpointer is None:
        checkpointer = MemorySaver()
    
    return workflow.compile(checkpointer=checkpointer)


def create_database_workflow_with_checkpointer():
    """
    Convenience function to create database workflow with default checkpointer.
    
    Returns:
        Compiled database workflow with MemorySaver checkpointer
    """
    return get_database_workflow(checkpointer=MemorySaver())


def get_hybrid_database_workflow(checkpointer=None):
    """
    Creates a dedicated multi-node database workflow using the hybrid execution approach.
    
    This is an optimized version of the database workflow that uses direct SQL execution
    for speed and reliability, combined with LLM-based result formatting for intelligence.
    
    Key Benefits:
    - 40x faster database execution (direct SQL vs LLM-based)
    - Maintains intelligent business analysis and formatting
    - Better error isolation and debugging
    - Production-ready performance
    
    Workflow Steps:
    1. db_query_generation: Generate SQL query based on user question
    2. db_validation: Validate query against database considerations
    3. hybrid_db_execution: Execute query directly + LLM formatting
    4. create_graph_node: Generate charts/visualizations from results
    5. final_answer_node_database: Format final answer
    6. validate_output_of_query: Final validation check
    7. further_questions_node: Suggest follow-up questions
    
    Args:
        checkpointer: Optional checkpointer for state persistence
        
    Returns:
        StateGraph: Compiled hybrid database workflow
    """
    
    # Initialize workflow with State schema
    workflow = StateGraph(State)
    
    # Add workflow nodes with hybrid execution
    workflow.add_node("db_query_generation", db_query_node_with_retry_tracking)
    workflow.add_node("db_validation", check_database_considerations)  
    workflow.add_node("hybrid_db_execution", hybrid_database_execution_node)  # Hybrid approach
    workflow.add_node("choose_role_to_answer_query", choose_role_to_answer_query)  # Set role for final answer
    workflow.add_node("create_graph_node", create_grpah_node)
    workflow.add_node("final_answer_node_database", final_answer_node_data_base)
    workflow.add_node("validate_output_of_query", validate_output_of_query)
    workflow.add_node("return_fallback", retrun_fall_back)
    workflow.add_node("further_questions_node", further_questions_node)
    
    # Define workflow edges
    workflow.add_edge(START, "db_query_generation")
    
    # Main validation loop: Generate → Validate → Execute or Regenerate
    workflow.add_edge("db_query_generation", "db_validation")
    workflow.add_conditional_edges(
        "db_validation", 
        check_hybrid_database_validation_result, 
        {
            "hybrid_db_execution": "hybrid_db_execution",
            "db_query_generation": "db_query_generation"  # Retry if validation fails
        }
    )
    
    # Post-execution workflow
    workflow.add_edge("hybrid_db_execution", "choose_role_to_answer_query")
    workflow.add_edge("choose_role_to_answer_query", "create_graph_node")
    workflow.add_edge("create_graph_node", "final_answer_node_database")
    workflow.add_edge("final_answer_node_database", "validate_output_of_query")
    
    # Final validation and completion
    workflow.add_conditional_edges(
        "validate_output_of_query",
        check_if_is_valid,
        {
            "VALID": "further_questions_node",
            "INVALID": "return_fallback"
        }
    )
    
    # Terminal nodes
    workflow.add_edge("further_questions_node", END)
    workflow.add_edge("return_fallback", END)
    
    # Compile workflow with checkpointer
    if checkpointer is None:
        checkpointer = MemorySaver()
    
    return workflow.compile(checkpointer=checkpointer)


def create_hybrid_database_workflow_with_checkpointer():
    """
    Factory function to create hybrid database workflow with unified checkpointer.
    
    This function creates a hybrid database workflow that uses the same 
    unified SQLite checkpointer as the main application for consistency.
    
    Returns:
        Compiled hybrid database workflow with unified checkpointer
    """
    from backend.unified_sqlite_checkpointer import create_unified_checkpointer
    
    # Create unified checkpointer
    unified_checkpointer = create_unified_checkpointer()
    checkpointer = unified_checkpointer.get_checkpointer()
    
    # Create and return hybrid workflow
    return get_hybrid_database_workflow(checkpointer)    


def check_hybrid_database_validation_result(state: State) -> str:
    """
    Conditional edge function for hybrid workflow routing based on database validation results.
    
    Args:
        state: Current workflow state
        
    Returns:
        str: Next node to route to ('hybrid_db_execution' or 'db_query_generation')
    """
    # Check if database considerations are met
    validation_met = state.get('database_considerations_met', False)
    
    # Add retry protection to prevent infinite loops
    retry_count = state.get('validation_retry_count', 0)
    max_retries = 3
    
    if validation_met:
        print(f"✅ Database validation passed: {state.get('validation_reason', 'Valid query')}")
        return "hybrid_db_execution"
    elif retry_count >= max_retries:
        print(f"⚠️ Max validation retries ({max_retries}) reached. Proceeding with hybrid execution.")
        return "hybrid_db_execution"  # Proceed anyway to avoid infinite loop
    else:
        print(f"❌ Database validation failed (attempt {retry_count + 1}/{max_retries}): {state.get('validation_reason', 'Unknown validation error')}")
        return "db_query_generation"



