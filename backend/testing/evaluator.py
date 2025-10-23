"""
Main evaluator class for Nyxo AI Agent testing using DeepEval
"""

import asyncio
import json
import logging
import uuid
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime

from deepeval import evaluate
from deepeval.test_case import LLMTestCase
from deepeval.metrics import BaseMetric

from .metrics import (
    LegalAccuracyMetric,
    ReportSelectionMetric, 
    DataRetrievalMetric,
    ResponseCompletenessMetric,
    ConversationFlowMetric,
    PerformanceMetric
)
from .test_cases import TestCaseManager
from ..ai.workflow import get_workflow
from ..streaming.state import State
from ..database.unified_sqlite_checkpointer import UnifiedSQLiteCheckpointer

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
        self._setup_workflow_components()
    
    def _setup_workflow_components(self):
        """Setup workflow components for testing"""
        try:
            # Create a test checkpointer (in-memory for testing)
            test_db_path = self.config.get('test_db_path', ':memory:')
            self.checkpointer = UnifiedSQLiteCheckpointer(test_db_path)
            
            # Initialize the complete workflow
            self.workflow = get_workflow(self.checkpointer)
            
            logger.info("Workflow components initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize workflow components: {e}")
            # Fallback to None - will be handled in execution
            self.checkpointer = None
            self.workflow = None
        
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
        state = State({
            'query': query,
            'thread_id': str(uuid.uuid4()),
            'user_id': user_id,
            'schema': schema
        })
        
        # Record start time
        start_time = datetime.now()
        
        try:
            # Execute the agent workflow
            result = await self._execute_agent_workflow(state)
            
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
            
            # Add workflow-specific evaluations
            workflow_evaluation = self._evaluate_workflow_execution(result)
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
    
    async def benchmark_performance(
        self, 
        queries: List[str], 
        iterations: int = 3
    ) -> Dict[str, Any]:
        """
        Benchmark agent performance across multiple iterations.
        
        Args:
            queries: List of queries to benchmark
            iterations: Number of iterations per query
            
        Returns:
            Performance benchmark results
        """
        logger.info(f"Running performance benchmark with {len(queries)} queries, {iterations} iterations each")
        
        benchmark_results = []
        
        for query in queries:
            query_results = []
            
            for i in range(iterations):
                logger.debug(f"Benchmarking query iteration {i+1}/{iterations}: {query[:50]}...")
                
                result = await self.evaluate_single_query(query)
                query_results.append({
                    'iteration': i + 1,
                    'execution_time': result.get('execution_time', 0),
                    'success': result.get('success', False),
                    'overall_score': result.get('overall_score', 0)
                })
            
            # Calculate statistics for this query
            execution_times = [r['execution_time'] for r in query_results]
            scores = [r['overall_score'] for r in query_results]
            
            query_benchmark = {
                'query': query,
                'iterations': iterations,
                'avg_execution_time': sum(execution_times) / len(execution_times),
                'min_execution_time': min(execution_times),
                'max_execution_time': max(execution_times),
                'avg_score': sum(scores) / len(scores),
                'success_rate': sum(1 for r in query_results if r['success']) / iterations,
                'individual_results': query_results
            }
            
            benchmark_results.append(query_benchmark)
        
        return {
            'benchmark_summary': {
                'total_queries': len(queries),
                'iterations_per_query': iterations,
                'total_executions': len(queries) * iterations,
                'avg_execution_time': sum(r['avg_execution_time'] for r in benchmark_results) / len(benchmark_results),
                'avg_score': sum(r['avg_score'] for r in benchmark_results) / len(benchmark_results),
                'overall_success_rate': sum(r['success_rate'] for r in benchmark_results) / len(benchmark_results)
            },
            'query_results': benchmark_results,
            'timestamp': datetime.now().isoformat()
        }
    
    async def _execute_agent_workflow(self, state: State) -> Dict[str, Any]:
        """
        Execute the complete LangGraph workflow with comprehensive node-by-node tracking.
        
        Args:
            state: The state object for the workflow
            
        Returns:
            Dictionary containing detailed workflow results and execution trace
        """
        if not self.workflow:
            logger.error("Workflow not initialized")
            return {
                'answer': 'Error: Workflow not initialized',
                'success': False,
                'error': 'Workflow not initialized'
            }
        
        try:
            # Create thread configuration for the workflow
            thread_config = {
                "configurable": {
                    "thread_id": state.get('thread_id', str(uuid.uuid4())),
                    "user_id": state.get('user_id', 'test_user')
                }
            }
            
            logger.info(f"Executing complete workflow with node tracking for thread: {thread_config['configurable']['thread_id']}")
            
            # Initialize comprehensive tracking
            workflow_execution_trace = {
                'nodes_executed': [],
                'state_transitions': [],
                'decision_points': {},
                'execution_times': {},
                'errors': [],
                'interruptions': []
            }
            
            # Initialize state with all required fields
            initialized_state = self._initialize_complete_state(state)
            
            try:
                # Stream the workflow execution to capture node-by-node details
                final_state = None
                current_node = None
                node_start_time = None
                
                logger.info("Starting workflow streaming for comprehensive tracking")
                
                # Use streaming to capture each node execution
                for chunk in self.workflow.stream(initialized_state, config=thread_config):
                    chunk_time = datetime.now()
                    
                    # Handle different chunk types
                    if isinstance(chunk, dict):
                        # Extract node information
                        node_name = self._extract_node_name_from_chunk(chunk)
                        
                        if node_name:
                            # Record node execution start
                            if current_node != node_name:
                                # Finish previous node timing
                                if current_node and node_start_time:
                                    execution_time = (chunk_time - node_start_time).total_seconds()
                                    workflow_execution_trace['execution_times'][current_node] = execution_time
                                
                                # Start new node timing
                                current_node = node_name
                                node_start_time = chunk_time
                                
                                logger.debug(f"Executing workflow node: {node_name}")
                                workflow_execution_trace['nodes_executed'].append({
                                    'node_name': node_name,
                                    'timestamp': chunk_time.isoformat(),
                                    'order': len(workflow_execution_trace['nodes_executed']) + 1
                                })
                            
                            # Capture state transition
                            node_state = chunk.get(node_name, {})
                            if node_state:
                                state_transition = self._capture_state_transition(
                                    node_name, node_state, chunk_time
                                )
                                workflow_execution_trace['state_transitions'].append(state_transition)
                                
                                # Capture decision points for specific nodes
                                if node_name in ['choose_category', 'choose_role_to_answer_query', 'choose_query_type']:
                                    decision = self._extract_decision_point(node_name, node_state)
                                    if decision:
                                        workflow_execution_trace['decision_points'][node_name] = decision
                        
                        # Check for interruptions
                        if '__interrupt__' in chunk:
                            interruption = {
                                'timestamp': chunk_time.isoformat(),
                                'type': 'workflow_interrupt',
                                'details': chunk['__interrupt__']
                            }
                            workflow_execution_trace['interruptions'].append(interruption)
                            logger.info(f"Workflow interruption detected: {interruption}")
                        
                        # Update final state
                        final_state = chunk
                
                # Finish timing for last node
                if current_node and node_start_time:
                    execution_time = (datetime.now() - node_start_time).total_seconds()
                    workflow_execution_trace['execution_times'][current_node] = execution_time
                
                # If streaming didn't work, fall back to invoke
                if final_state is None:
                    logger.warning("Streaming failed, falling back to invoke")
                    final_state = self.workflow.invoke(initialized_state, config=thread_config)
                
                # Extract comprehensive results from final state
                results = self._extract_comprehensive_results(
                    final_state, workflow_execution_trace, thread_config
                )
                
                logger.info(f"Workflow completed with {len(workflow_execution_trace['nodes_executed'])} nodes executed")
                
                return results
                
            except Exception as workflow_error:
                logger.error(f"Workflow execution failed: {workflow_error}")
                
                # Capture error in trace
                workflow_execution_trace['errors'].append({
                    'timestamp': datetime.now().isoformat(),
                    'error': str(workflow_error),
                    'node': current_node
                })
                
                # Try to get partial results
                partial_results = await self._get_partial_workflow_results(
                    thread_config, workflow_execution_trace, workflow_error
                )
                
                return partial_results
            
        except Exception as e:
            logger.error(f"Error executing complete workflow: {e}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            
            return {
                'answer': f'Error: {str(e)}',
                'success': False,
                'error': str(e),
                'selected_reports': [],
                'retrieved_data': {},
                'context': [],
                'workflow_execution_trace': workflow_execution_trace if 'workflow_execution_trace' in locals() else {}
            }
    
    def _initialize_complete_state(self, state: State) -> State:
        """
        Initialize state with all required fields for proper workflow execution.
        
        Args:
            state: Partial state from test input
            
        Returns:
            Complete state with all required fields
        """
        from ..streaming.state import QueryType
        
        # Get existing values or set defaults
        complete_state_dict = {
            # Core fields from input
            'query': state.get('query', ''),
            'thread_id': state.get('thread_id', str(uuid.uuid4())),
            'user_id': state.get('user_id', 'test_user'),
            'schema': state.get('schema', 'test_schema'),
            
            # Workflow state fields - initialize with defaults
            'category': '',
            'query_type': QueryType.UNKNOWN if hasattr(QueryType, 'UNKNOWN') else 'UNKNOWN',
            'tables': [],
            'columns': [],
            'sql_query': '',
            'sql_query_result': {},
            'answer': '',
            'role': '',
            'sections': [],
            'complete_context': '',
            'db_context': '',
            'db_data': '',
            'graph': '',
            'further_questions': '',
            'is_valid': False,
            'error': None,
            'database_considerations_met': '',
            'validation_reason': None,
            'validation_retry_count': 0,
            
            # Analysis workflow fields
            'analysis_plan': None,
            'parallel_execution_groups': [],
            'group_execution_results': {},
            'analysis_synthesis': None,
            'current_step_index': 0,
            'analysis_context': {},
            
            # Terminology enhancement fields
            'enhanced_query': '',
            'detected_terms': [],
            'context_additions': [],
            'query_confidence_score': 0.0,
            'enhancement_summary': {},
            'simple_plan': '',
            'abbreviations_expanded': False,
            'abbreviations_expanded_query': '',
            
            # Token tracking fields
            'token_usage': {},
            'todos': [],
            'files': {},
            
            # Lawfirm rules and report selection
            'lawfirm_rules': {},
            'selected_reports': [],
            'critique_on_report_selection': '',
            'selection_failure_count': 0
        }
        
        # Override with any existing values from input state
        for key, value in state.items():
            if key in complete_state_dict:
                complete_state_dict[key] = value
        
        logger.debug(f"Initialized complete state with {len(complete_state_dict)} fields")
        
        return State(complete_state_dict)
    
    def _extract_node_name_from_chunk(self, chunk: Dict) -> Optional[str]:
        """Extract node name from workflow chunk"""
        # Try different ways to get node name
        if 'langgraph_node' in chunk:
            return chunk['langgraph_node']
        
        # Look for node names in chunk keys (excluding special keys)
        special_keys = {'__interrupt__', '__metadata__', '__timestamp__'}
        for key in chunk.keys():
            if key not in special_keys and isinstance(chunk[key], dict):
                return key
        
        # If chunk has only one non-special key, that's likely the node
        non_special_keys = [k for k in chunk.keys() if k not in special_keys]
        if len(non_special_keys) == 1:
            return non_special_keys[0]
        
        return None
    
    def _capture_state_transition(self, node_name: str, node_state: Dict, timestamp: datetime) -> Dict:
        """Capture state transition details for a node"""
        transition = {
            'node_name': node_name,
            'timestamp': timestamp.isoformat(),
            'state_changes': {}
        }
        
        # Capture key state changes based on node type
        if node_name == 'choose_category':
            transition['state_changes'] = {
                'category': node_state.get('category', ''),
                'decision_reasoning': node_state.get('decision_reasoning', '')
            }
        
        elif node_name == 'choose_role_to_answer_query':
            transition['state_changes'] = {
                'role': node_state.get('role', ''),
                'role_reasoning': node_state.get('role_reasoning', '')
            }
        
        elif node_name == 'abbreviation_enhancement':
            transition['state_changes'] = {
                'enhanced_query': node_state.get('enhanced_query', ''),
                'abbreviations_expanded': node_state.get('abbreviations_expanded', False),
                'detected_terms': node_state.get('detected_terms', [])
            }
        
        elif node_name == 'choose_query_type':
            transition['state_changes'] = {
                'query_type': str(node_state.get('query_type', '')),
                'type_reasoning': node_state.get('type_reasoning', '')
            }
        
        elif node_name == 'report_based_answer_report_selection_node':
            transition['state_changes'] = {
                'selected_reports': node_state.get('selected_reports', []),
                'selection_reasoning': node_state.get('selection_reasoning', '')
            }
        
        elif node_name == 'report_based_answer_node':
            transition['state_changes'] = {
                'answer': node_state.get('answer', '')[:200] + '...' if len(node_state.get('answer', '')) > 200 else node_state.get('answer', ''),
                'retrieved_data_keys': list(node_state.get('retrieved_data', {}).keys()) if isinstance(node_state.get('retrieved_data'), dict) else []
            }
        
        else:
            # Generic state capture for other nodes
            important_fields = ['answer', 'error', 'is_valid', 'selected_reports', 'query_type', 'category', 'role']
            for field in important_fields:
                if field in node_state:
                    value = node_state[field]
                    # Truncate long strings
                    if isinstance(value, str) and len(value) > 200:
                        value = value[:200] + '...'
                    transition['state_changes'][field] = value
        
        return transition
    
    def _extract_decision_point(self, node_name: str, node_state: Dict) -> Optional[Dict]:
        """Extract decision point information from specific nodes"""
        if node_name == 'choose_category':
            return {
                'decision': node_state.get('category', ''),
                'options': ['GENERAL', 'LAW_KPI'],
                'reasoning': node_state.get('decision_reasoning', ''),
                'confidence': node_state.get('confidence', 0.0)
            }
        
        elif node_name == 'choose_role_to_answer_query':
            return {
                'decision': node_state.get('role', ''),
                'options': ['CEO', 'CFO', 'Managing Partner', 'Attorney'],
                'reasoning': node_state.get('role_reasoning', ''),
                'confidence': node_state.get('confidence', 0.0)
            }
        
        elif node_name == 'choose_query_type':
            return {
                'decision': str(node_state.get('query_type', '')),
                'options': ['DATABASE', 'ANALYSIS'],
                'reasoning': node_state.get('type_reasoning', ''),
                'confidence': node_state.get('confidence', 0.0)
            }
        
        return None
    
    def _extract_comprehensive_results(
        self, 
        final_state: Dict, 
        execution_trace: Dict, 
        thread_config: Dict
    ) -> Dict[str, Any]:
        """Extract comprehensive results from final state and execution trace"""
        
        # Extract answer from various possible locations
        answer = ''
        if isinstance(final_state, dict):
            # Try different possible answer fields
            answer_fields = ['answer', 'final_answer', 'response']
            for field in answer_fields:
                if field in final_state and final_state[field]:
                    answer = final_state[field]
                    break
            
            # If still no answer, try nested structures
            if not answer:
                for node_data in final_state.values():
                    if isinstance(node_data, dict):
                        for field in answer_fields:
                            if field in node_data and node_data[field]:
                                answer = node_data[field]
                                break
                        if answer:
                            break
        
        # Extract selected reports
        selected_reports = []
        if isinstance(final_state, dict):
            if 'selected_reports' in final_state:
                selected_reports = final_state['selected_reports'] or []
            else:
                # Look in state transitions for report selection
                for transition in execution_trace['state_transitions']:
                    if 'selected_reports' in transition['state_changes']:
                        selected_reports = transition['state_changes']['selected_reports']
                        break
        
        # Extract retrieved data
        retrieved_data = {}
        if isinstance(final_state, dict):
            data_fields = ['retrieved_data', 'db_data', 'sql_query_result']
            for field in data_fields:
                if field in final_state and final_state[field]:
                    if isinstance(final_state[field], dict):
                        retrieved_data.update(final_state[field])
                    else:
                        retrieved_data[field] = final_state[field]
        
        # Extract context from various sources
        context = []
        if isinstance(final_state, dict):
            context_fields = ['context', 'complete_context', 'db_context']
            for field in context_fields:
                if field in final_state and final_state[field]:
                    if isinstance(final_state[field], list):
                        context.extend(final_state[field])
                    elif isinstance(final_state[field], str):
                        context.append(final_state[field])
        
        # Determine success based on execution
        success = bool(answer and not execution_trace['errors'])
        
        # Calculate workflow metrics
        workflow_metrics = self._calculate_workflow_metrics(execution_trace)
        
        return {
            'answer': answer,
            'selected_reports': selected_reports,
            'retrieved_data': retrieved_data,
            'context': context,
            'workflow_execution_trace': execution_trace,
            'workflow_metrics': workflow_metrics,
            'final_state': final_state,
            'success': success
        }
    
    def _calculate_workflow_metrics(self, execution_trace: Dict) -> Dict[str, Any]:
        """Calculate metrics from workflow execution trace"""
        metrics = {
            'total_nodes_executed': len(execution_trace['nodes_executed']),
            'total_execution_time': sum(execution_trace['execution_times'].values()),
            'average_node_time': 0.0,
            'slowest_node': None,
            'fastest_node': None,
            'decision_points_count': len(execution_trace['decision_points']),
            'interruptions_count': len(execution_trace['interruptions']),
            'errors_count': len(execution_trace['errors']),
            'workflow_path': [node['node_name'] for node in execution_trace['nodes_executed']]
        }
        
        # Calculate timing metrics
        if execution_trace['execution_times']:
            times = execution_trace['execution_times']
            metrics['average_node_time'] = sum(times.values()) / len(times)
            metrics['slowest_node'] = {
                'node': max(times, key=times.get),
                'time': max(times.values())
            }
            metrics['fastest_node'] = {
                'node': min(times, key=times.get),
                'time': min(times.values())
            }
        
        return metrics
    
    async def _get_partial_workflow_results(
        self, 
        thread_config: Dict, 
        execution_trace: Dict, 
        error: Exception
    ) -> Dict[str, Any]:
        """Get partial results when workflow fails"""
        try:
            current_state = self.workflow.get_state(config=thread_config)
            if current_state and current_state.values:
                partial_answer = current_state.values.get('answer', '') or current_state.values.get('partial_answer', '')
                
                return {
                    'answer': partial_answer,
                    'selected_reports': current_state.values.get('selected_reports', []),
                    'retrieved_data': current_state.values.get('retrieved_data', {}),
                    'context': current_state.values.get('context', []),
                    'workflow_execution_trace': execution_trace,
                    'workflow_metrics': self._calculate_workflow_metrics(execution_trace),
                    'success': False,
                    'error': str(error),
                    'partial_execution': True
                }
        except Exception as state_error:
            logger.debug(f"Could not retrieve partial state: {state_error}")
        
        return {
            'answer': f'Error: {str(error)}',
            'success': False,
            'error': str(error),
            'selected_reports': [],
            'retrieved_data': {},
            'context': [],
            'workflow_execution_trace': execution_trace,
            'partial_execution': True
        }
    
    def _evaluate_workflow_execution(self, workflow_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluate workflow-specific aspects like node execution, decision points, and flow.
        
        Args:
            workflow_result: Result from workflow execution
            
        Returns:
            Dictionary of workflow evaluation metrics
        """
        workflow_evaluations = {}
        
        execution_trace = workflow_result.get('workflow_execution_trace', {})
        workflow_metrics = workflow_result.get('workflow_metrics', {})
        
        # 1. Workflow Completeness Evaluation
        expected_nodes = [
            'choose_category', 'load_lawfirm_rules', 'choose_role_to_answer_query',
            'abbreviation_enhancement', 'choose_query_type'
        ]
        
        executed_nodes = [node['node_name'] for node in execution_trace.get('nodes_executed', [])]
        completeness_score = len([node for node in expected_nodes if node in executed_nodes]) / len(expected_nodes)
        
        workflow_evaluations['WorkflowCompletenessMetric'] = {
            'score': completeness_score,
            'reason': f"Executed {len(executed_nodes)} nodes, expected core nodes: {completeness_score:.1%} coverage",
            'success': completeness_score >= 0.8,
            'details': {
                'executed_nodes': executed_nodes,
                'expected_nodes': expected_nodes,
                'missing_nodes': [node for node in expected_nodes if node not in executed_nodes]
            }
        }
        
        # 2. Decision Point Evaluation
        decision_points = execution_trace.get('decision_points', {})
        decision_quality_score = 0.0
        decision_details = {}
        
        if decision_points:
            # Evaluate each decision point
            for node_name, decision in decision_points.items():
                decision_score = 1.0  # Default to good
                
                # Check if decision is reasonable
                if node_name == 'choose_category':
                    # Should choose LAW_KPI for legal queries
                    if decision.get('decision') == 'LAW_KPI':
                        decision_score = 1.0
                    else:
                        decision_score = 0.5  # Might be valid for some queries
                
                elif node_name == 'choose_query_type':
                    # Should make a clear decision
                    if decision.get('decision') in ['DATABASE', 'ANALYSIS']:
                        decision_score = 1.0
                    else:
                        decision_score = 0.3
                
                decision_details[node_name] = {
                    'decision': decision.get('decision', ''),
                    'reasoning': decision.get('reasoning', ''),
                    'score': decision_score
                }
            
            decision_quality_score = sum(d['score'] for d in decision_details.values()) / len(decision_details)
        
        workflow_evaluations['DecisionQualityMetric'] = {
            'score': decision_quality_score,
            'reason': f"Decision quality across {len(decision_points)} decision points: {decision_quality_score:.2f}",
            'success': decision_quality_score >= 0.7,
            'details': decision_details
        }
        
        # 3. Workflow Efficiency Evaluation
        total_time = workflow_metrics.get('total_execution_time', 0)
        node_count = workflow_metrics.get('total_nodes_executed', 1)
        
        # Efficiency based on time per node and total time
        time_efficiency = 1.0
        if total_time > 30:  # Very slow
            time_efficiency = 0.3
        elif total_time > 15:  # Slow
            time_efficiency = 0.6
        elif total_time > 5:  # Acceptable
            time_efficiency = 0.8
        else:  # Fast
            time_efficiency = 1.0
        
        workflow_evaluations['WorkflowEfficiencyMetric'] = {
            'score': time_efficiency,
            'reason': f"Total execution time: {total_time:.2f}s across {node_count} nodes",
            'success': time_efficiency >= 0.6,
            'details': {
                'total_time': total_time,
                'average_node_time': workflow_metrics.get('average_node_time', 0),
                'slowest_node': workflow_metrics.get('slowest_node'),
                'fastest_node': workflow_metrics.get('fastest_node')
            }
        }
        
        # 4. Error Handling Evaluation
        errors = execution_trace.get('errors', [])
        interruptions = execution_trace.get('interruptions', [])
        
        error_handling_score = 1.0
        if errors:
            error_handling_score = 0.2  # Errors significantly impact score
        elif interruptions:
            error_handling_score = 0.7  # Interruptions are less severe
        
        workflow_evaluations['ErrorHandlingMetric'] = {
            'score': error_handling_score,
            'reason': f"Errors: {len(errors)}, Interruptions: {len(interruptions)}",
            'success': error_handling_score >= 0.8,
            'details': {
                'errors': errors,
                'interruptions': interruptions,
                'error_count': len(errors),
                'interruption_count': len(interruptions)
            }
        }
        
        # 5. State Transition Evaluation
        state_transitions = execution_trace.get('state_transitions', [])
        transition_quality_score = 1.0
        
        if state_transitions:
            # Check for meaningful state changes
            meaningful_transitions = 0
            for transition in state_transitions:
                state_changes = transition.get('state_changes', {})
                if state_changes and any(value for value in state_changes.values() if value):
                    meaningful_transitions += 1
            
            transition_quality_score = meaningful_transitions / len(state_transitions) if state_transitions else 0
        
        workflow_evaluations['StateTransitionMetric'] = {
            'score': transition_quality_score,
            'reason': f"Meaningful state transitions: {meaningful_transitions}/{len(state_transitions)}",
            'success': transition_quality_score >= 0.7,
            'details': {
                'total_transitions': len(state_transitions),
                'meaningful_transitions': meaningful_transitions,
                'transition_quality': transition_quality_score
            }
        }
        
        return workflow_evaluations
    
    def _calculate_overall_score(self, evaluation_results: Dict[str, Any]) -> float:
        """Calculate overall score from individual metric scores"""
        if not evaluation_results:
            return 0.0
        
        # Weight different metrics based on importance
        weights = {
            'LegalAccuracyMetric': 0.3,
            'ReportSelectionMetric': 0.2,
            'DataRetrievalMetric': 0.2,
            'ResponseCompletenessMetric': 0.15,
            'ConversationFlowMetric': 0.1,
            'PerformanceMetric': 0.05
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
