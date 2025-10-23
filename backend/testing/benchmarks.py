"""
Benchmarking and performance monitoring for Nyxo AI Agent.

This module provides:
- Performance benchmarking
- Load testing capabilities
- Comparative analysis
- Performance regression detection
"""

import asyncio
import time
import statistics
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import json

from .evaluator import NyxoAgentEvaluator
from .test_cases import TestCaseManager

logger = logging.getLogger(__name__)

class BenchmarkRunner:
    """
    Runs performance benchmarks and comparative analysis for the AI agent.
    """
    
    def __init__(self, evaluator: Optional[NyxoAgentEvaluator] = None):
        """
        Initialize benchmark runner.
        
        Args:
            evaluator: Optional evaluator instance (creates new if not provided)
        """
        self.evaluator = evaluator or NyxoAgentEvaluator()
        self.test_case_manager = TestCaseManager()
        self.benchmark_history = []
    
    async def run_performance_benchmark(
        self,
        test_suite: str = "performance_benchmarks",
        iterations: int = 3,
        concurrent_requests: int = 1
    ) -> Dict[str, Any]:
        """
        Run performance benchmark tests.
        
        Args:
            test_suite: Name of test suite to use
            iterations: Number of iterations per test case
            concurrent_requests: Number of concurrent requests to simulate
            
        Returns:
            Benchmark results dictionary
        """
        logger.info(f"Starting performance benchmark: {test_suite} ({iterations} iterations, {concurrent_requests} concurrent)")
        
        test_cases = self.test_case_manager.load_test_suite(test_suite)
        if not test_cases:
            logger.error(f"No test cases found for suite: {test_suite}")
            return {"error": f"No test cases found for suite: {test_suite}"}
        
        benchmark_start = time.time()
        results = []
        
        for test_case in test_cases:
            logger.info(f"Benchmarking test case: {test_case.get('id', 'unknown')}")
            
            case_results = await self._benchmark_single_case(
                test_case, iterations, concurrent_requests
            )
            results.append(case_results)
        
        total_benchmark_time = time.time() - benchmark_start
        
        # Calculate aggregate statistics
        aggregate_stats = self._calculate_aggregate_stats(results)
        
        benchmark_results = {
            "benchmark_id": f"bench_{int(time.time())}",
            "test_suite": test_suite,
            "configuration": {
                "iterations": iterations,
                "concurrent_requests": concurrent_requests,
                "total_test_cases": len(test_cases)
            },
            "execution_summary": {
                "total_benchmark_time": total_benchmark_time,
                "total_individual_tests": len(test_cases) * iterations * concurrent_requests,
                **aggregate_stats
            },
            "individual_results": results,
            "timestamp": datetime.now().isoformat()
        }
        
        # Store in history
        self.benchmark_history.append(benchmark_results)
        
        return benchmark_results
    
    async def _benchmark_single_case(
        self,
        test_case: Dict[str, Any],
        iterations: int,
        concurrent_requests: int
    ) -> Dict[str, Any]:
        """Benchmark a single test case"""
        query = test_case['query']
        expected_data = test_case.get('expected_data')
        expected_reports = test_case.get('expected_reports')
        expected_response_time = test_case.get('expected_response_time')
        
        all_results = []
        
        for iteration in range(iterations):
            if concurrent_requests == 1:
                # Sequential execution
                result = await self.evaluator.evaluate_single_query(
                    query=query,
                    expected_data=expected_data,
                    expected_reports=expected_reports
                )
                all_results.append(result)
            else:
                # Concurrent execution
                concurrent_results = await self._run_concurrent_requests(
                    query, expected_data, expected_reports, concurrent_requests
                )
                all_results.extend(concurrent_results)
        
        # Calculate statistics
        execution_times = [r.get('execution_time', 0) for r in all_results if 'execution_time' in r]
        overall_scores = [r.get('overall_score', 0) for r in all_results if 'overall_score' in r]
        success_count = sum(1 for r in all_results if r.get('success', False))
        
        stats = {
            "test_case_id": test_case.get('id', 'unknown'),
            "query": query,
            "total_executions": len(all_results),
            "successful_executions": success_count,
            "success_rate": success_count / len(all_results) if all_results else 0,
            "execution_time_stats": self._calculate_time_stats(execution_times),
            "score_stats": self._calculate_score_stats(overall_scores),
            "performance_rating": self._calculate_performance_rating(
                execution_times, expected_response_time, overall_scores
            ),
            "individual_results": all_results
        }
        
        return stats
    
    async def _run_concurrent_requests(
        self,
        query: str,
        expected_data: Optional[Dict],
        expected_reports: Optional[List[str]],
        concurrent_count: int
    ) -> List[Dict[str, Any]]:
        """Run multiple concurrent requests"""
        tasks = []
        
        for _ in range(concurrent_count):
            task = self.evaluator.evaluate_single_query(
                query=query,
                expected_data=expected_data,
                expected_reports=expected_reports
            )
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle exceptions
        processed_results = []
        for result in results:
            if isinstance(result, Exception):
                processed_results.append({
                    "success": False,
                    "error": str(result),
                    "execution_time": 0,
                    "overall_score": 0
                })
            else:
                processed_results.append(result)
        
        return processed_results
    
    def _calculate_time_stats(self, execution_times: List[float]) -> Dict[str, float]:
        """Calculate execution time statistics"""
        if not execution_times:
            return {
                "min": 0, "max": 0, "mean": 0, "median": 0, 
                "std_dev": 0, "p95": 0, "p99": 0
            }
        
        return {
            "min": min(execution_times),
            "max": max(execution_times),
            "mean": statistics.mean(execution_times),
            "median": statistics.median(execution_times),
            "std_dev": statistics.stdev(execution_times) if len(execution_times) > 1 else 0,
            "p95": self._percentile(execution_times, 95),
            "p99": self._percentile(execution_times, 99)
        }
    
    def _calculate_score_stats(self, scores: List[float]) -> Dict[str, float]:
        """Calculate score statistics"""
        if not scores:
            return {"min": 0, "max": 0, "mean": 0, "median": 0, "std_dev": 0}
        
        return {
            "min": min(scores),
            "max": max(scores),
            "mean": statistics.mean(scores),
            "median": statistics.median(scores),
            "std_dev": statistics.stdev(scores) if len(scores) > 1 else 0
        }
    
    def _percentile(self, data: List[float], percentile: int) -> float:
        """Calculate percentile of data"""
        if not data:
            return 0.0
        
        sorted_data = sorted(data)
        index = (percentile / 100) * (len(sorted_data) - 1)
        
        if index.is_integer():
            return sorted_data[int(index)]
        else:
            lower_index = int(index)
            upper_index = lower_index + 1
            weight = index - lower_index
            
            if upper_index >= len(sorted_data):
                return sorted_data[lower_index]
            
            return sorted_data[lower_index] * (1 - weight) + sorted_data[upper_index] * weight
    
    def _calculate_performance_rating(
        self,
        execution_times: List[float],
        expected_time: Optional[float],
        scores: List[float]
    ) -> str:
        """Calculate overall performance rating"""
        if not execution_times or not scores:
            return "insufficient_data"
        
        avg_time = statistics.mean(execution_times)
        avg_score = statistics.mean(scores)
        
        # Time rating
        if expected_time:
            time_ratio = avg_time / expected_time
            if time_ratio <= 0.5:
                time_rating = "excellent"
            elif time_ratio <= 0.8:
                time_rating = "good"
            elif time_ratio <= 1.2:
                time_rating = "acceptable"
            else:
                time_rating = "poor"
        else:
            # Default time thresholds
            if avg_time <= 5:
                time_rating = "excellent"
            elif avg_time <= 10:
                time_rating = "good"
            elif avg_time <= 20:
                time_rating = "acceptable"
            else:
                time_rating = "poor"
        
        # Score rating
        if avg_score >= 0.9:
            score_rating = "excellent"
        elif avg_score >= 0.8:
            score_rating = "good"
        elif avg_score >= 0.7:
            score_rating = "acceptable"
        else:
            score_rating = "poor"
        
        # Combined rating (worst of the two)
        ratings = ["excellent", "good", "acceptable", "poor"]
        time_index = ratings.index(time_rating)
        score_index = ratings.index(score_rating)
        
        return ratings[max(time_index, score_index)]
    
    def _calculate_aggregate_stats(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate aggregate statistics across all test cases"""
        if not results:
            return {}
        
        # Collect all execution times and scores
        all_times = []
        all_scores = []
        total_executions = 0
        total_successful = 0
        
        for result in results:
            if 'execution_time_stats' in result:
                time_stats = result['execution_time_stats']
                # Use individual results for more accurate aggregation
                individual_results = result.get('individual_results', [])
                for individual in individual_results:
                    if 'execution_time' in individual:
                        all_times.append(individual['execution_time'])
                    if 'overall_score' in individual:
                        all_scores.append(individual['overall_score'])
            
            total_executions += result.get('total_executions', 0)
            total_successful += result.get('successful_executions', 0)
        
        return {
            "overall_success_rate": total_successful / total_executions if total_executions > 0 else 0,
            "overall_execution_time_stats": self._calculate_time_stats(all_times),
            "overall_score_stats": self._calculate_score_stats(all_scores),
            "total_executions": total_executions,
            "total_successful": total_successful
        }
    
    async def run_load_test(
        self,
        query: str,
        concurrent_users: List[int] = [1, 5, 10, 20],
        duration_seconds: int = 60,
        ramp_up_seconds: int = 10
    ) -> Dict[str, Any]:
        """
        Run load testing with varying concurrent users.
        
        Args:
            query: Query to test with
            concurrent_users: List of concurrent user counts to test
            duration_seconds: Duration of each load test phase
            ramp_up_seconds: Time to ramp up to target concurrency
            
        Returns:
            Load test results
        """
        logger.info(f"Starting load test with query: {query[:50]}...")
        
        load_test_results = {
            "test_id": f"load_test_{int(time.time())}",
            "query": query,
            "configuration": {
                "concurrent_users": concurrent_users,
                "duration_seconds": duration_seconds,
                "ramp_up_seconds": ramp_up_seconds
            },
            "results": [],
            "timestamp": datetime.now().isoformat()
        }
        
        for user_count in concurrent_users:
            logger.info(f"Testing with {user_count} concurrent users")
            
            phase_results = await self._run_load_test_phase(
                query, user_count, duration_seconds, ramp_up_seconds
            )
            
            load_test_results["results"].append({
                "concurrent_users": user_count,
                **phase_results
            })
        
        return load_test_results
    
    async def _run_load_test_phase(
        self,
        query: str,
        concurrent_users: int,
        duration_seconds: int,
        ramp_up_seconds: int
    ) -> Dict[str, Any]:
        """Run a single phase of load testing"""
        start_time = time.time()
        end_time = start_time + duration_seconds
        
        # Calculate request intervals for ramp-up
        ramp_up_interval = ramp_up_seconds / concurrent_users if concurrent_users > 0 else 0
        
        tasks = []
        request_times = []
        
        # Start tasks with ramp-up
        for i in range(concurrent_users):
            # Delay start for ramp-up
            await asyncio.sleep(ramp_up_interval)
            
            task = asyncio.create_task(
                self._load_test_worker(query, end_time, request_times)
            )
            tasks.append(task)
        
        # Wait for all tasks to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        total_requests = 0
        successful_requests = 0
        failed_requests = 0
        all_response_times = []
        
        for result in results:
            if isinstance(result, dict):
                total_requests += result.get('total_requests', 0)
                successful_requests += result.get('successful_requests', 0)
                failed_requests += result.get('failed_requests', 0)
                all_response_times.extend(result.get('response_times', []))
        
        # Calculate metrics
        actual_duration = time.time() - start_time
        throughput = total_requests / actual_duration if actual_duration > 0 else 0
        
        return {
            "duration": actual_duration,
            "total_requests": total_requests,
            "successful_requests": successful_requests,
            "failed_requests": failed_requests,
            "success_rate": successful_requests / total_requests if total_requests > 0 else 0,
            "throughput_rps": throughput,
            "response_time_stats": self._calculate_time_stats(all_response_times)
        }
    
    async def _load_test_worker(
        self,
        query: str,
        end_time: float,
        request_times: List[float]
    ) -> Dict[str, Any]:
        """Worker function for load testing"""
        total_requests = 0
        successful_requests = 0
        failed_requests = 0
        response_times = []
        
        while time.time() < end_time:
            request_start = time.time()
            
            try:
                result = await self.evaluator.evaluate_single_query(query)
                response_time = time.time() - request_start
                
                response_times.append(response_time)
                total_requests += 1
                
                if result.get('success', False):
                    successful_requests += 1
                else:
                    failed_requests += 1
                    
            except Exception as e:
                response_time = time.time() - request_start
                response_times.append(response_time)
                total_requests += 1
                failed_requests += 1
                logger.error(f"Load test request failed: {e}")
            
            # Small delay to prevent overwhelming the system
            await asyncio.sleep(0.1)
        
        return {
            "total_requests": total_requests,
            "successful_requests": successful_requests,
            "failed_requests": failed_requests,
            "response_times": response_times
        }
    
    def compare_benchmarks(
        self,
        benchmark_ids: List[str]
    ) -> Dict[str, Any]:
        """
        Compare multiple benchmark results.
        
        Args:
            benchmark_ids: List of benchmark IDs to compare
            
        Returns:
            Comparison analysis
        """
        benchmarks = []
        
        for benchmark_id in benchmark_ids:
            benchmark = self._find_benchmark_by_id(benchmark_id)
            if benchmark:
                benchmarks.append(benchmark)
            else:
                logger.warning(f"Benchmark not found: {benchmark_id}")
        
        if len(benchmarks) < 2:
            return {"error": "Need at least 2 benchmarks to compare"}
        
        comparison = {
            "comparison_id": f"comp_{int(time.time())}",
            "benchmarks": benchmark_ids,
            "comparison_summary": self._generate_comparison_summary(benchmarks),
            "detailed_comparison": self._generate_detailed_comparison(benchmarks),
            "timestamp": datetime.now().isoformat()
        }
        
        return comparison
    
    def _find_benchmark_by_id(self, benchmark_id: str) -> Optional[Dict[str, Any]]:
        """Find benchmark by ID in history"""
        for benchmark in self.benchmark_history:
            if benchmark.get('benchmark_id') == benchmark_id:
                return benchmark
        return None
    
    def _generate_comparison_summary(self, benchmarks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate high-level comparison summary"""
        summary = {
            "benchmark_count": len(benchmarks),
            "performance_trends": {},
            "best_performing": None,
            "worst_performing": None
        }
        
        # Compare overall metrics
        overall_scores = []
        overall_times = []
        
        for benchmark in benchmarks:
            exec_summary = benchmark.get('execution_summary', {})
            
            if 'overall_score_stats' in exec_summary:
                score_stats = exec_summary['overall_score_stats']
                overall_scores.append({
                    'benchmark_id': benchmark.get('benchmark_id'),
                    'mean_score': score_stats.get('mean', 0)
                })
            
            if 'overall_execution_time_stats' in exec_summary:
                time_stats = exec_summary['overall_execution_time_stats']
                overall_times.append({
                    'benchmark_id': benchmark.get('benchmark_id'),
                    'mean_time': time_stats.get('mean', 0)
                })
        
        # Find best and worst performing
        if overall_scores:
            best_score = max(overall_scores, key=lambda x: x['mean_score'])
            worst_score = min(overall_scores, key=lambda x: x['mean_score'])
            summary['best_performing'] = best_score['benchmark_id']
            summary['worst_performing'] = worst_score['benchmark_id']
        
        return summary
    
    def _generate_detailed_comparison(self, benchmarks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate detailed comparison analysis"""
        detailed = {
            "execution_time_comparison": [],
            "score_comparison": [],
            "success_rate_comparison": []
        }
        
        for benchmark in benchmarks:
            benchmark_id = benchmark.get('benchmark_id')
            exec_summary = benchmark.get('execution_summary', {})
            
            # Execution time comparison
            if 'overall_execution_time_stats' in exec_summary:
                time_stats = exec_summary['overall_execution_time_stats']
                detailed['execution_time_comparison'].append({
                    'benchmark_id': benchmark_id,
                    'mean_time': time_stats.get('mean', 0),
                    'median_time': time_stats.get('median', 0),
                    'p95_time': time_stats.get('p95', 0)
                })
            
            # Score comparison
            if 'overall_score_stats' in exec_summary:
                score_stats = exec_summary['overall_score_stats']
                detailed['score_comparison'].append({
                    'benchmark_id': benchmark_id,
                    'mean_score': score_stats.get('mean', 0),
                    'median_score': score_stats.get('median', 0),
                    'min_score': score_stats.get('min', 0),
                    'max_score': score_stats.get('max', 0)
                })
            
            # Success rate comparison
            detailed['success_rate_comparison'].append({
                'benchmark_id': benchmark_id,
                'success_rate': exec_summary.get('overall_success_rate', 0)
            })
        
        return detailed
    
    def export_benchmark_results(self, filepath: str, benchmark_ids: Optional[List[str]] = None):
        """
        Export benchmark results to file.
        
        Args:
            filepath: Path to save results
            benchmark_ids: Optional list of specific benchmark IDs to export
        """
        if benchmark_ids:
            results_to_export = [
                b for b in self.benchmark_history 
                if b.get('benchmark_id') in benchmark_ids
            ]
        else:
            results_to_export = self.benchmark_history
        
        export_data = {
            "export_timestamp": datetime.now().isoformat(),
            "benchmark_count": len(results_to_export),
            "benchmarks": results_to_export
        }
        
        with open(filepath, 'w') as f:
            json.dump(export_data, f, indent=2)
        
        logger.info(f"Exported {len(results_to_export)} benchmark results to {filepath}")
    
    def get_performance_trends(self, days: int = 30) -> Dict[str, Any]:
        """
        Analyze performance trends over time.
        
        Args:
            days: Number of days to analyze
            
        Returns:
            Performance trend analysis
        """
        cutoff_date = datetime.now() - timedelta(days=days)
        
        recent_benchmarks = [
            b for b in self.benchmark_history
            if datetime.fromisoformat(b['timestamp']) >= cutoff_date
        ]
        
        if not recent_benchmarks:
            return {"message": f"No benchmarks found in the last {days} days"}
        
        # Sort by timestamp
        recent_benchmarks.sort(key=lambda x: x['timestamp'])
        
        trends = {
            "analysis_period": f"Last {days} days",
            "benchmark_count": len(recent_benchmarks),
            "performance_metrics": {
                "execution_time_trend": self._analyze_time_trend(recent_benchmarks),
                "score_trend": self._analyze_score_trend(recent_benchmarks),
                "success_rate_trend": self._analyze_success_rate_trend(recent_benchmarks)
            },
            "summary": self._generate_trend_summary(recent_benchmarks)
        }
        
        return trends
    
    def _analyze_time_trend(self, benchmarks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze execution time trends"""
        times = []
        dates = []
        
        for benchmark in benchmarks:
            exec_summary = benchmark.get('execution_summary', {})
            if 'overall_execution_time_stats' in exec_summary:
                time_stats = exec_summary['overall_execution_time_stats']
                times.append(time_stats.get('mean', 0))
                dates.append(benchmark['timestamp'])
        
        if len(times) < 2:
            return {"trend": "insufficient_data"}
        
        # Simple trend analysis
        first_half = times[:len(times)//2]
        second_half = times[len(times)//2:]
        
        first_avg = statistics.mean(first_half)
        second_avg = statistics.mean(second_half)
        
        if second_avg < first_avg * 0.95:
            trend = "improving"
        elif second_avg > first_avg * 1.05:
            trend = "degrading"
        else:
            trend = "stable"
        
        return {
            "trend": trend,
            "first_period_avg": first_avg,
            "second_period_avg": second_avg,
            "change_percentage": ((second_avg - first_avg) / first_avg) * 100 if first_avg > 0 else 0
        }
    
    def _analyze_score_trend(self, benchmarks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze score trends"""
        scores = []
        
        for benchmark in benchmarks:
            exec_summary = benchmark.get('execution_summary', {})
            if 'overall_score_stats' in exec_summary:
                score_stats = exec_summary['overall_score_stats']
                scores.append(score_stats.get('mean', 0))
        
        if len(scores) < 2:
            return {"trend": "insufficient_data"}
        
        first_half = scores[:len(scores)//2]
        second_half = scores[len(scores)//2:]
        
        first_avg = statistics.mean(first_half)
        second_avg = statistics.mean(second_half)
        
        if second_avg > first_avg * 1.02:
            trend = "improving"
        elif second_avg < first_avg * 0.98:
            trend = "degrading"
        else:
            trend = "stable"
        
        return {
            "trend": trend,
            "first_period_avg": first_avg,
            "second_period_avg": second_avg,
            "change_percentage": ((second_avg - first_avg) / first_avg) * 100 if first_avg > 0 else 0
        }
    
    def _analyze_success_rate_trend(self, benchmarks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze success rate trends"""
        success_rates = []
        
        for benchmark in benchmarks:
            exec_summary = benchmark.get('execution_summary', {})
            success_rates.append(exec_summary.get('overall_success_rate', 0))
        
        if len(success_rates) < 2:
            return {"trend": "insufficient_data"}
        
        first_half = success_rates[:len(success_rates)//2]
        second_half = success_rates[len(success_rates)//2:]
        
        first_avg = statistics.mean(first_half)
        second_avg = statistics.mean(second_half)
        
        if second_avg > first_avg * 1.01:
            trend = "improving"
        elif second_avg < first_avg * 0.99:
            trend = "degrading"
        else:
            trend = "stable"
        
        return {
            "trend": trend,
            "first_period_avg": first_avg,
            "second_period_avg": second_avg,
            "change_percentage": ((second_avg - first_avg) / first_avg) * 100 if first_avg > 0 else 0
        }
    
    def _generate_trend_summary(self, benchmarks: List[Dict[str, Any]]) -> str:
        """Generate a summary of performance trends"""
        if len(benchmarks) < 2:
            return "Insufficient data for trend analysis"
        
        # Get latest benchmark performance
        latest = benchmarks[-1]
        exec_summary = latest.get('execution_summary', {})
        
        latest_success_rate = exec_summary.get('overall_success_rate', 0)
        
        if 'overall_execution_time_stats' in exec_summary:
            latest_avg_time = exec_summary['overall_execution_time_stats'].get('mean', 0)
        else:
            latest_avg_time = 0
        
        if 'overall_score_stats' in exec_summary:
            latest_avg_score = exec_summary['overall_score_stats'].get('mean', 0)
        else:
            latest_avg_score = 0
        
        summary_parts = []
        
        if latest_success_rate >= 0.95:
            summary_parts.append("High reliability")
        elif latest_success_rate >= 0.85:
            summary_parts.append("Good reliability")
        else:
            summary_parts.append("Reliability concerns")
        
        if latest_avg_time <= 5:
            summary_parts.append("excellent response times")
        elif latest_avg_time <= 15:
            summary_parts.append("good response times")
        else:
            summary_parts.append("slow response times")
        
        if latest_avg_score >= 0.9:
            summary_parts.append("high quality responses")
        elif latest_avg_score >= 0.7:
            summary_parts.append("acceptable quality responses")
        else:
            summary_parts.append("quality improvement needed")
        
        return f"Current performance: {', '.join(summary_parts)}"
