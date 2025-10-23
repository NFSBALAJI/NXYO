"""
Workflow execution module for comprehensive LangGraph workflow testing
"""

import asyncio
import logging
import uuid
from typing import Dict, List, Optional, Any
from datetime import datetime

from ...streaming.state import State
from ...ai.workflow import get_workflow
from ...database.unified_sqlite_checkpointer import UnifiedSQLiteCheckpointer

logger = logging.getLogger(__name__)

class WorkflowExecutor:
    """
    Executes LangGraph workflows with comprehensive tracking and monitoring
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize workflow executor
        
        Args:
            config: Optional configuration dictionary
        """
        self.config = config or {}
        self.workflow = None
        self.checkpointer = None
        self._setup_workflow_components()
    
    def _setup_workflow_components(self):
        """Setup workflow components for execution"""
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
    
    async def execute_workflow(self, state: State) -> Dict[str, Any]:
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
            execution_trace = self._initialize_execution_trace()
            
            # Initialize state with all required fields
            initialized_state = self._initialize_complete_state(state)
            
            try:
                # Stream the workflow execution to capture node-by-node details
                final_state = await self._stream_workflow_execution(
                    initialized_state, thread_config, execution_trace
                )
                
                # Extract comprehensive results from final state
                results = self._extract_comprehensive_results(
                    final_state, execution_trace, thread_config
                )
                
                logger.info(f"Workflow completed with {len(execution_trace['nodes_executed'])} nodes executed")
                
                return results
                
            except Exception as workflow_error:
                logger.error(f"Workflow execution failed: {workflow_error}")
                
                # Capture error in trace
                execution_trace['errors'].append({
                    'timestamp': datetime.now().isoformat(),
                    'error': str(workflow_error),
                    'node': execution_trace.get('current_node')
                })
                
                # Try to get partial results
                partial_results = await self._get_partial_workflow_results(
                    thread_config, execution_trace, workflow_error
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
                'workflow_execution_trace': {}
            }
    
    def _initialize_execution_trace(self) -> Dict[str, Any]:
        """Initialize execution trace structure"""
        return {
            'nodes_executed': [],
            'state_transitions': [],
            'decision_points': {},
            'execution_times': {},
            'errors': [],
            'interruptions': [],
            'current_node': None
        }
    
    def _initialize_complete_state(self, state: State) -> State:
        """
        Initialize state with all required fields for proper workflow execution.
        
        Args:
            state: Partial state from test input
            
        Returns:
            Complete state with all required fields
        """
        from ...streaming.state import QueryType
        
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
    
    async def _stream_workflow_execution(
        self, 
        initialized_state: State, 
        thread_config: Dict, 
        execution_trace: Dict
    ) -> Dict[str, Any]:
        """Stream workflow execution and capture details"""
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
                            execution_trace['execution_times'][current_node] = execution_time
                        
                        # Start new node timing
                        current_node = node_name
                        execution_trace['current_node'] = current_node
                        node_start_time = chunk_time
                        
                        logger.debug(f"Executing workflow node: {node_name}")
                        execution_trace['nodes_executed'].append({
                            'node_name': node_name,
                            'timestamp': chunk_time.isoformat(),
                            'order': len(execution_trace['nodes_executed']) + 1
                        })
                    
                    # Capture state transition
                    node_state = chunk.get(node_name, {})
                    if node_state:
                        state_transition = self._capture_state_transition(
                            node_name, node_state, chunk_time
                        )
                        execution_trace['state_transitions'].append(state_transition)
                        
                        # Capture decision points for specific nodes
                        if node_name in ['choose_category', 'choose_role_to_answer_query', 'choose_query_type']:
                            decision = self._extract_decision_point(node_name, node_state)
                            if decision:
                                execution_trace['decision_points'][node_name] = decision
                
                # Check for interruptions
                if '__interrupt__' in chunk:
                    interruption = {
                        'timestamp': chunk_time.isoformat(),
                        'type': 'workflow_interrupt',
                        'details': chunk['__interrupt__']
                    }
                    execution_trace['interruptions'].append(interruption)
                    logger.info(f"Workflow interruption detected: {interruption}")
                
                # Update final state
                final_state = chunk
        
        # Finish timing for last node
        if current_node and node_start_time:
            execution_time = (datetime.now() - node_start_time).total_seconds()
            execution_trace['execution_times'][current_node] = execution_time
        
        # If streaming didn't work, fall back to invoke
        if final_state is None:
            logger.warning("Streaming failed, falling back to invoke")
            final_state = self.workflow.invoke(initialized_state, config=thread_config)
        
        return final_state
    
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
