# Abbreviation Enhancement Node

## Overview

The `abbreviation_enhancement_node` is a new workflow node that enhances user queries by expanding abbreviations and acronyms from a law firm stakeholder perspective. It uses LLM knowledge to identify and expand legal, business, and industry-specific abbreviations commonly used in law firm contexts.

## Features

- **Law Firm Context**: Specifically designed for law firm stakeholders (CEO, CMO, COO)
- **Legal & Business Focus**: Expands abbreviations relevant to legal and business operations
- **Smart Detection**: Uses LLM to intelligently identify and expand abbreviations
- **Preserves Structure**: Maintains original query structure while making abbreviations explicit
- **Error Handling**: Graceful fallback to original query if enhancement fails

## Usage

### As a Workflow Node

```python
from backend.ai.workflow_nodes import abbreviation_enhancement_node

# In your workflow graph
state = {"query": "Show me ROI for Q1 and avg atty billable hrs"}
result = abbreviation_enhancement_node(state)

print(result["enhanced_query"])
# Output: "Show me Return on Investment for Quarter 1 and average attorney billable hours"
```

### As a Standalone Function

```python
from backend.ai.workflow_nodes import enhance_query_abbreviations

result = enhance_query_abbreviations("What's the KPI dashboard for corp law div?")

print(result["enhanced_query"])
# Output: "What's the Key Performance Indicator dashboard for corporate law division?"
```

## Return Values

The node returns a dictionary with the following keys:

- `enhanced_query`: The query with expanded abbreviations
- `abbreviations_expanded`: Boolean indicating if any expansions were made
- `original_query`: The original unmodified query
- `error`: Error message (only present if an error occurred)

## Common Abbreviations Handled

The node can expand various law firm and business abbreviations:

- **Business**: ROI → Return on Investment, KPI → Key Performance Indicator, P&L → Profit and Loss
- **Legal**: atty → attorney, corp → corporate, div → division, dept → department
- **Time**: Q1/Q2/Q3/Q4 → Quarter 1/2/3/4, hrs → hours, avg → average
- **And many more based on context**

## Integration with Existing Workflow

To integrate the abbreviation enhancement node into your existing workflow:

```python
# In workflow.py, add the node
from backend.ai.workflow_nodes import abbreviation_enhancement_node

workflow.add_node("abbreviation_enhancement", abbreviation_enhancement_node)

# Add it early in the pipeline, before terminology enhancement
workflow.add_edge("choose_category", "abbreviation_enhancement")
workflow.add_edge("abbreviation_enhancement", "enhance_query_with_terminology")
```

## Best Practices

1. **Early Pipeline Integration**: Use this node early in the workflow, before other query enhancement steps
2. **Preserve Original**: Always keep the original query available for fallback
3. **Log Changes**: Monitor the `abbreviations_expanded` flag to track enhancement effectiveness
4. **Error Handling**: The node gracefully handles errors and returns the original query

## Examples

### Business Metrics
- Input: `"Show me ROI and KPI for Q1"`
- Output: `"Show me Return on Investment and Key Performance Indicator for Quarter 1"`

### Legal Operations
- Input: `"avg atty billable hrs in corp law dept"`
- Output: `"average attorney billable hours in corporate law department"`

### Performance Analysis
- Input: `"P&L analysis for litigation div"`
- Output: `"Profit and Loss analysis for litigation division"`

## Error Handling

If the LLM service is unavailable or an error occurs, the node will:
1. Log the error
2. Return the original query unchanged
3. Set `abbreviations_expanded` to `False`
4. Include an `error` field with the error message

This ensures the workflow can continue even if abbreviation enhancement fails.