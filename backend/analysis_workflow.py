"""
Analysis Workflow for Law Firm Deep Analysis Queries
A specialized LangGraph workflow that handles complex analysis queries requiring:
1. Multi-step planning
2. Parallel execution of database queries and web searches  
3. Synthesis of internal data with external research
4. Strategic insights and recommendations

This workflow is triggered when query_type is 'ANALYSIS' and provides deeper
business intelligence beyond simple database queries.
"""

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from backend.state import State
from backend.analysis_methods import (
    create_analysis_plan_node,
    parallel_step_executor_node, 
    consolidate_analysis_node,
    final_analysis_answer_node
)
from backend.category_decision import choose_role_to_answer_query, validate_output_of_query, retrun_fall_back
from backend.exploration import create_grpah_node, further_questions_node
from backend.utils import check_if_is_valid


def check_analysis_plan_created(state: State) -> str:
    """
    Check if analysis plan was successfully created.
    
    Args:
        state: Current state
        
    Returns:
        str: Next node to execute
    """
    analysis_plan = state.get('analysis_plan')
    if analysis_plan and analysis_plan.get('steps'):
        return "parallel_execution"
    else:
        return "fallback"


def check_parallel_execution_complete(state: State) -> str:
    """
    Check if parallel execution is complete.
    
    Args:
        state: Current state
        
    Returns:
        str: Next node to execute
    """
    execution_complete = state.get('parallel_execution_complete', False)
    execution_results = state.get('group_execution_results', {})
    
    if execution_complete and execution_results:
        return "consolidate_analysis"
    else:
        return "fallback"


def check_analysis_validation_result(state: State) -> str:
    """
    Check if the final analysis is valid.
    
    Args:
        state: Current state
        
    Returns:
        str: Next node to execute
    """
    is_valid = state.get('is_valid', False)
    if is_valid:
        return "further_questions"
    else:
        return "fallback"


def get_analysis_workflow(checkpointer=None):
    """
    Creates a specialized analysis workflow for complex law firm queries.
    
    This workflow handles queries that require:
    - Multi-step analysis planning
    - Parallel execution of database queries and web searches
    - Synthesis of internal data with external research
    - Strategic insights and recommendations
    
    Workflow Steps:
    1. create_analysis_plan: Generate multi-step analysis plan
    2. parallel_step_executor: Execute steps in parallel groups
    3. consolidate_analysis: Combine all results
    4. choose_role_to_answer_query: Set appropriate role context
    5. create_graph_node: Generate visualizations if applicable
    6. final_analysis_answer: Format final comprehensive answer
    7. validate_output: Validate analysis quality
    8. further_questions: Suggest follow-up questions
    
    Args:
        checkpointer: Optional checkpointer for state persistence
        
    Returns:
        StateGraph: Compiled analysis workflow
    """
    
    # Initialize workflow with State schema
    workflow = StateGraph(State)
    
    # Add analysis workflow nodes
    workflow.add_node("create_analysis_plan", create_analysis_plan_node)
    workflow.add_node("parallel_step_executor", parallel_step_executor_node)
    workflow.add_node("consolidate_analysis", consolidate_analysis_node)
    workflow.add_node("choose_role_to_answer_query", choose_role_to_answer_query)
    workflow.add_node("create_graph_node", create_grpah_node)
    workflow.add_node("final_analysis_answer", final_analysis_answer_node)
    workflow.add_node("validate_output_of_query", validate_output_of_query)
    workflow.add_node("return_fallback", retrun_fall_back)
    workflow.add_node("further_questions_node", further_questions_node)
    
    # Define workflow edges
    workflow.add_edge(START, "create_analysis_plan")
    
    # Analysis planning and execution flow
    workflow.add_conditional_edges(
        "create_analysis_plan",
        check_analysis_plan_created,
        {
            "parallel_execution": "parallel_step_executor",
            "fallback": "return_fallback"
        }
    )
    
    workflow.add_conditional_edges(
        "parallel_step_executor", 
        check_parallel_execution_complete,
        {
            "consolidate_analysis": "consolidate_analysis",
            "fallback": "return_fallback"
        }
    )
    
    # Post-analysis workflow
    workflow.add_edge("consolidate_analysis", "choose_role_to_answer_query")
    workflow.add_edge("choose_role_to_answer_query", "create_graph_node")
    workflow.add_edge("create_graph_node", "final_analysis_answer")
    workflow.add_edge("final_analysis_answer", "validate_output_of_query")
    
    # Final validation and completion
    workflow.add_conditional_edges(
        "validate_output_of_query",
        check_analysis_validation_result,
        {
            "further_questions": "further_questions_node",
            "fallback": "return_fallback"
        }
    )
    
    # Terminal nodes
    workflow.add_edge("further_questions_node", END)
    workflow.add_edge("return_fallback", END)
    
    # Compile workflow with checkpointer
    if checkpointer is None:
        checkpointer = MemorySaver()
    
    return workflow.compile(checkpointer=checkpointer)


def create_analysis_workflow_with_checkpointer():
    """
    Create analysis workflow with unified checkpointer for production use.
    
    Returns:
        Compiled analysis workflow with checkpointer
    """
    try:
        from backend.unified_sqlite_checkpointer import create_unified_checkpointer
        unified_checkpointer = create_unified_checkpointer()
        checkpointer = unified_checkpointer.get_checkpointer()
        return get_analysis_workflow(checkpointer=checkpointer)
    except ImportError:
        # Fallback to memory saver if unified checkpointer not available
        return get_analysis_workflow()


# Example usage and testing functions
def test_analysis_workflow():
    """
    Test the analysis workflow with sample complex queries.
    """
    import uuid
    
    workflow = get_analysis_workflow()
    
    # Test cases for analysis workflow
    test_queries = [
        {
            "name": "Strategic Performance Analysis",
            "query": "Analyze our personal injury practice performance compared to industry standards and suggest growth strategies",
            "expected_features": ["multi-step planning", "parallel execution", "strategic insights"]
        },
        {
            "name": "Comprehensive Practice Review", 
            "query": "How does our firm's financial performance across all practice areas compare to industry benchmarks and what improvements should we prioritize?",
            "expected_features": ["database analysis", "web research", "prioritized recommendations"]
        },
        {
            "name": "Attorney Optimization Analysis",
            "query": "Analyze attorney productivity and suggest optimization strategies based on industry best practices",
            "expected_features": ["productivity analysis", "best practices research", "optimization strategies"]
        }
    ]
    
    for i, test_case in enumerate(test_queries, 1):
        print(f"\n{'='*80}")
        print(f"ANALYSIS TEST {i}: {test_case['name']}")
        print(f"{'='*80}")
        print(f"Query: {test_case['query']}")
        print(f"Expected: {', '.join(test_case['expected_features'])}")
        
        # Create unique thread for each test
        thread_config = {
            "configurable": {
                "thread_id": f"analysis-test-{uuid.uuid4().hex[:8]}"
            }
        }
        
        try:
            # Stream workflow execution
            final_state = None
            for chunk in workflow.stream({"query": test_case["query"], "query_type": "ANALYSIS"}, config=thread_config):
                if chunk:
                    node_names = list(chunk.keys())
                    print(f"  Processing: {' → '.join(node_names)}")
                    
                    # Show detailed information for key steps
                    for node_name, node_output in chunk.items():
                        if node_name == "create_analysis_plan" and isinstance(node_output, dict):
                            plan = node_output.get('analysis_plan', {})
                            steps_count = len(plan.get('steps', []))
                            groups_count = len(plan.get('parallel_groups', []))
                            print(f"    📋 Analysis Plan: {steps_count} steps, {groups_count} parallel groups")
                        
                        elif node_name == "parallel_step_executor" and isinstance(node_output, dict):
                            results = node_output.get('group_execution_results', {})
                            completed = len([r for r in results.values() if r.get('status') == 'completed'])
                            total = len(results)
                            print(f"    ⚡ Parallel Execution: {completed}/{total} steps completed")
                        
                        elif node_name == "consolidate_analysis" and isinstance(node_output, dict):
                            synthesis = node_output.get('analysis_synthesis', '')
                            print(f"    🔄 Analysis Synthesis: {len(synthesis)} characters generated")
            
            # Get final results
            final_state = workflow.get_state(config=thread_config)
            
            if final_state and final_state.values.get('answer'):
                print(f"  ✅ Test {i} completed successfully")
                print(f"  📄 Final answer length: {len(final_state.values['answer'])} characters")
                
                # Show snippet of analysis result
                answer_snippet = final_state.values['answer'][:200] + "..." if len(final_state.values['answer']) > 200 else final_state.values['answer']
                print(f"  📝 Answer preview: {answer_snippet}")
            else:
                print(f"  ⚠️ Test {i} completed but no final answer generated")
                
        except Exception as e:
            print(f"  ❌ Test {i} failed with error: {str(e)}")


if __name__ == "__main__":
    print("🔬 Analysis Workflow Testing")
    print("Testing the multi-step analysis workflow...")
    test_analysis_workflow()
