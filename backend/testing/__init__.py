"""
DeepEval Testing Module for Nyxo AI Agent

This module provides comprehensive testing capabilities for the Nyxo legal AI agent
using DeepEval framework. It includes:

- Custom evaluation metrics for legal domain
- Test case management and execution
- Performance benchmarking
- Integration testing for complete workflows

Refactored into focused modules:
- core: Main evaluator and test runner
- workflow: Workflow execution and evaluation
- metrics: Domain-specific evaluation metrics
- test_cases: Test case management
- benchmarks: Performance testing
"""

# Import from refactored modules
from .core import NyxoAgentEvaluator
from .test_cases import TestCaseManager
from .benchmarks import BenchmarkRunner

# Import workflow components
from .workflow import WorkflowExecutor, WorkflowEvaluator, StateManager

# Import metrics
from .metrics import (
    LegalAccuracyMetric,
    ReportSelectionMetric,
    DataRetrievalMetric,
    ResponseCompletenessMetric,
    ConversationFlowMetric,
    PerformanceMetric
)

__all__ = [
    # Core components
    'NyxoAgentEvaluator',
    'TestCaseManager', 
    'BenchmarkRunner',
    
    # Workflow components
    'WorkflowExecutor',
    'WorkflowEvaluator', 
    'StateManager',
    
    # Metrics
    'LegalAccuracyMetric',
    'ReportSelectionMetric',
    'DataRetrievalMetric',
    'ResponseCompletenessMetric',
    'ConversationFlowMetric',
    'PerformanceMetric'
]
