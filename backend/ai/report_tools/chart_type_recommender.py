"""
Chart Type Recommender Module

Uses LLM to recommend the best chart type based on report description,
selected filters, and report data structure.
"""

import json
import logging
from typing import Dict, Any, Optional, List
from backend.ai.llm_model import GroqLLM
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import HumanMessage

logger = logging.getLogger(__name__)

CHART_TYPE_PROMPT = """You are a data visualization expert. Your task is to recommend the best chart type for displaying report data.

**Available Chart Types:**
- bar: Best for comparing categories (e.g., practice areas, attorneys, months)
- line: Best for showing trends over time (e.g., monthly revenue, utilization rates over time)
- pie: Best for showing proportions/percentages of a whole (e.g., distribution of matters by practice area)
- doughnut: Similar to pie but better for showing multiple series
- scatter: Best for showing relationships between two numeric variables
- bubble: Best for showing relationships with size as third dimension
- polarArea: Best for showing cyclical data or proportions with multiple categories
- radar: Best for comparing multiple metrics across different categories

**Report Description:**
{report_description}

**Selected Filters (if any):**
{selected_filters}

**Report Data Sample (first few rows):**
{report_data_sample}

**Instructions:**
1. Analyze the report description to understand what data is being shown
2. Consider the selected filters to understand the data context
3. Look at the data structure (number of rows, column types, data relationships)
4. Recommend the BEST chart type that will most effectively visualize this data
5. Consider:
   - What relationships or comparisons are most important?
   - Is this time-series data?
   - Are we comparing categories or showing distributions?
   - What will make the insights clearest for a law firm stakeholder?

**Output Format:**
Respond with ONLY the chart type name (one of: bar, line, pie, doughnut, scatter, bubble, polarArea, radar)
No explanation, just the chart type name.
"""


def recommend_chart_type(
    report_description: str,
    report_data: List[Dict[str, Any]],
    selected_filters: Optional[Dict[str, Any]] = None
) -> str:
    """
    Recommend the best chart type for a report based on description, filters, and data.
    
    Args:
        report_description: Description of the report from dashboard_views_and_queries.json
        report_data: Sample of report data (first 10 rows typically)
        selected_filters: Optional dictionary of applied filters
        
    Returns:
        Recommended chart type (e.g., "bar", "line", "pie")
    """
    try:
        # Prepare data sample (limit to first 5 rows to save tokens)
        data_sample = report_data[:5] if report_data else []
        
        # Format filters for display
        filters_text = "None"
        if selected_filters and len(selected_filters) > 0:
            filters_text = json.dumps(selected_filters, indent=2)
        
        # Format data sample for display
        data_sample_text = json.dumps(data_sample, indent=2) if data_sample else "No data available"
        
        # Create prompt
        prompt = PromptTemplate(
            template=CHART_TYPE_PROMPT,
            input_variables=["report_description", "selected_filters", "report_data_sample"]
        )
        
        # Get LLM model (using GPT-5 mini as specified in plan)
        llm = GroqLLM().get_gpt_5_mini_ai_model()
        
        # Format prompt
        formatted_prompt = prompt.format(
            report_description=report_description or "No description available",
            selected_filters=filters_text,
            report_data_sample=data_sample_text
        )
        
        # Get recommendation
        message = HumanMessage(content=formatted_prompt)
        response = llm.invoke([message])
        
        # Handle both string and list responses
        if isinstance(response.content, list):
            # If content is a list, join the elements and take first valid result
            content_str = ' '.join(str(item) for item in response.content).strip()
        else:
            # If content is a string, use it directly
            content_str = str(response.content).strip()
        
        # Extract chart type from response
        chart_type = content_str.lower()
        
        # Validate chart type
        valid_types = ["bar", "line", "pie", "doughnut", "scatter", "bubble", "polararea", "radar"]
        if chart_type not in valid_types:
            logger.warning(f"Invalid chart type '{chart_type}' returned, defaulting to 'bar'")
            chart_type = "bar"
        
        logger.info(f"Chart type recommendation: {chart_type}")
        return chart_type
        
    except Exception as e:
        logger.error(f"Error recommending chart type: {e}", exc_info=True)
        # Default to bar chart on error
        return "bar"

