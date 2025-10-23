"""
Workflow evaluation module for assessing workflow execution quality
"""

import logging
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)

class WorkflowEvaluator:
    """
    Evaluates workflow execution quality and performance
    """
    
    def __init__(self):
        """Initialize workflow evaluator"""
        pass
    
    def evaluate_workflow_execution(self, workflow_result: Dict[str, Any]) -> Dict[str, Any]:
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
        workflow_evaluations['WorkflowCompletenessMetric'] = self._evaluate_completeness(
            execution_trace, workflow_metrics
        )
        
        # 2. Decision Point Evaluation
        workflow_evaluations['DecisionQualityMetric'] = self._evaluate_decision_quality(
            execution_trace
        )
        
        # 3. Workflow Efficiency Evaluation
        workflow_evaluations['WorkflowEfficiencyMetric'] = self._evaluate_efficiency(
            workflow_metrics
        )
        
        # 4. Error Handling Evaluation
        workflow_evaluations['ErrorHandlingMetric'] = self._evaluate_error_handling(
            execution_trace
        )
        
        # 5. State Transition Evaluation
        workflow_evaluations['StateTransitionMetric'] = self._evaluate_state_transitions(
            execution_trace
        )
        
        return workflow_evaluations
    
    def _evaluate_completeness(self, execution_trace: Dict, workflow_metrics: Dict) -> Dict[str, Any]:
        """Evaluate workflow completeness"""
        expected_nodes = [
            'choose_category', 'load_lawfirm_rules', 'choose_role_to_answer_query',
            'abbreviation_enhancement', 'choose_query_type'
        ]
        
        executed_nodes = [node['node_name'] for node in execution_trace.get('nodes_executed', [])]
        completeness_score = len([node for node in expected_nodes if node in executed_nodes]) / len(expected_nodes)
        
        return {
            'score': completeness_score,
            'reason': f"Executed {len(executed_nodes)} nodes, expected core nodes: {completeness_score:.1%} coverage",
            'success': completeness_score >= 0.8,
            'details': {
                'executed_nodes': executed_nodes,
                'expected_nodes': expected_nodes,
                'missing_nodes': [node for node in expected_nodes if node not in executed_nodes]
            }
        }
    
    def _evaluate_decision_quality(self, execution_trace: Dict) -> Dict[str, Any]:
        """Evaluate decision point quality"""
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
        
        return {
            'score': decision_quality_score,
            'reason': f"Decision quality across {len(decision_points)} decision points: {decision_quality_score:.2f}",
            'success': decision_quality_score >= 0.7,
            'details': decision_details
        }
    
    def _evaluate_efficiency(self, workflow_metrics: Dict) -> Dict[str, Any]:
        """Evaluate workflow efficiency"""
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
        
        return {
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
    
    def _evaluate_error_handling(self, execution_trace: Dict) -> Dict[str, Any]:
        """Evaluate error handling"""
        errors = execution_trace.get('errors', [])
        interruptions = execution_trace.get('interruptions', [])
        
        error_handling_score = 1.0
        if errors:
            error_handling_score = 0.2  # Errors significantly impact score
        elif interruptions:
            error_handling_score = 0.7  # Interruptions are less severe
        
        return {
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
    
    def _evaluate_state_transitions(self, execution_trace: Dict) -> Dict[str, Any]:
        """Evaluate state transition quality"""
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
        
        return {
            'score': transition_quality_score,
            'reason': f"Meaningful state transitions: {meaningful_transitions}/{len(state_transitions)}",
            'success': transition_quality_score >= 0.7,
            'details': {
                'total_transitions': len(state_transitions),
                'meaningful_transitions': meaningful_transitions,
                'transition_quality': transition_quality_score
            }
        }
