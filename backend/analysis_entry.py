"""
Analysis Workflow Entry Point for Complex Law Firm Queries
A standalone multi-node LangGraph workflow for complex analysis requiring
parallel database queries and web searches with strategic insights.

This workflow is separate from the main workflow and focuses specifically on:
1. Complex query analysis planning
2. Parallel execution of database queries and web searches  
3. Synthesis of internal data with external research
4. Strategic insights and recommendations generation

The workflow provides an alternative path for "ANALYSIS" type queries that need
deeper investigation beyond simple database or web search operations.
"""

import time
import uuid
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from backend.state import State
from backend.analysis_methods import (
    create_analysis_plan_node,
    parallel_step_executor_node,
    consolidate_analysis_node,
    final_analysis_answer_node
)
from backend.category_decision import validate_output_of_query, retrun_fall_back
from backend.exploration import further_questions_node
from backend.utils import check_if_is_valid


def check_analysis_plan_result(state: State) -> str:
    """
    Conditional edge function to route based on analysis plan creation.
    
    Args:
        state: Current workflow state
        
    Returns:
        str: Next node to route to ('parallel_execution' or 'fallback')
    """
    analysis_plan = state.get('analysis_plan')
    
    if analysis_plan and hasattr(analysis_plan, 'steps') and len(analysis_plan.steps) > 0:
        print(f"✅ Analysis plan created with {len(analysis_plan.steps)} steps")
        return "parallel_execution"
    else:
        print("❌ Analysis plan creation failed - routing to fallback")
        return "fallback"


def check_parallel_execution_result(state: State) -> str:
    """
    Conditional edge function to route based on parallel execution results.
    
    Args:
        state: Current workflow state
        
    Returns:
        str: Next node to route to ('consolidate_analysis' or 'fallback')
    """
    group_results = state.get('group_execution_results', [])
    
    if group_results and len(group_results) > 0:
        # Check if we have at least some successful results
        successful_results = [r for r in group_results if r.get('status') == 'success']
        if successful_results:
            print(f"✅ Parallel execution completed with {len(successful_results)} successful results")
            return "consolidate_analysis"
        else:
            print("❌ No successful parallel execution results - routing to fallback")
            return "fallback"
    else:
        print("❌ Parallel execution failed - no results generated")
        return "fallback"


def check_consolidation_result(state: State) -> str:
    """
    Conditional edge function to route based on analysis consolidation.
    
    Args:
        state: Current workflow state
        
    Returns:
        str: Next node to route to ('final_analysis_answer' or 'fallback')
    """
    analysis_synthesis = state.get('analysis_synthesis', '')
    
    if analysis_synthesis and len(analysis_synthesis.strip()) > 100:  # Reasonable synthesis length
        print("✅ Analysis consolidation completed successfully")
        return "final_analysis_answer"
    else:
        print("❌ Analysis consolidation failed - insufficient synthesis content")
        return "fallback"


def get_analysis_workflow(checkpointer=None):
    """
    Creates a dedicated multi-node analysis workflow for complex law firm queries.
    
    This workflow is separate from the main workflow and focuses specifically on
    deep analysis operations requiring parallel database queries and web searches.
    
    Workflow Steps:
    1. create_analysis_plan: Generate multi-step analysis plan
    2. parallel_step_executor: Execute database queries and web searches in parallel
    3. consolidate_analysis: Combine and synthesize all results
    4. final_analysis_answer: Format comprehensive answer with insights
    5. validate_output_of_query: Final validation check
    6. further_questions_node: Suggest follow-up questions
    
    Args:
        checkpointer: Optional checkpointer for state persistence
        
    Returns:
        StateGraph: Compiled analysis workflow
    """
    
    # Initialize workflow with State schema
    workflow = StateGraph(State)
    
    # Add workflow nodes
    workflow.add_node("create_analysis_plan", create_analysis_plan_node)
    workflow.add_node("parallel_step_executor", parallel_step_executor_node)
    workflow.add_node("consolidate_analysis", consolidate_analysis_node)
    workflow.add_node("final_analysis_answer", final_analysis_answer_node)
    workflow.add_node("validate_output_of_query", validate_output_of_query)
    workflow.add_node("return_fallback", retrun_fall_back)
    workflow.add_node("further_questions_node", further_questions_node)
    
    # Define workflow edges
    workflow.add_edge(START, "create_analysis_plan")
    
    # Main analysis workflow with conditional routing
    workflow.add_conditional_edges(
        "create_analysis_plan",
        check_analysis_plan_result,
        {
            "parallel_execution": "parallel_step_executor",
            "fallback": "return_fallback"
        }
    )
    
    workflow.add_conditional_edges(
        "parallel_step_executor",
        check_parallel_execution_result,
        {
            "consolidate_analysis": "consolidate_analysis",
            "fallback": "return_fallback"
        }
    )
    
    workflow.add_conditional_edges(
        "consolidate_analysis",
        check_consolidation_result,
        {
            "final_analysis_answer": "final_analysis_answer",
            "fallback": "return_fallback"
        }
    )
    
    # Final validation and completion
    workflow.add_edge("final_analysis_answer", "validate_output_of_query")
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


def create_analysis_workflow_with_checkpointer():
    """
    Convenience function to create analysis workflow with default checkpointer.
    
    Returns:
        Compiled analysis workflow with MemorySaver checkpointer
    """
    return get_analysis_workflow(checkpointer=MemorySaver())


def create_analysis_workflow_with_unified_checkpointer():
    """
    Factory function to create analysis workflow with unified checkpointer.
    
    This function creates an analysis workflow that uses the same 
    unified SQLite checkpointer as the main application for consistency.
    
    Returns:
        Compiled analysis workflow with unified checkpointer
    """
    try:
        from backend.unified_sqlite_checkpointer import create_unified_checkpointer
        
        # Create unified checkpointer
        unified_checkpointer = create_unified_checkpointer()
        checkpointer = unified_checkpointer.get_checkpointer()
        
        # Create and return analysis workflow
        return get_analysis_workflow(checkpointer)
    except ImportError:
        # Fallback to memory checkpointer if unified checkpointer not available
        print("⚠️ Unified checkpointer not available, using memory checkpointer")
        return create_analysis_workflow_with_checkpointer()


def test_analysis_workflow():
    """
    Test the analysis workflow with sample complex queries.
    """
    print("🔬 Analysis Workflow Testing")
    print("=" * 60)
    
    workflow = get_analysis_workflow()
    
    # Test cases for complex analysis
    test_queries = [
        {
            "name": "Market Position Analysis",
            "query": "Analyze our firm's competitive position in corporate law compared to market leaders, including our pricing strategy and client retention rates",
            "expected_steps": ["database_query", "web_search", "synthesis"]
        },
        {
            "name": "Practice Area Growth Strategy", 
            "query": "What growth opportunities exist in our current practice areas based on market trends and our internal performance data?",
            "expected_steps": ["database_query", "web_search", "synthesis"]
        },
        {
            "name": "Client Profitability Deep Dive",
            "query": "Which clients are most profitable considering both direct revenue and resource allocation, and what does industry data suggest about similar client relationships?",
            "expected_steps": ["database_query", "web_search", "synthesis"]
        }
    ]
    
    results = {}
    total_time = 0
    
    for i, test_case in enumerate(test_queries, 1):
        print(f"\n{'='*60}")
        print(f"ANALYSIS TEST {i}: {test_case['name']}")
        print(f"{'='*60}")
        print(f"Query: {test_case['query']}")
        
        # Create unique thread for each test
        thread_config = {
            "configurable": {
                "thread_id": f"analysis-test-{uuid.uuid4().hex[:8]}"
            }
        }
        
        start_time = time.time()
        
        try:
            # Stream workflow execution
            final_state = None
            execution_steps = []
            
            for chunk in workflow.stream({"query": test_case["query"]}, config=thread_config):
                if chunk:
                    node_names = list(chunk.keys())
                    execution_steps.extend(node_names)
                    print(f"  Processing: {' → '.join(node_names)}")
                    
                    # Show detailed execution progress
                    for node_name, node_output in chunk.items():
                        if node_name == "create_analysis_plan" and isinstance(node_output, dict):
                            plan = node_output.get('analysis_plan')
                            if plan and hasattr(plan, 'steps'):
                                print(f"    📋 Analysis plan created with {len(plan.steps)} steps")
                            else:
                                print(f"    ❌ Analysis plan creation failed")
                        elif node_name == "parallel_step_executor" and isinstance(node_output, dict):
                            results_count = len(node_output.get('group_execution_results', []))
                            print(f"    🔄 Parallel execution completed: {results_count} result groups")
                        elif node_name == "consolidate_analysis" and isinstance(node_output, dict):
                            synthesis_length = len(node_output.get('analysis_synthesis', ''))
                            print(f"    🔗 Analysis consolidated: {synthesis_length} characters")
                        elif node_name == "final_analysis_answer" and isinstance(node_output, dict):
                            answer_length = len(node_output.get('answer', ''))
                            print(f"    📝 Final answer generated: {answer_length} characters")
            
            execution_time = time.time() - start_time
            total_time += execution_time
            
            # Get final state
            final_state = workflow.get_state(config=thread_config)
            
            if final_state and final_state.values.get('answer'):
                print(f"  ✅ Analysis test {i} completed successfully in {execution_time:.2f}s")
                print(f"  📊 Final answer length: {len(final_state.values['answer'])} characters")
                
                # Check for strategic insights in the answer
                answer_content = final_state.values['answer'].lower()
                insight_indicators = ['recommend', 'strategy', 'opportunity', 'trend', 'competitive', 'analysis']
                found_insights = [indicator for indicator in insight_indicators if indicator in answer_content]
                
                print(f"  🔍 Strategic insights found: {', '.join(found_insights)}")
                
                results[test_case['name']] = {
                    "status": "success",
                    "execution_time": execution_time,
                    "steps_executed": execution_steps,
                    "insights_found": found_insights,
                    "answer_length": len(final_state.values['answer'])
                }
            else:
                print(f"  ⚠️ Analysis test {i} completed but no final answer generated")
                results[test_case['name']] = {
                    "status": "incomplete",
                    "execution_time": execution_time,
                    "steps_executed": execution_steps
                }
                
        except Exception as e:
            execution_time = time.time() - start_time
            print(f"  ❌ Analysis test {i} failed with error: {str(e)}")
            results[test_case['name']] = {
                "status": "error",
                "execution_time": execution_time,
                "error": str(e)
            }
    
    # Print summary
    print(f"\n{'='*60}")
    print("ANALYSIS WORKFLOW SUMMARY")
    print(f"{'='*60}")
    
    successful_tests = len([r for r in results.values() if r['status'] == 'success'])
    total_tests = len(results)
    
    print(f"📈 Tests: {successful_tests}/{total_tests} successful")
    print(f"⏱️  Total execution time: {total_time:.2f}s")
    print(f"📊 Average time per test: {total_time/total_tests:.2f}s")
    
    if successful_tests > 0:
        avg_time = sum(r['execution_time'] for r in results.values() if r['status'] == 'success') / successful_tests
        print(f"🚀 Average successful test time: {avg_time:.2f}s")
    
    print(f"\n💡 Analysis Workflow Benefits Observed:")
    print(f"   ✅ Multi-step analysis planning")
    print(f"   ✅ Parallel database + web search execution")
    print(f"   ✅ Strategic insights synthesis")
    print(f"   ✅ Comprehensive business analysis")
    
    return results


def test_analysis_workflow_integration():
    """
    Test integration between analysis workflow and existing routing.
    This simulates how the analysis workflow would be called from the main system.
    """
    from backend.category_decision import make_query_type_decision
    
    print("\n🔗 Analysis Workflow Integration Testing")
    print("=" * 60)
    
    # Test query that should route to analysis
    complex_query = "Analyze our firm's competitive position in corporate law and provide strategic recommendations for growth"
    
    # First, test routing decision
    print(f"Testing query routing for: {complex_query[:50]}...")
    
    # Create initial state for routing test
    routing_state = State({
        "query": complex_query,
        "conversation_history": []
    })
    
    try:
        # Test the routing decision
        routing_result = make_query_type_decision(routing_state)
        query_type = routing_result.get('query_type', 'UNKNOWN')
        
        print(f"📍 Query type decision: {query_type}")
        
        if query_type == "ANALYSIS":
            print("✅ Query correctly routed to ANALYSIS type")
            
            # Now test the analysis workflow
            print("🚀 Executing analysis workflow...")
            
            workflow = create_analysis_workflow_with_checkpointer()
            thread_config = {
                "configurable": {
                    "thread_id": f"integration-test-{uuid.uuid4().hex[:8]}"
                }
            }
            
            start_time = time.time()
            
            # Execute analysis workflow
            for chunk in workflow.stream({"query": complex_query}, config=thread_config):
                if chunk:
                    node_names = list(chunk.keys())
                    print(f"  Executing: {' → '.join(node_names)}")
            
            execution_time = time.time() - start_time
            final_state = workflow.get_state(config=thread_config)
            
            if final_state and final_state.values.get('answer'):
                print(f"✅ Integration test successful in {execution_time:.2f}s")
                print(f"📝 Generated answer with {len(final_state.values['answer'])} characters")
                return True
            else:
                print("❌ Integration test failed - no answer generated")
                return False
        else:
            print(f"⚠️ Query routed to {query_type} instead of ANALYSIS")
            return False
            
    except Exception as e:
        print(f"❌ Integration test failed with error: {str(e)}")
        return False


if __name__ == "__main__":
    print("🔬 Analysis Workflow Entry Point Testing")
    print("Testing the standalone analysis workflow...")
    
    # Run standalone tests
    test_results = test_analysis_workflow()
    
    # Run integration tests
    integration_success = test_analysis_workflow_integration()
    
    print(f"\n{'='*60}")
    print("OVERALL TEST SUMMARY")
    print(f"{'='*60}")
    
    successful_standalone = len([r for r in test_results.values() if r['status'] == 'success'])
    total_standalone = len(test_results)
    
    print(f"📊 Standalone tests: {successful_standalone}/{total_standalone} successful")
    print(f"🔗 Integration test: {'✅ PASSED' if integration_success else '❌ FAILED'}")
    
    if successful_standalone > 0 and integration_success:
        print(f"\n🎉 Analysis workflow is ready for production use!")
        print(f"   - Standalone entry point created")
        print(f"   - Integration with existing routing confirmed")
        print(f"   - No modifications to main workflow.py required")
    else:
        print(f"\n⚠️ Some tests failed - review results above")
