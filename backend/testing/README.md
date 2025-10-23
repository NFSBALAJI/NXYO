# Nyxo AI Agent Testing Framework

A comprehensive testing framework for the Nyxo legal AI agent using DeepEval. This framework provides end-to-end testing of the complete LangGraph workflow with domain-specific evaluation metrics.

## 🎯 Overview

This testing framework evaluates your AI agent across multiple dimensions:

- **Legal Accuracy**: Correct legal terminology and data interpretation
- **Report Selection**: Accuracy in choosing appropriate reports
- **Data Retrieval**: Correctness and completeness of data fetching
- **Response Quality**: Completeness and professionalism of responses
- **Conversation Flow**: Context handling and relevance
- **Performance**: Response time and efficiency metrics

## 🚀 Quick Start

### 1. Installation

The framework is already integrated into your project. Ensure you have the dependencies:

```bash
cd /path/to/nyxo-backend
pip install -r requirements.txt
```

### 2. Basic Usage

#### Evaluate a Single Query
```python
from backend.testing import NyxoAgentEvaluator

# Initialize evaluator
evaluator = NyxoAgentEvaluator()

# Evaluate a query
result = await evaluator.evaluate_single_query(
    query="What is our billable utilization rate this year?",
    expected_reports=["firm_performance_report"],
    expected_data={
        "expected_fields": ["utilization_rate", "billable_hours"],
        "expected_data_types": ["percentage", "hours"]
    }
)

print(f"Score: {result['overall_score']:.2f}")
print(f"Success: {result['success']}")
```

#### Run a Test Suite
```python
# Run predefined test suite
result = await evaluator.evaluate_test_suite("legal_queries")

print(f"Success Rate: {result['success_rate']:.1%}")
print(f"Average Score: {result['overall_score']:.2f}")
```

### 3. Command Line Interface

Use the CLI for quick testing:

```bash
# Evaluate a single query
python -m backend.testing.cli evaluate-query "What is our revenue this year?" \
    --expected-reports "revenue_report" \
    --output results.json

# Run a test suite
python -m backend.testing.cli run-suite legal_queries

# Run performance benchmark
python -m backend.testing.cli benchmark --iterations 5 --concurrent 3

# List available test suites
python -m backend.testing.cli list-suites
```

## 📊 Evaluation Metrics

### Legal Accuracy Metric
Evaluates legal terminology usage, data accuracy, and compliance:
- **Legal terminology**: Correct usage of legal terms
- **Data accuracy**: Numerical and categorical data correctness
- **Compliance**: Professional tone and proper disclaimers

### Report Selection Metric
Measures accuracy in selecting appropriate reports:
- **Precision**: Percentage of selected reports that are correct
- **Recall**: Percentage of expected reports that were selected
- **F1 Score**: Harmonic mean of precision and recall

### Data Retrieval Metric
Assesses data fetching quality:
- **Data presence**: Actual data vs generic responses
- **Format quality**: Proper tables, headings, and structure
- **Completeness**: All expected data elements present

### Response Completeness Metric
Evaluates response thoroughness:
- **Required sections**: Executive summary, insights, analysis, recommendations
- **Detail level**: Sufficient depth and specific examples
- **Actionable insights**: Practical recommendations provided

### Conversation Flow Metric
Measures conversation quality:
- **Relevance**: Response addresses the query
- **Coherence**: Logical structure and flow
- **Professional tone**: Appropriate business language

### Performance Metric
Tracks efficiency metrics:
- **Response time**: Speed of execution
- **Content efficiency**: Quality per response time
- **Resource usage**: System resource consumption

## 🧪 Test Case Management

### Creating Test Cases

```python
from backend.testing import TestCaseManager

manager = TestCaseManager()

# Create a test case
test_case = manager.create_test_case(
    query="Show me top attorneys by billable hours",
    expected_reports=["attorney_performance_report"],
    expected_data={
        "expected_fields": ["attorney_name", "billable_hours"],
        "expected_data_types": ["hours"]
    },
    difficulty="medium",
    tags=["attorney_performance", "ranking"]
)

# Save to test suite
manager.save_test_case(test_case, "attorney_tests")
```

### Test Suite Structure

Test suites are stored as JSON files in `backend/testing/test_data/`:

```json
{
  "test_suite": "legal_queries",
  "description": "Test cases for legal domain queries",
  "test_cases": [
    {
      "id": "legal_001",
      "query": "What is the billable utilization rate?",
      "expected_reports": ["firm_performance_report"],
      "expected_data": {
        "expected_fields": ["utilization_rate", "billable_hours"],
        "expected_data_types": ["percentage", "hours"]
      },
      "difficulty": "medium",
      "tags": ["utilization", "performance"]
    }
  ]
}
```

## ⚡ Performance Testing

### Benchmarking

```python
from backend.testing import BenchmarkRunner

benchmark_runner = BenchmarkRunner()

# Run performance benchmark
result = await benchmark_runner.run_performance_benchmark(
    test_suite="performance_benchmarks",
    iterations=5,
    concurrent_requests=3
)
```

### Load Testing

```python
# Test with increasing concurrent users
result = await benchmark_runner.run_load_test(
    query="What is our revenue?",
    concurrent_users=[1, 5, 10, 20],
    duration_seconds=60,
    ramp_up_seconds=10
)
```

## 📈 Results Analysis

### Export Results

```python
# Export as JSON
evaluator.export_results("results.json", format="json")

# Export as CSV
evaluator.export_results("results.csv", format="csv")
```

### Summary Reports

```python
# Get overall summary
summary = evaluator.get_summary_report()
print(f"Success Rate: {summary['success_rate']:.1%}")
print(f"Average Score: {summary['average_overall_score']:.2f}")
```

### Trend Analysis

```python
# Analyze performance trends
trends = benchmark_runner.get_performance_trends(days=30)
print(f"Performance trend: {trends['summary']}")
```

## 🔧 Configuration

### Custom Configuration

```python
config = {
    'test_db_path': '/path/to/test.db',  # Custom test database
    'timeout': 30,  # Query timeout in seconds
    'max_retries': 3,  # Maximum retry attempts
}

evaluator = NyxoAgentEvaluator(config=config)
```

### Environment Variables

Set these environment variables for testing:

```bash
export NYXO_TEST_DB_PATH="/path/to/test.db"
export NYXO_TEST_TIMEOUT="30"
export NYXO_LOG_LEVEL="INFO"
```

## 📝 Example Scenarios

### Legal Query Testing

```python
# Test legal terminology understanding
await evaluator.evaluate_single_query(
    query="What's our realization rate for personal injury cases?",
    expected_reports=["firm_performance_report"],
    expected_data={
        "expected_fields": ["realization_rate", "practice_area"],
        "expected_categories": ["Personal Injury"]
    }
)
```

### Financial Analysis Testing

```python
# Test financial data retrieval
await evaluator.evaluate_single_query(
    query="Show me revenue breakdown by practice area this quarter",
    expected_reports=["revenue_report", "practice_area_report"],
    expected_data={
        "expected_fields": ["revenue", "practice_area", "quarter"],
        "expected_data_types": ["currency"]
    }
)
```

### Performance Monitoring

```python
# Test complex analytical queries
await evaluator.evaluate_single_query(
    query="Generate comprehensive firm performance analysis with utilization, realization, and revenue metrics",
    expected_reports=["firm_performance_report", "revenue_report"],
    expected_data={
        "expected_fields": ["utilization_rate", "realization_rate", "revenue"],
        "expected_data_types": ["percentage", "currency"]
    }
)
```

## 🛠️ Advanced Usage

### Custom Metrics

Create domain-specific metrics:

```python
from deepeval.metrics import BaseMetric

class CustomLegalMetric(BaseMetric):
    def measure(self, test_case):
        # Custom evaluation logic
        return score
```

### Workflow Integration

The framework integrates with the complete LangGraph workflow:

```python
# The evaluator automatically uses the complete workflow
# including all nodes: category selection, role determination,
# report selection, data retrieval, and response generation
```

### Continuous Integration

Integrate with CI/CD pipelines:

```bash
# In your CI script
python -m backend.testing.cli run-suite regression_tests --output ci_results.json

# Check results
if [ $? -eq 0 ]; then
    echo "All tests passed"
else
    echo "Tests failed"
    exit 1
fi
```

## 📚 API Reference

### NyxoAgentEvaluator

Main evaluation class:

- `evaluate_single_query(query, expected_data, expected_reports)`: Evaluate one query
- `evaluate_test_suite(suite_name)`: Run complete test suite
- `benchmark_performance(queries, iterations)`: Performance benchmarking
- `export_results(filepath, format)`: Export results to file
- `get_summary_report()`: Get evaluation summary

### TestCaseManager

Test case management:

- `create_test_case(query, expected_data, ...)`: Create new test case
- `save_test_case(test_case, suite_name)`: Save test case to suite
- `load_test_suite(suite_name)`: Load test suite
- `get_test_suites()`: List available suites

### BenchmarkRunner

Performance testing:

- `run_performance_benchmark(test_suite, iterations, concurrent)`: Run benchmark
- `run_load_test(query, concurrent_users, duration)`: Load testing
- `compare_benchmarks(benchmark_ids)`: Compare benchmark results
- `get_performance_trends(days)`: Analyze performance trends

## 🤝 Contributing

To add new test cases or metrics:

1. Create test cases using `TestCaseManager`
2. Add custom metrics by extending `BaseMetric`
3. Update test suites in `backend/testing/test_data/`
4. Run comprehensive tests before committing

## 📄 License

This testing framework is part of the Nyxo project and follows the same licensing terms.

---

For more examples and detailed usage, see `backend/testing/examples.py`.
