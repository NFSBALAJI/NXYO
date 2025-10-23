"""
Command Line Interface for Nyxo AI Agent Testing

This CLI provides easy access to all testing capabilities:
- Single query evaluation
- Test suite execution
- Performance benchmarking
- Load testing
- Results analysis and comparison
"""

import asyncio
import argparse
import json
import sys
import logging
from pathlib import Path
from typing import Dict, List, Optional

from .evaluator import NyxoAgentEvaluator
from .test_cases import TestCaseManager
from .benchmarks import BenchmarkRunner

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class NyxoTestingCLI:
    """Command Line Interface for Nyxo AI Agent Testing"""
    
    def __init__(self):
        self.evaluator = None
        self.test_case_manager = None
        self.benchmark_runner = None
    
    def _initialize_components(self, config: Optional[Dict] = None):
        """Initialize testing components"""
        if not self.evaluator:
            self.evaluator = NyxoAgentEvaluator(config)
            self.test_case_manager = TestCaseManager()
            self.benchmark_runner = BenchmarkRunner(self.evaluator)
    
    async def evaluate_query(self, args):
        """Evaluate a single query"""
        self._initialize_components()
        
        print(f"\n🔍 Evaluating Query: {args.query}")
        print("=" * 60)
        
        # Parse expected data if provided
        expected_data = None
        if args.expected_data:
            try:
                expected_data = json.loads(args.expected_data)
            except json.JSONDecodeError as e:
                print(f"❌ Error parsing expected data: {e}")
                return
        
        # Parse expected reports if provided
        expected_reports = None
        if args.expected_reports:
            expected_reports = [r.strip() for r in args.expected_reports.split(',')]
        
        try:
            result = await self.evaluator.evaluate_single_query(
                query=args.query,
                expected_data=expected_data,
                expected_reports=expected_reports,
                user_id=args.user_id or "test_user",
                schema=args.schema or "test_schema"
            )
            
            self._print_evaluation_result(result)
            
            # Save results if requested
            if args.output:
                self._save_results([result], args.output)
                
        except Exception as e:
            print(f"❌ Error during evaluation: {e}")
            logger.error(f"Evaluation error: {e}", exc_info=True)
    
    async def run_test_suite(self, args):
        """Run a complete test suite"""
        self._initialize_components()
        
        print(f"\n📋 Running Test Suite: {args.suite}")
        print("=" * 60)
        
        try:
            result = await self.evaluator.evaluate_test_suite(args.suite)
            
            if 'error' in result:
                print(f"❌ {result['error']}")
                return
            
            self._print_test_suite_result(result)
            
            # Save results if requested
            if args.output:
                self._save_results(result, args.output)
                
        except Exception as e:
            print(f"❌ Error running test suite: {e}")
            logger.error(f"Test suite error: {e}", exc_info=True)
    
    async def run_benchmark(self, args):
        """Run performance benchmark"""
        self._initialize_components()
        
        print(f"\n⚡ Running Performance Benchmark")
        print("=" * 60)
        
        try:
            result = await self.benchmark_runner.run_performance_benchmark(
                test_suite=args.suite or "performance_benchmarks",
                iterations=args.iterations,
                concurrent_requests=args.concurrent
            )
            
            self._print_benchmark_result(result)
            
            # Save results if requested
            if args.output:
                self._save_results(result, args.output)
                
        except Exception as e:
            print(f"❌ Error running benchmark: {e}")
            logger.error(f"Benchmark error: {e}", exc_info=True)
    
    async def run_load_test(self, args):
        """Run load testing"""
        self._initialize_components()
        
        print(f"\n🚀 Running Load Test")
        print("=" * 60)
        
        concurrent_users = [int(x.strip()) for x in args.concurrent_users.split(',')]
        
        try:
            result = await self.benchmark_runner.run_load_test(
                query=args.query,
                concurrent_users=concurrent_users,
                duration_seconds=args.duration,
                ramp_up_seconds=args.ramp_up
            )
            
            self._print_load_test_result(result)
            
            # Save results if requested
            if args.output:
                self._save_results(result, args.output)
                
        except Exception as e:
            print(f"❌ Error running load test: {e}")
            logger.error(f"Load test error: {e}", exc_info=True)
    
    def list_test_suites(self, args):
        """List available test suites"""
        self._initialize_components()
        
        print("\n📚 Available Test Suites:")
        print("=" * 40)
        
        suites = self.test_case_manager.get_test_suites()
        
        if not suites:
            print("No test suites found.")
            return
        
        for suite in suites:
            test_cases = self.test_case_manager.load_test_suite(suite)
            print(f"  • {suite} ({len(test_cases)} test cases)")
    
    def create_test_case(self, args):
        """Create a new test case"""
        self._initialize_components()
        
        print(f"\n➕ Creating Test Case")
        print("=" * 40)
        
        # Parse expected data if provided
        expected_data = None
        if args.expected_data:
            try:
                expected_data = json.loads(args.expected_data)
            except json.JSONDecodeError as e:
                print(f"❌ Error parsing expected data: {e}")
                return
        
        # Parse expected reports if provided
        expected_reports = None
        if args.expected_reports:
            expected_reports = [r.strip() for r in args.expected_reports.split(',')]
        
        # Parse tags if provided
        tags = []
        if args.tags:
            tags = [t.strip() for t in args.tags.split(',')]
        
        try:
            test_case = self.test_case_manager.create_test_case(
                query=args.query,
                expected_reports=expected_reports,
                expected_data=expected_data,
                expected_response_time=args.expected_time,
                difficulty=args.difficulty or "medium",
                tags=tags,
                test_id=args.test_id
            )
            
            self.test_case_manager.save_test_case(test_case, args.suite)
            
            print(f"✅ Test case created and saved to suite '{args.suite}'")
            print(f"   ID: {test_case['id']}")
            print(f"   Query: {test_case['query']}")
            
        except Exception as e:
            print(f"❌ Error creating test case: {e}")
            logger.error(f"Test case creation error: {e}", exc_info=True)
    
    def show_results_summary(self, args):
        """Show summary of evaluation results"""
        self._initialize_components()
        
        print("\n📊 Results Summary")
        print("=" * 40)
        
        summary = self.evaluator.get_summary_report()
        
        if 'message' in summary:
            print(summary['message'])
            return
        
        print(f"Total Evaluations: {summary['total_evaluations']}")
        print(f"Successful: {summary['successful_evaluations']}")
        print(f"Success Rate: {summary['success_rate']:.1%}")
        print(f"Average Execution Time: {summary['average_execution_time']:.2f}s")
        print(f"Average Score: {summary['average_overall_score']:.2f}")
        
        if summary['last_evaluation']:
            print(f"Last Evaluation: {summary['last_evaluation']}")
    
    def _print_evaluation_result(self, result: Dict):
        """Print single evaluation result"""
        print(f"\n📝 Evaluation Results:")
        print(f"   Success: {'✅' if result.get('success') else '❌'}")
        print(f"   Execution Time: {result.get('execution_time', 0):.2f}s")
        print(f"   Overall Score: {result.get('overall_score', 0):.2f}")
        
        if result.get('selected_reports'):
            print(f"   Selected Reports: {', '.join(result['selected_reports'])}")
        
        # Display workflow execution details
        workflow_metrics = result.get('workflow_metrics', {})
        if workflow_metrics:
            print(f"\n🔄 Workflow Execution:")
            print(f"   Nodes Executed: {workflow_metrics.get('total_nodes_executed', 0)}")
            print(f"   Workflow Path: {' → '.join(workflow_metrics.get('workflow_path', []))}")
            print(f"   Total Workflow Time: {workflow_metrics.get('total_execution_time', 0):.2f}s")
            
            if workflow_metrics.get('slowest_node'):
                slowest = workflow_metrics['slowest_node']
                print(f"   Slowest Node: {slowest['node']} ({slowest['time']:.2f}s)")
        
        # Display workflow execution trace summary
        execution_trace = result.get('workflow_execution_trace', {})
        if execution_trace:
            decision_points = execution_trace.get('decision_points', {})
            if decision_points:
                print(f"\n🎯 Key Decisions:")
                for node, decision in decision_points.items():
                    print(f"   {node}: {decision.get('decision', 'Unknown')}")
            
            errors = execution_trace.get('errors', [])
            if errors:
                print(f"\n⚠️  Workflow Errors: {len(errors)}")
        
        print(f"\n🤖 Agent Response:")
        print(f"   {result.get('agent_response', 'No response')[:200]}...")
        
        if result.get('metrics'):
            print(f"\n📊 Evaluation Metrics:")
            
            # Separate workflow metrics from other metrics
            workflow_metric_names = [
                'WorkflowCompletenessMetric', 'DecisionQualityMetric', 
                'WorkflowEfficiencyMetric', 'ErrorHandlingMetric', 'StateTransitionMetric'
            ]
            
            # Display workflow-specific metrics first
            workflow_metrics_found = False
            for metric_name, metric_data in result['metrics'].items():
                if metric_name in workflow_metric_names and isinstance(metric_data, dict):
                    if not workflow_metrics_found:
                        print(f"   🔄 Workflow Metrics:")
                        workflow_metrics_found = True
                    score = metric_data.get('score', 0)
                    success = '✅' if metric_data.get('success') else '❌'
                    print(f"     {metric_name.replace('Metric', '')}: {score:.2f} {success}")
            
            # Display other metrics
            other_metrics_found = False
            for metric_name, metric_data in result['metrics'].items():
                if metric_name not in workflow_metric_names and isinstance(metric_data, dict):
                    if not other_metrics_found:
                        print(f"   📋 Content Metrics:")
                        other_metrics_found = True
                    score = metric_data.get('score', 0)
                    success = '✅' if metric_data.get('success') else '❌'
                    print(f"     {metric_name.replace('Metric', '')}: {score:.2f} {success}")
        
        if result.get('error'):
            print(f"\n❌ Error: {result['error']}")
        
        if result.get('partial_execution'):
            print(f"\n⚠️  Note: Partial execution due to workflow interruption")
    
    def _print_test_suite_result(self, result: Dict):
        """Print test suite result"""
        print(f"\n📋 Test Suite Results:")
        print(f"   Total Tests: {result['total_tests']}")
        print(f"   Successful: {result['successful_tests']}")
        print(f"   Success Rate: {result['success_rate']:.1%}")
        print(f"   Total Time: {result['total_execution_time']:.2f}s")
        print(f"   Average Time: {result['average_execution_time']:.2f}s")
        print(f"   Overall Score: {result['overall_score']:.2f}")
        
        print(f"\n📊 Individual Test Results:")
        for i, test_result in enumerate(result['individual_results'][:5], 1):  # Show first 5
            success = '✅' if test_result.get('success') else '❌'
            score = test_result.get('overall_score', 0)
            time = test_result.get('execution_time', 0)
            query = test_result.get('query', '')[:50] + '...'
            print(f"   {i}. {success} Score: {score:.2f} Time: {time:.2f}s - {query}")
        
        if len(result['individual_results']) > 5:
            print(f"   ... and {len(result['individual_results']) - 5} more tests")
    
    def _print_benchmark_result(self, result: Dict):
        """Print benchmark result"""
        summary = result.get('benchmark_summary', {})
        
        print(f"\n⚡ Benchmark Results:")
        print(f"   Total Queries: {summary.get('total_queries', 0)}")
        print(f"   Iterations per Query: {summary.get('iterations_per_query', 0)}")
        print(f"   Total Executions: {summary.get('total_executions', 0)}")
        print(f"   Average Execution Time: {summary.get('avg_execution_time', 0):.2f}s")
        print(f"   Average Score: {summary.get('avg_score', 0):.2f}")
        print(f"   Success Rate: {summary.get('overall_success_rate', 0):.1%}")
        
        print(f"\n📊 Query Performance:")
        for query_result in result.get('query_results', [])[:3]:  # Show first 3
            query = query_result.get('query', '')[:50] + '...'
            avg_time = query_result.get('avg_execution_time', 0)
            avg_score = query_result.get('avg_score', 0)
            success_rate = query_result.get('success_rate', 0)
            print(f"   • {query}")
            print(f"     Time: {avg_time:.2f}s, Score: {avg_score:.2f}, Success: {success_rate:.1%}")
    
    def _print_load_test_result(self, result: Dict):
        """Print load test result"""
        config = result.get('configuration', {})
        
        print(f"\n🚀 Load Test Results:")
        print(f"   Query: {result.get('query', '')[:50]}...")
        print(f"   Duration: {config.get('duration_seconds', 0)}s")
        print(f"   Ramp-up: {config.get('ramp_up_seconds', 0)}s")
        
        print(f"\n📊 Performance by Concurrent Users:")
        for phase_result in result.get('results', []):
            users = phase_result.get('concurrent_users', 0)
            total_req = phase_result.get('total_requests', 0)
            success_rate = phase_result.get('success_rate', 0)
            throughput = phase_result.get('throughput_rps', 0)
            
            response_stats = phase_result.get('response_time_stats', {})
            avg_time = response_stats.get('mean', 0)
            p95_time = response_stats.get('p95', 0)
            
            print(f"   {users} users: {total_req} req, {success_rate:.1%} success, {throughput:.1f} req/s")
            print(f"            Avg: {avg_time:.2f}s, P95: {p95_time:.2f}s")
    
    def _save_results(self, results, output_path: str):
        """Save results to file"""
        try:
            output_path = Path(output_path)
            
            if output_path.suffix.lower() == '.json':
                with open(output_path, 'w') as f:
                    json.dump(results, f, indent=2)
            else:
                # Default to JSON
                output_path = output_path.with_suffix('.json')
                with open(output_path, 'w') as f:
                    json.dump(results, f, indent=2)
            
            print(f"\n💾 Results saved to: {output_path}")
            
        except Exception as e:
            print(f"❌ Error saving results: {e}")

def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description="Nyxo AI Agent Testing CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Evaluate a single query
  python -m backend.testing.cli evaluate-query "What is our revenue this year?" --expected-reports "revenue_report"
  
  # Run a test suite
  python -m backend.testing.cli run-suite legal_queries
  
  # Run performance benchmark
  python -m backend.testing.cli benchmark --iterations 5 --concurrent 3
  
  # Run load test
  python -m backend.testing.cli load-test "Show me billable hours" --concurrent-users "1,5,10" --duration 30
  
  # Create a new test case
  python -m backend.testing.cli create-test "What are flat fee revenues?" --suite flat_fee_tests --expected-reports "flat_fee_report"
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Evaluate query command
    eval_parser = subparsers.add_parser('evaluate-query', help='Evaluate a single query')
    eval_parser.add_argument('query', help='Query to evaluate')
    eval_parser.add_argument('--expected-data', help='Expected data as JSON string')
    eval_parser.add_argument('--expected-reports', help='Expected reports (comma-separated)')
    eval_parser.add_argument('--user-id', help='User ID for testing')
    eval_parser.add_argument('--schema', help='Schema for testing')
    eval_parser.add_argument('--output', help='Output file path')
    
    # Run test suite command
    suite_parser = subparsers.add_parser('run-suite', help='Run a test suite')
    suite_parser.add_argument('suite', help='Test suite name')
    suite_parser.add_argument('--output', help='Output file path')
    
    # Benchmark command
    bench_parser = subparsers.add_parser('benchmark', help='Run performance benchmark')
    bench_parser.add_argument('--suite', default='performance_benchmarks', help='Test suite to benchmark')
    bench_parser.add_argument('--iterations', type=int, default=3, help='Iterations per test case')
    bench_parser.add_argument('--concurrent', type=int, default=1, help='Concurrent requests')
    bench_parser.add_argument('--output', help='Output file path')
    
    # Load test command
    load_parser = subparsers.add_parser('load-test', help='Run load testing')
    load_parser.add_argument('query', help='Query to load test')
    load_parser.add_argument('--concurrent-users', default='1,5,10', help='Concurrent users (comma-separated)')
    load_parser.add_argument('--duration', type=int, default=60, help='Test duration in seconds')
    load_parser.add_argument('--ramp-up', type=int, default=10, help='Ramp-up time in seconds')
    load_parser.add_argument('--output', help='Output file path')
    
    # List test suites command
    subparsers.add_parser('list-suites', help='List available test suites')
    
    # Create test case command
    create_parser = subparsers.add_parser('create-test', help='Create a new test case')
    create_parser.add_argument('query', help='Test query')
    create_parser.add_argument('--suite', required=True, help='Test suite name')
    create_parser.add_argument('--expected-data', help='Expected data as JSON string')
    create_parser.add_argument('--expected-reports', help='Expected reports (comma-separated)')
    create_parser.add_argument('--expected-time', type=float, help='Expected response time in seconds')
    create_parser.add_argument('--difficulty', choices=['easy', 'medium', 'hard'], help='Difficulty level')
    create_parser.add_argument('--tags', help='Tags (comma-separated)')
    create_parser.add_argument('--test-id', help='Custom test ID')
    
    # Show summary command
    subparsers.add_parser('summary', help='Show results summary')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    cli = NyxoTestingCLI()
    
    try:
        if args.command == 'evaluate-query':
            asyncio.run(cli.evaluate_query(args))
        elif args.command == 'run-suite':
            asyncio.run(cli.run_test_suite(args))
        elif args.command == 'benchmark':
            asyncio.run(cli.run_benchmark(args))
        elif args.command == 'load-test':
            asyncio.run(cli.run_load_test(args))
        elif args.command == 'list-suites':
            cli.list_test_suites(args)
        elif args.command == 'create-test':
            cli.create_test_case(args)
        elif args.command == 'summary':
            cli.show_results_summary(args)
        else:
            parser.print_help()
    
    except KeyboardInterrupt:
        print("\n\n⏹️  Testing interrupted by user")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        logger.error(f"CLI error: {e}", exc_info=True)
        sys.exit(1)

if __name__ == '__main__':
    main()
