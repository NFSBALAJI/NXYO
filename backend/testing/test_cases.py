"""
Test case management for Nyxo AI Agent evaluation.

This module handles:
- Loading and managing test cases
- Test suite organization
- Test data validation
- Custom test case creation
"""

import json
import logging
from typing import Dict, List, Optional, Any
from pathlib import Path
import yaml

logger = logging.getLogger(__name__)

class TestCaseManager:
    """
    Manages test cases and test suites for AI agent evaluation.
    """
    
    def __init__(self, test_data_dir: Optional[str] = None):
        """
        Initialize test case manager.
        
        Args:
            test_data_dir: Directory containing test data files
        """
        if test_data_dir:
            self.test_data_dir = Path(test_data_dir)
        else:
            # Default to test_data directory in the testing module
            self.test_data_dir = Path(__file__).parent / "test_data"
        
        self.test_data_dir.mkdir(exist_ok=True)
        self._ensure_default_test_files()
    
    def _ensure_default_test_files(self):
        """Create default test files if they don't exist"""
        default_files = [
            "legal_queries.json",
            "report_selection.json", 
            "performance_benchmarks.json",
            "conversation_flow.json"
        ]
        
        for filename in default_files:
            filepath = self.test_data_dir / filename
            if not filepath.exists():
                self._create_default_test_file(filepath)
    
    def _create_default_test_file(self, filepath: Path):
        """Create a default test file with sample data"""
        filename = filepath.name
        
        if filename == "legal_queries.json":
            default_data = {
                "test_suite": "legal_queries",
                "description": "Test cases for legal domain queries",
                "test_cases": [
                    {
                        "id": "legal_001",
                        "query": "What is the billable utilization rate for our corporate law practice area this year?",
                        "expected_reports": ["firm_performance_report", "utilization_report"],
                        "expected_data": {
                            "expected_fields": ["utilization_rate", "billable_hours", "practice_area"],
                            "expected_data_types": ["percentage", "hours"],
                            "expected_categories": ["Corporate Law"]
                        },
                        "difficulty": "medium",
                        "tags": ["utilization", "practice_area", "billing"]
                    },
                    {
                        "id": "legal_002", 
                        "query": "Show me the top 5 attorneys by billable hours last month",
                        "expected_reports": ["attorney_performance_report"],
                        "expected_data": {
                            "expected_fields": ["attorney_name", "billable_hours", "ranking"],
                            "expected_data_types": ["hours"],
                            "expected_answer": "List of top 5 attorneys with their billable hours"
                        },
                        "difficulty": "easy",
                        "tags": ["attorney_performance", "ranking", "monthly"]
                    }
                ]
            }
        
        elif filename == "report_selection.json":
            default_data = {
                "test_suite": "report_selection",
                "description": "Test cases for report selection accuracy",
                "test_cases": [
                    {
                        "id": "report_001",
                        "query": "What are our flat fee matter revenues this quarter?",
                        "expected_reports": ["flat_fee_report"],
                        "expected_data": {
                            "expected_fields": ["revenue", "matter_count", "quarter"],
                            "expected_data_types": ["currency"]
                        },
                        "difficulty": "easy",
                        "tags": ["flat_fee", "revenue", "quarterly"]
                    },
                    {
                        "id": "report_002",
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
            }
        
        elif filename == "performance_benchmarks.json":
            default_data = {
                "test_suite": "performance_benchmarks",
                "description": "Performance benchmark test cases",
                "test_cases": [
                    {
                        "id": "perf_001",
                        "query": "Quick query: What's our total revenue this month?",
                        "expected_response_time": 5.0,
                        "expected_reports": ["revenue_report"],
                        "difficulty": "easy",
                        "tags": ["performance", "quick_query"]
                    },
                    {
                        "id": "perf_002",
                        "query": "Generate a comprehensive analysis of our firm's financial performance including utilization rates, realization rates, revenue by practice area, and attorney productivity metrics for the past 12 months with month-over-month comparisons",
                        "expected_response_time": 25.0,
                        "expected_reports": ["firm_performance_report", "attorney_performance_report", "revenue_report"],
                        "difficulty": "hard",
                        "tags": ["performance", "complex_query", "comprehensive"]
                    }
                ]
            }
        
        elif filename == "conversation_flow.json":
            default_data = {
                "test_suite": "conversation_flow",
                "description": "Test cases for conversation flow and context handling",
                "test_cases": [
                    {
                        "id": "conv_001",
                        "query": "What's our revenue?",
                        "expected_clarification": True,
                        "expected_clarification_topics": ["time_period", "practice_area", "revenue_type"],
                        "difficulty": "medium",
                        "tags": ["clarification", "vague_query"]
                    },
                    {
                        "id": "conv_002",
                        "query": "Show me detailed billing analysis for our personal injury cases in Q3 2024",
                        "expected_clarification": False,
                        "expected_reports": ["billing_report"],
                        "expected_data": {
                            "expected_fields": ["billing_amount", "practice_area", "quarter"],
                            "expected_categories": ["Personal Injury"]
                        },
                        "difficulty": "medium",
                        "tags": ["specific_query", "practice_area", "quarterly"]
                    }
                ]
            }
        
        else:
            default_data = {
                "test_suite": filename.replace('.json', ''),
                "description": f"Default test suite for {filename}",
                "test_cases": []
            }
        
        with open(filepath, 'w') as f:
            json.dump(default_data, f, indent=2)
        
        logger.info(f"Created default test file: {filepath}")
    
    def load_test_suite(self, suite_name: str) -> List[Dict[str, Any]]:
        """
        Load test cases from a test suite file.
        
        Args:
            suite_name: Name of the test suite to load
            
        Returns:
            List of test case dictionaries
        """
        # Try different file extensions
        possible_files = [
            f"{suite_name}.json",
            f"{suite_name}.yaml",
            f"{suite_name}.yml"
        ]
        
        for filename in possible_files:
            filepath = self.test_data_dir / filename
            if filepath.exists():
                return self._load_test_file(filepath)
        
        logger.warning(f"Test suite not found: {suite_name}")
        return []
    
    def _load_test_file(self, filepath: Path) -> List[Dict[str, Any]]:
        """Load test cases from a file"""
        try:
            with open(filepath, 'r') as f:
                if filepath.suffix.lower() == '.json':
                    data = json.load(f)
                elif filepath.suffix.lower() in ['.yaml', '.yml']:
                    data = yaml.safe_load(f)
                else:
                    logger.error(f"Unsupported file format: {filepath}")
                    return []
            
            # Validate and extract test cases
            if isinstance(data, dict) and 'test_cases' in data:
                test_cases = data['test_cases']
            elif isinstance(data, list):
                test_cases = data
            else:
                logger.error(f"Invalid test file format: {filepath}")
                return []
            
            # Validate each test case
            validated_cases = []
            for case in test_cases:
                if self._validate_test_case(case):
                    validated_cases.append(case)
                else:
                    logger.warning(f"Invalid test case skipped: {case.get('id', 'unknown')}")
            
            logger.info(f"Loaded {len(validated_cases)} test cases from {filepath}")
            return validated_cases
            
        except Exception as e:
            logger.error(f"Error loading test file {filepath}: {e}")
            return []
    
    def _validate_test_case(self, test_case: Dict[str, Any]) -> bool:
        """Validate a test case structure"""
        required_fields = ['query']
        
        for field in required_fields:
            if field not in test_case:
                logger.error(f"Test case missing required field: {field}")
                return False
        
        # Validate query is not empty
        if not test_case['query'].strip():
            logger.error("Test case has empty query")
            return False
        
        return True
    
    def create_test_case(
        self,
        query: str,
        expected_reports: Optional[List[str]] = None,
        expected_data: Optional[Dict[str, Any]] = None,
        expected_response_time: Optional[float] = None,
        difficulty: str = "medium",
        tags: Optional[List[str]] = None,
        test_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a new test case.
        
        Args:
            query: The query to test
            expected_reports: List of expected report names
            expected_data: Expected data structure
            expected_response_time: Expected response time in seconds
            difficulty: Difficulty level (easy, medium, hard)
            tags: List of tags for categorization
            test_id: Optional test ID (auto-generated if not provided)
            
        Returns:
            Test case dictionary
        """
        import uuid
        
        if test_id is None:
            test_id = f"test_{uuid.uuid4().hex[:8]}"
        
        test_case = {
            "id": test_id,
            "query": query,
            "difficulty": difficulty,
            "tags": tags or [],
            "created_at": str(datetime.now())
        }
        
        if expected_reports:
            test_case["expected_reports"] = expected_reports
        
        if expected_data:
            test_case["expected_data"] = expected_data
        
        if expected_response_time:
            test_case["expected_response_time"] = expected_response_time
        
        return test_case
    
    def save_test_case(self, test_case: Dict[str, Any], suite_name: str):
        """
        Save a test case to a test suite file.
        
        Args:
            test_case: Test case dictionary
            suite_name: Name of the test suite
        """
        filepath = self.test_data_dir / f"{suite_name}.json"
        
        # Load existing data or create new
        if filepath.exists():
            with open(filepath, 'r') as f:
                data = json.load(f)
        else:
            data = {
                "test_suite": suite_name,
                "description": f"Test suite: {suite_name}",
                "test_cases": []
            }
        
        # Add or update test case
        existing_case_index = None
        for i, case in enumerate(data['test_cases']):
            if case.get('id') == test_case.get('id'):
                existing_case_index = i
                break
        
        if existing_case_index is not None:
            data['test_cases'][existing_case_index] = test_case
            logger.info(f"Updated test case: {test_case.get('id')}")
        else:
            data['test_cases'].append(test_case)
            logger.info(f"Added new test case: {test_case.get('id')}")
        
        # Save back to file
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
    
    def get_test_suites(self) -> List[str]:
        """Get list of available test suites"""
        suites = []
        
        for filepath in self.test_data_dir.glob("*.json"):
            suites.append(filepath.stem)
        
        for filepath in self.test_data_dir.glob("*.yaml"):
            suites.append(filepath.stem)
        
        for filepath in self.test_data_dir.glob("*.yml"):
            suites.append(filepath.stem)
        
        return sorted(list(set(suites)))
    
    def get_test_case_by_id(self, test_id: str, suite_name: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Get a specific test case by ID.
        
        Args:
            test_id: ID of the test case
            suite_name: Optional suite name to search in (searches all if not provided)
            
        Returns:
            Test case dictionary or None if not found
        """
        if suite_name:
            suites_to_search = [suite_name]
        else:
            suites_to_search = self.get_test_suites()
        
        for suite in suites_to_search:
            test_cases = self.load_test_suite(suite)
            for case in test_cases:
                if case.get('id') == test_id:
                    return case
        
        return None
    
    def filter_test_cases(
        self,
        suite_name: str,
        difficulty: Optional[str] = None,
        tags: Optional[List[str]] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Filter test cases based on criteria.
        
        Args:
            suite_name: Name of the test suite
            difficulty: Filter by difficulty level
            tags: Filter by tags (any matching tag)
            limit: Maximum number of test cases to return
            
        Returns:
            Filtered list of test cases
        """
        test_cases = self.load_test_suite(suite_name)
        filtered_cases = []
        
        for case in test_cases:
            # Filter by difficulty
            if difficulty and case.get('difficulty') != difficulty:
                continue
            
            # Filter by tags
            if tags:
                case_tags = case.get('tags', [])
                if not any(tag in case_tags for tag in tags):
                    continue
            
            filtered_cases.append(case)
            
            # Apply limit
            if limit and len(filtered_cases) >= limit:
                break
        
        return filtered_cases
    
    def export_test_suite(self, suite_name: str, output_path: str, format: str = 'json'):
        """
        Export a test suite to a file.
        
        Args:
            suite_name: Name of the test suite to export
            output_path: Path to save the exported file
            format: Export format ('json' or 'yaml')
        """
        test_cases = self.load_test_suite(suite_name)
        
        export_data = {
            "test_suite": suite_name,
            "exported_at": str(datetime.now()),
            "test_cases": test_cases
        }
        
        output_path = Path(output_path)
        
        if format.lower() == 'json':
            with open(output_path, 'w') as f:
                json.dump(export_data, f, indent=2)
        elif format.lower() in ['yaml', 'yml']:
            with open(output_path, 'w') as f:
                yaml.dump(export_data, f, default_flow_style=False, indent=2)
        else:
            raise ValueError(f"Unsupported export format: {format}")
        
        logger.info(f"Exported test suite '{suite_name}' to {output_path}")
    
    def import_test_suite(self, file_path: str, suite_name: Optional[str] = None):
        """
        Import a test suite from a file.
        
        Args:
            file_path: Path to the file to import
            suite_name: Optional name for the imported suite (uses filename if not provided)
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Import file not found: {file_path}")
        
        if suite_name is None:
            suite_name = file_path.stem
        
        # Load the import file
        test_cases = self._load_test_file(file_path)
        
        if not test_cases:
            raise ValueError(f"No valid test cases found in {file_path}")
        
        # Save to our test data directory
        target_path = self.test_data_dir / f"{suite_name}.json"
        
        import_data = {
            "test_suite": suite_name,
            "description": f"Imported from {file_path}",
            "imported_at": str(datetime.now()),
            "test_cases": test_cases
        }
        
        with open(target_path, 'w') as f:
            json.dump(import_data, f, indent=2)
        
        logger.info(f"Imported {len(test_cases)} test cases to suite '{suite_name}'")

# Import datetime for timestamps
from datetime import datetime
