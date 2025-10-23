"""
Main evaluator class - refactored and simplified
"""

import asyncio
import json
import logging
import uuid
from typing import Dict, List, Optional, Any
from datetime import datetime

from deepeval.test_case import LLMTestCase
from deepeval.metrics import BaseMetric

from ..workflow import WorkflowExecutor, WorkflowEvaluator, StateManager
from ..metrics import (
    LegalAccuracyMetric,
    ReportSelectionMetric, 
    DataRetrievalMetric,
    ResponseCompletenessMetric,
    ConversationFlowMetric,
    PerformanceMetric
)
from ..test_cases import TestCaseManager

logger = logging.getLogger(__name__)

class NyxoAgentEvaluator:
    """
    Main evaluator class for testing Nyxo AI Agent using DeepEval framework.
    
    This class provides comprehensive testing capabilities including:
    - Legal domain-specific evaluation metrics
    - End-to-end workflow testing
    - Performance benchmarking
    - Custom test case execution
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize the evaluator with configuration.
        
        Args:
            config: Optional configuration dictionary
        """
        self.config = config or {}
        self.test_case_manager = TestCaseManager()
        self.metrics = self._initialize_metrics()
        self.results_history = []
        
        # Initialize workflow components
        self.workflow_executor = WorkflowExecutor(config)
        self.workflow_evaluator = WorkflowEvaluator()
        self.state_manager = StateManager()
    
    def _initialize_metrics(self) -> List[BaseMetric]:
        """Initialize all evaluation metrics"""
        return [
            LegalAccuracyMetric(),
            ReportSelectionMetric(),
            DataRetrievalMetric(),
            ResponseCompletenessMetric(),
            ConversationFlowMetric(),
            PerformanceMetric()
        ]
    
    async def evaluate_single_query(
        self, 
        query: str, 
        expected_data: Optional[Dict] = None,
        expected_reports: Optional[List[str]] = None,
        user_id: str = "test_user",
        schema: str = "test_schema"
    ) -> Dict[str, Any]:
        """
        Evaluate a single query against the AI agent.
        
        Args:
            query: The user query to test
            expected_data: Expected data structure/content
            expected_reports: Expected reports to be selected
            user_id: Test user ID
            schema: Test schema
            
        Returns:
            Dictionary containing evaluation results
        """
        logger.info(f"Evaluating single query: {query[:100]}...")
        
        # Create test state
        state = self.state_manager.create_test_state(
            query=query,
            user_id=user_id,
            schema=schema
        )
        
        # Record start time
        start_time = datetime.now()
        
        try:
            # Execute the agent workflow
            result = await self.workflow_executor.execute_workflow(state)
            
            # Record execution time
            execution_time = (datetime.now() - start_time).total_seconds()
            
            # Create test case for evaluation
            test_case = LLMTestCase(
                input=query,
                actual_output=result.get('answer', ''),
                expected_output=expected_data.get('expected_answer', '') if expected_data else '',
                context=result.get('context', []),
                retrieval_context=result.get('retrieved_data', [])
            )
            
            # Run evaluation with all metrics
            evaluation_results = await self._evaluate_with_metrics(
                test_case, expected_data, expected_reports
            )
            
            # Add workflow-specific evaluations
            workflow_evaluation = self.workflow_evaluator.evaluate_workflow_execution(result)
            evaluation_results.update(workflow_evaluation)
            
            # Compile final results with comprehensive workflow information
            final_results = {
                'query': query,
                'execution_time': execution_time,
                'agent_response': result.get('answer', ''),
                'selected_reports': result.get('selected_reports', []),
                'retrieved_data': result.get('retrieved_data', {}),
                'context': result.get('context', []),
                'workflow_execution_trace': result.get('workflow_execution_trace', {}),
                'workflow_metrics': result.get('workflow_metrics', {}),
                'metrics': evaluation_results,
                'overall_score': self._calculate_overall_score(evaluation_results),
                'timestamp': datetime.now().isoformat(),
                'success': result.get('success', False),
                'partial_execution': result.get('partial_execution', False)
            }
            
            # Store results
            self.results_history.append(final_results)
            
            return final_results
            
        except Exception as e:
            logger.error(f"Error during evaluation: {e}")
            error_results = {
                'query': query,
                'execution_time': (datetime.now() - start_time).total_seconds(),
                'error': str(e),
                'success': False,
                'timestamp': datetime.now().isoformat()
            }
            self.results_history.append(error_results)
            return error_results
    
    async def _evaluate_with_metrics(
        self, 
        test_case: LLMTestCase, 
        expected_data: Optional[Dict], 
        expected_reports: Optional[List[str]]
    ) -> Dict[str, Any]:
        """Run evaluation with all metrics"""
        evaluation_results = {}
        
        for metric in self.metrics:
            try:
                # Configure metric with expected data
                if hasattr(metric, 'set_expected_data'):
                    metric.set_expected_data(expected_data)
                if hasattr(metric, 'set_expected_reports'):
                    metric.set_expected_reports(expected_reports)
                
                # Measure metric
                score = await metric.a_measure(test_case)
                evaluation_results[metric.__class__.__name__] = {
                    'score': score,
                    'reason': getattr(metric, 'reason', ''),
                    'success': getattr(metric, 'success', False)
                }
            except Exception as e:
                logger.error(f"Error evaluating metric {metric.__class__.__name__}: {e}")
                evaluation_results[metric.__class__.__name__] = {
                    'score': 0.0,
                    'reason': f'Evaluation error: {str(e)}',
                    'success': False
                }
        
        return evaluation_results
    
    async def evaluate_test_suite(self, test_suite_name: str) -> Dict[str, Any]:
        """
        Evaluate a complete test suite.
        
        Args:
            test_suite_name: Name of the test suite to run
            
        Returns:
            Aggregated results for the entire test suite
        """
        logger.info(f"Evaluating test suite: {test_suite_name}")
        
        # Load test cases
        test_cases = self.test_case_manager.load_test_suite(test_suite_name)
        
        if not test_cases:
            logger.warning(f"No test cases found for suite: {test_suite_name}")
            return {'error': f'No test cases found for suite: {test_suite_name}'}
        
        suite_results = []
        start_time = datetime.now()
        
        # Run each test case
        for test_case in test_cases:
            try:
                result = await self.evaluate_single_query(
                    query=test_case['query'],
                    expected_data=test_case.get('expected_data'),
                    expected_reports=test_case.get('expected_reports'),
                    user_id=test_case.get('user_id', 'test_user'),
                    schema=test_case.get('schema', 'test_schema')
                )
                suite_results.append(result)
                
            except Exception as e:
                logger.error(f"Error evaluating test case: {e}")
                suite_results.append({
                    'query': test_case['query'],
                    'error': str(e),
                    'success': False
                })
        
        # Calculate suite-level metrics
        total_time = (datetime.now() - start_time).total_seconds()
        successful_tests = sum(1 for r in suite_results if r.get('success', False))
        
        suite_summary = {
            'test_suite': test_suite_name,
            'total_tests': len(test_cases),
            'successful_tests': successful_tests,
            'success_rate': successful_tests / len(test_cases) if test_cases else 0,
            'total_execution_time': total_time,
            'average_execution_time': total_time / len(test_cases) if test_cases else 0,
            'overall_score': self._calculate_suite_score(suite_results),
            'individual_results': suite_results,
            'timestamp': datetime.now().isoformat()
        }
        
        return suite_summary
    
    def _calculate_overall_score(self, evaluation_results: Dict[str, Any]) -> float:
        """Calculate overall score from individual metric scores"""
        if not evaluation_results:
            return 0.0
        
        # Weight different metrics based on importance
        weights = {
            'LegalAccuracyMetric': 0.25,
            'ReportSelectionMetric': 0.15,
            'DataRetrievalMetric': 0.15,
            'ResponseCompletenessMetric': 0.1,
            'ConversationFlowMetric': 0.1,
            'PerformanceMetric': 0.05,
            # Workflow metrics
            'WorkflowCompletenessMetric': 0.1,
            'DecisionQualityMetric': 0.05,
            'WorkflowEfficiencyMetric': 0.03,
            'ErrorHandlingMetric': 0.02
        }
        
        weighted_score = 0.0
        total_weight = 0.0
        
        for metric_name, result in evaluation_results.items():
            if metric_name in weights and isinstance(result, dict):
                score = result.get('score', 0.0)
                weight = weights[metric_name]
                weighted_score += score * weight
                total_weight += weight
        
        return weighted_score / total_weight if total_weight > 0 else 0.0
    
    def _calculate_suite_score(self, suite_results: List[Dict[str, Any]]) -> float:
        """Calculate overall score for a test suite"""
        if not suite_results:
            return 0.0
        
        scores = [r.get('overall_score', 0.0) for r in suite_results if 'overall_score' in r]
        return sum(scores) / len(scores) if scores else 0.0
    
    def export_results(self, filepath: str, format: str = 'json') -> None:
        """
        Export evaluation results to file.
        
        Args:
            filepath: Path to save results
            format: Export format ('json' or 'csv')
        """
        if format.lower() == 'json':
            with open(filepath, 'w') as f:
                json.dump(self.results_history, f, indent=2)
        elif format.lower() == 'csv':
            import pandas as pd
            
            # Flatten results for CSV export
            flattened_results = []
            for result in self.results_history:
                flat_result = {
                    'query': result.get('query', ''),
                    'execution_time': result.get('execution_time', 0),
                    'success': result.get('success', False),
                    'overall_score': result.get('overall_score', 0),
                    'timestamp': result.get('timestamp', '')
                }
                
                # Add metric scores
                metrics = result.get('metrics', {})
                for metric_name, metric_data in metrics.items():
                    if isinstance(metric_data, dict):
                        flat_result[f'{metric_name}_score'] = metric_data.get('score', 0)
                        flat_result[f'{metric_name}_success'] = metric_data.get('success', False)
                
                flattened_results.append(flat_result)
            
            df = pd.DataFrame(flattened_results)
            df.to_csv(filepath, index=False)
        
        logger.info(f"Results exported to {filepath}")
    
    def get_summary_report(self) -> Dict[str, Any]:
        """Generate a summary report of all evaluations"""
        if not self.results_history:
            return {'message': 'No evaluation results available'}
        
        successful_results = [r for r in self.results_history if r.get('success', False)]
        
        return {
            'total_evaluations': len(self.results_history),
            'successful_evaluations': len(successful_results),
            'success_rate': len(successful_results) / len(self.results_history),
            'average_execution_time': sum(r.get('execution_time', 0) for r in self.results_history) / len(self.results_history),
            'average_overall_score': sum(r.get('overall_score', 0) for r in successful_results) / len(successful_results) if successful_results else 0,
            'last_evaluation': self.results_history[-1]['timestamp'] if self.results_history else None
        }
