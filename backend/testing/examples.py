"""
Example usage of the Nyxo AI Agent Testing Framework

This script demonstrates how to use the DeepEval testing framework
to evaluate your AI agent with various scenarios.
"""

import asyncio
import json
import logging
from pathlib import Path

from .evaluator import NyxoAgentEvaluator
from .test_cases import TestCaseManager
from .benchmarks import BenchmarkRunner

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def example_single_query_evaluation():
    """Example: Evaluate a single query with expected data"""
    print("\n" + "="*60)
    print("🔍 EXAMPLE: Single Query Evaluation")
    print("="*60)
    
    # Initialize evaluator
    evaluator = NyxoAgentEvaluator()
    
    # Define test query and expected results
    query = "What is the billable utilization rate for our corporate law practice area this year?"
    
    expected_data = {
        "expected_fields": ["utilization_rate", "billable_hours", "practice_area"],
        "expected_data_types": ["percentage", "hours"],
        "expected_categories": ["Corporate Law"],
        "expected_numbers": {
            "utilization_rate": 75.5  # Example expected value
        }
    }
    
    expected_reports = ["firm_performance_report", "utilization_report"]
    
    # Run evaluation
    result = await evaluator.evaluate_single_query(
        query=query,
        expected_data=expected_data,
        expected_reports=expected_reports
    )
    
    # Print results
    print(f"Query: {query}")
    print(f"Success: {'✅' if result.get('success') else '❌'}")
    print(f"Execution Time: {result.get('execution_time', 0):.2f}s")
    print(f"Overall Score: {result.get('overall_score', 0):.2f}")
    
    if result.get('metrics'):
        print("\nMetric Scores:")
        for metric_name, metric_data in result['metrics'].items():
            if isinstance(metric_data, dict):
                score = metric_data.get('score', 0)
                print(f"  {metric_name}: {score:.2f}")
    
    print(f"\nAgent Response Preview:")
    response = result.get('agent_response', 'No response')
    print(f"  {response[:200]}...")
    
    return result

async def example_test_suite_execution():
    """Example: Run a complete test suite"""
    print("\n" + "="*60)
    print("📋 EXAMPLE: Test Suite Execution")
    print("="*60)
    
    # Initialize components
    evaluator = NyxoAgentEvaluator()
    test_manager = TestCaseManager()
    
    # Create a custom test suite
    test_suite_name = "example_legal_queries"
    
    # Define test cases
    test_cases = [
        {
            "id": "legal_001",
            "query": "Show me the top 5 attorneys by billable hours last month",
            "expected_reports": ["attorney_performance_report"],
            "expected_data": {
                "expected_fields": ["attorney_name", "billable_hours", "ranking"],
                "expected_data_types": ["hours"]
            },
            "difficulty": "easy",
            "tags": ["attorney_performance", "ranking", "monthly"]
        },
        {
            "id": "legal_002",
            "query": "What are our flat fee matter revenues this quarter?",
            "expected_reports": ["flat_fee_report"],
            "expected_data": {
                "expected_fields": ["revenue", "matter_count", "quarter"],
                "expected_data_types": ["currency"]
            },
            "difficulty": "medium",
            "tags": ["flat_fee", "revenue", "quarterly"]
        },
        {
            "id": "legal_003",
            "query": "Compare our firm's performance metrics with industry benchmarks",
            "expected_reports": ["firm_performance_report", "benchmark_report"],
            "expected_data": {
                "expected_fields": ["utilization_rate", "realization_rate", "benchmark_comparison"],
                "expected_data_types": ["percentage"]
            },
            "difficulty": "hard",
            "tags": ["benchmarking", "performance", "comparison"]
        }
    ]
    
    # Save test cases to suite
    for test_case in test_cases:
        test_manager.save_test_case(test_case, test_suite_name)
    
    print(f"Created test suite '{test_suite_name}' with {len(test_cases)} test cases")
    
    # Run the test suite
    result = await evaluator.evaluate_test_suite(test_suite_name)
    
    # Print results
    print(f"\nTest Suite Results:")
    print(f"  Total Tests: {result['total_tests']}")
    print(f"  Successful: {result['successful_tests']}")
    print(f"  Success Rate: {result['success_rate']:.1%}")
    print(f"  Average Execution Time: {result['average_execution_time']:.2f}s")
    print(f"  Overall Score: {result['overall_score']:.2f}")
    
    return result

async def example_performance_benchmark():
    """Example: Run performance benchmarking"""
    print("\n" + "="*60)
    print("⚡ EXAMPLE: Performance Benchmarking")
    print("="*60)
    
    # Initialize benchmark runner
    evaluator = NyxoAgentEvaluator()
    benchmark_runner = BenchmarkRunner(evaluator)
    
    # Define queries for benchmarking
    benchmark_queries = [
        "What's our total revenue this month?",
        "Show me billable hours by practice area",
        "What is the average case value for personal injury matters?"
    ]
    
    # Run benchmark
    result = await benchmark_runner.benchmark_performance(
        queries=benchmark_queries,
        iterations=3
    )
    
    # Print results
    summary = result.get('benchmark_summary', {})
    print(f"Benchmark Results:")
    print(f"  Total Queries: {summary.get('total_queries', 0)}")
    print(f"  Iterations per Query: {summary.get('iterations_per_query', 0)}")
    print(f"  Average Execution Time: {summary.get('avg_execution_time', 0):.2f}s")
    print(f"  Average Score: {summary.get('avg_score', 0):.2f}")
    print(f"  Overall Success Rate: {summary.get('overall_success_rate', 0):.1%}")
    
    print(f"\nQuery Performance Details:")
    for query_result in result.get('query_results', []):
        query = query_result.get('query', '')[:50] + '...'
        avg_time = query_result.get('avg_execution_time', 0)
        success_rate = query_result.get('success_rate', 0)
        print(f"  • {query}")
        print(f"    Avg Time: {avg_time:.2f}s, Success: {success_rate:.1%}")
    
    return result

async def example_load_testing():
    """Example: Run load testing"""
    print("\n" + "="*60)
    print("🚀 EXAMPLE: Load Testing")
    print("="*60)
    
    # Initialize benchmark runner
    evaluator = NyxoAgentEvaluator()
    benchmark_runner = BenchmarkRunner(evaluator)
    
    # Run load test with increasing concurrent users
    result = await benchmark_runner.run_load_test(
        query="What is our firm's utilization rate?",
        concurrent_users=[1, 3, 5],
        duration_seconds=30,
        ramp_up_seconds=5
    )
    
    # Print results
    config = result.get('configuration', {})
    print(f"Load Test Results:")
    print(f"  Query: {result.get('query', '')[:50]}...")
    print(f"  Duration: {config.get('duration_seconds', 0)}s")
    
    print(f"\nPerformance by Concurrent Users:")
    for phase_result in result.get('results', []):
        users = phase_result.get('concurrent_users', 0)
        total_req = phase_result.get('total_requests', 0)
        success_rate = phase_result.get('success_rate', 0)
        throughput = phase_result.get('throughput_rps', 0)
        
        response_stats = phase_result.get('response_time_stats', {})
        avg_time = response_stats.get('mean', 0)
        
        print(f"  {users} users: {total_req} requests, {success_rate:.1%} success")
        print(f"           Throughput: {throughput:.1f} req/s, Avg Time: {avg_time:.2f}s")
    
    return result

async def example_custom_test_case_creation():
    """Example: Create and use custom test cases"""
    print("\n" + "="*60)
    print("➕ EXAMPLE: Custom Test Case Creation")
    print("="*60)
    
    test_manager = TestCaseManager()
    
    # Create custom test cases for different scenarios
    test_cases = [
        {
            "query": "What matters require immediate attention based on upcoming deadlines?",
            "expected_reports": ["matter_deadline_report"],
            "expected_data": {
                "expected_fields": ["matter_name", "deadline_date", "days_remaining", "priority"],
                "expected_data_types": ["date"]
            },
            "difficulty": "medium",
            "tags": ["deadlines", "urgent", "matter_management"],
            "description": "Test case for deadline-based matter prioritization"
        },
        {
            "query": "Show me collection rates by practice area for the last 6 months",
            "expected_reports": ["collection_report", "practice_area_report"],
            "expected_data": {
                "expected_fields": ["practice_area", "collection_rate", "outstanding_amount"],
                "expected_data_types": ["percentage", "currency"]
            },
            "difficulty": "hard",
            "tags": ["collections", "practice_area", "financial"],
            "description": "Test case for collection analysis by practice area"
        }
    ]
    
    suite_name = "custom_business_scenarios"
    
    for i, case_data in enumerate(test_cases, 1):
        test_case = test_manager.create_test_case(
            query=case_data["query"],
            expected_reports=case_data["expected_reports"],
            expected_data=case_data["expected_data"],
            difficulty=case_data["difficulty"],
            tags=case_data["tags"],
            test_id=f"custom_{i:03d}"
        )
        
        test_manager.save_test_case(test_case, suite_name)
        print(f"Created test case: {test_case['id']}")
    
    print(f"\nCreated {len(test_cases)} custom test cases in suite '{suite_name}'")
    
    # Load and display the created test cases
    loaded_cases = test_manager.load_test_suite(suite_name)
    print(f"Loaded {len(loaded_cases)} test cases from suite")
    
    return loaded_cases

def example_results_analysis():
    """Example: Analyze and export results"""
    print("\n" + "="*60)
    print("📊 EXAMPLE: Results Analysis and Export")
    print("="*60)
    
    # Initialize evaluator
    evaluator = NyxoAgentEvaluator()
    
    # Get summary report
    summary = evaluator.get_summary_report()
    
    print("Results Summary:")
    if 'message' in summary:
        print(f"  {summary['message']}")
    else:
        print(f"  Total Evaluations: {summary.get('total_evaluations', 0)}")
        print(f"  Success Rate: {summary.get('success_rate', 0):.1%}")
        print(f"  Average Execution Time: {summary.get('average_execution_time', 0):.2f}s")
        print(f"  Average Score: {summary.get('average_overall_score', 0):.2f}")
    
    # Export results (if any exist)
    if evaluator.results_history:
        output_dir = Path("test_results")
        output_dir.mkdir(exist_ok=True)
        
        # Export as JSON
        json_path = output_dir / "evaluation_results.json"
        evaluator.export_results(str(json_path), format='json')
        print(f"  Exported JSON results to: {json_path}")
        
        # Export as CSV
        csv_path = output_dir / "evaluation_results.csv"
        evaluator.export_results(str(csv_path), format='csv')
        print(f"  Exported CSV results to: {csv_path}")
    
    return summary

async def run_comprehensive_example():
    """Run a comprehensive example showcasing all features"""
    print("\n" + "🎯" + "="*58 + "🎯")
    print("🚀 COMPREHENSIVE NYXO AI AGENT TESTING EXAMPLE")
    print("🎯" + "="*58 + "🎯")
    
    try:
        # 1. Single query evaluation
        await example_single_query_evaluation()
        
        # 2. Test suite execution
        await example_test_suite_execution()
        
        # 3. Performance benchmarking
        await example_performance_benchmark()
        
        # 4. Load testing (shorter duration for example)
        print("\n⚠️  Running abbreviated load test for demonstration...")
        evaluator = NyxoAgentEvaluator()
        benchmark_runner = BenchmarkRunner(evaluator)
        
        load_result = await benchmark_runner.run_load_test(
            query="What is our revenue?",
            concurrent_users=[1, 2],
            duration_seconds=10,  # Shorter for example
            ramp_up_seconds=2
        )
        
        print("Load test completed (abbreviated version)")
        
        # 5. Custom test case creation
        await example_custom_test_case_creation()
        
        # 6. Results analysis
        example_results_analysis()
        
        print("\n" + "✅" + "="*58 + "✅")
        print("🎉 COMPREHENSIVE EXAMPLE COMPLETED SUCCESSFULLY!")
        print("✅" + "="*58 + "✅")
        
    except Exception as e:
        print(f"\n❌ Error during comprehensive example: {e}")
        logger.error(f"Comprehensive example error: {e}", exc_info=True)

async def main():
    """Main function to run examples"""
    import sys
    
    if len(sys.argv) > 1:
        example_name = sys.argv[1]
        
        examples = {
            'single': example_single_query_evaluation,
            'suite': example_test_suite_execution,
            'benchmark': example_performance_benchmark,
            'load': example_load_testing,
            'custom': example_custom_test_case_creation,
            'analysis': lambda: example_results_analysis(),
            'comprehensive': run_comprehensive_example
        }
        
        if example_name in examples:
            if asyncio.iscoroutinefunction(examples[example_name]):
                await examples[example_name]()
            else:
                examples[example_name]()
        else:
            print(f"Available examples: {', '.join(examples.keys())}")
    else:
        # Run comprehensive example by default
        await run_comprehensive_example()

if __name__ == '__main__':
    asyncio.run(main())
