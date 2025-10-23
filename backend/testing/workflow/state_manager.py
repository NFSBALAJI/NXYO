"""
State management utilities for workflow testing
"""

import uuid
import logging
from typing import Dict, Any

from ...streaming.state import State, QueryType

logger = logging.getLogger(__name__)

class StateManager:
    """
    Manages state initialization and validation for workflow testing
    """
    
    @staticmethod
    def initialize_complete_state(partial_state: State) -> State:
        """
        Initialize state with all required fields for proper workflow execution.
        
        Args:
            partial_state: Partial state from test input
            
        Returns:
            Complete state with all required fields
        """
        # Get existing values or set defaults
        complete_state_dict = {
            # Core fields from input
            'query': partial_state.get('query', ''),
            'thread_id': partial_state.get('thread_id', str(uuid.uuid4())),
            'user_id': partial_state.get('user_id', 'test_user'),
            'schema': partial_state.get('schema', 'test_schema'),
            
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
        for key, value in partial_state.items():
            if key in complete_state_dict:
                complete_state_dict[key] = value
        
        logger.debug(f"Initialized complete state with {len(complete_state_dict)} fields")
        
        return State(complete_state_dict)
    
    @staticmethod
    def validate_state(state: State) -> Dict[str, Any]:
        """
        Validate state completeness and correctness
        
        Args:
            state: State to validate
            
        Returns:
            Validation results
        """
        validation_results = {
            'is_valid': True,
            'missing_fields': [],
            'invalid_fields': [],
            'warnings': []
        }
        
        # Required fields
        required_fields = ['query', 'thread_id', 'user_id', 'schema']
        
        for field in required_fields:
            if field not in state or not state[field]:
                validation_results['missing_fields'].append(field)
                validation_results['is_valid'] = False
        
        # Validate field types
        field_types = {
            'query': str,
            'thread_id': str,
            'user_id': str,
            'schema': str,
            'tables': list,
            'columns': list,
            'selected_reports': list
        }
        
        for field, expected_type in field_types.items():
            if field in state and state[field] is not None:
                if not isinstance(state[field], expected_type):
                    validation_results['invalid_fields'].append({
                        'field': field,
                        'expected_type': expected_type.__name__,
                        'actual_type': type(state[field]).__name__
                    })
                    validation_results['is_valid'] = False
        
        # Warnings for empty query
        if state.get('query', '').strip() == '':
            validation_results['warnings'].append('Query is empty')
        
        return validation_results
    
    @staticmethod
    def create_test_state(
        query: str,
        user_id: str = "test_user",
        schema: str = "test_schema",
        **kwargs
    ) -> State:
        """
        Create a test state with minimal required fields
        
        Args:
            query: Test query
            user_id: Test user ID
            schema: Test schema
            **kwargs: Additional state fields
            
        Returns:
            Test state
        """
        state_dict = {
            'query': query,
            'thread_id': str(uuid.uuid4()),
            'user_id': user_id,
            'schema': schema
        }
        
        # Add any additional fields
        state_dict.update(kwargs)
        
        return State(state_dict)
