"""
AI Summary Generator Module

Uses LLM to generate contextual summaries based on report description,
selected filters, and report data. Generates different summaries based on
whether all data is available or only a sample.
"""

import json
import logging
from typing import Dict, Any, Optional, List
from backend.ai.llm_model import GroqLLM
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import HumanMessage

logger = logging.getLogger(__name__)

AI_SUMMARY_PROMPT_WITH_FILTERS = """You are a data analyst for a law firm. Your task is to generate a concise, actionable summary in markdown format for law firm stakeholders.

**Report Description:**
{report_description}

**Selected Filters:**
{selected_filters}

**Report Data (all rows):**
{report_data}

**Instructions:**
1. Analyze the report data and generate a summary in proper markdown format
2. Use markdown formatting: use **bold** for key metrics, bullet points for lists, and clear section headers with ##
3. Be concise and to the point - maximum 200 words
4. Focus on actionable insights for stakeholders (partners, practice managers, administrators)
5. Structure the summary as:
   - **Key Insights** (ONLY include if findings are significant, represent major trends, or are noteworthy anomalies - 1-3 bullet points maximum)
   - **Significance** (1-2 sentences explaining what this means - ONLY if insights are provided)
   - **Recommendations** (ONLY include if you can provide SPECIFIC, SIGNIFICANT, DATA-DRIVEN recommendations - NEVER include generic advice)

**Critical Guidelines - ONLY Include Insights If:**
- They represent **major trends** (consistent patterns that matter)
- They are **significant** (have meaningful business impact or deviate substantially from expectations)
- They are **noteworthy anomalies** (unusual patterns that warrant attention)
- They have **actionable implications** (can drive decision-making)

**Recommendations - STRICT CRITERIA (ONLY Include If):**
- Recommendation is **directly derived from specific data patterns** observed in the report
- Recommendation is **specific and actionable** (not vague or generic)
- Recommendation addresses a **significant issue, trend, or opportunity** identified in the data
- Recommendation has **clear business value** and is backed by concrete data evidence

**What to EXCLUDE (CRITICAL - Never Include):**
- Generic observations or obvious patterns
- Minor variations or fluctuations
- Insights that don't provide meaningful value
- Findings that are expected or typical
- **Generic recommendations** such as:
  - "Monitor performance regularly" 
  - "Review data periodically"
  - "Consider best practices"
  - "Ensure compliance"
  - "Focus on improvement"
  - "Analyze trends"
  - Any recommendation that could apply to any report or situation
- **Recommendations not directly supported by the data**
- **Vague or theoretical recommendations**
- If no significant insights exist, focus only on report purpose and general significance
- **If no specific, data-driven recommendations exist, OMIT the Recommendations section entirely**

**Important:**
- Use markdown formatting: **bold**, bullet points (-), headers (##)
- Be specific with numbers and metrics when highlighting trends/anomalies
- Focus on business impact and actionable insights
- Avoid verbose explanations or technical jargon
- Keep it brief - stakeholders need quick insights, not lengthy analysis
- **If no significant insights exist, omit the "Key Insights" section and focus on report purpose**

**Output Format:**
Use proper markdown formatting. Examples:

**If significant insights exist:**
## Key Insights
- [Only include major trends, significant findings, or noteworthy anomalies with numbers]
- [Only if another significant insight exists]

**Significance:** [What this means for the firm]

**Recommendation:** [ONLY include if you have a SPECIFIC, DATA-DRIVEN recommendation. Examples:
- "Focus collections efforts on [specific client/category] with [X%] outstanding balance representing [Y] dollars"
- "Address declining utilization in [specific practice area/attorney] showing [X%] drop over [time period]"
- "Investigate anomaly: [specific finding] showing [X] deviation from expected [Y]"

If no such specific recommendation exists, OMIT this section entirely]

**If no significant insights exist:**
## Report Analysis
[Focus on report purpose and general stakeholder value without specific insights or recommendations]
"""

AI_SUMMARY_PROMPT_WITHOUT_FILTERS = """You are a data analyst for a law firm. Your task is to generate a concise summary in markdown format based on report description and a sample of data.

**Report Description:**
{report_description}

**Report Data Sample (first 10 rows only - complete data is not available):**
{report_data_sample}

**Instructions:**
1. Generate a summary in proper markdown format
2. Use markdown formatting: use **bold** for emphasis, bullet points for lists, and clear section headers with ##
3. Be concise - maximum 150 words
4. Explain what this report shows and its significance for law firm stakeholders
5. Structure the summary as:
   - **Report Purpose** (what this report shows)
   - **Stakeholder Value** (why this matters for decision-making)
   - Note that insights are based on limited sample (first 10 rows)

**Critical Guidelines:**
- **DO NOT** extract specific insights from the limited sample data (only 10 rows)
- Focus on report purpose and general stakeholder value
- Explain what types of insights can be derived when full data with filters are available
- Avoid making conclusions about trends, anomalies, or specific findings from sample data

**Important:**
- Use markdown formatting: **bold**, bullet points (-), headers (##)
- Focus on why this report type is valuable for law firm stakeholders
- Keep it brief - stakeholders need quick understanding
- Avoid verbose explanations
- **Never include specific insights, trends, or anomalies from the 10-row sample**

**Output Format:**
Use proper markdown formatting. Example:
## Report Purpose
[What this report shows]

**Stakeholder Value:** [Why this matters]

*Note: Summary based on limited sample data (first 10 rows). Apply filters to see comprehensive insights.*
"""


def generate_ai_summary(
    report_description: str,
    report_data: List[Dict[str, Any]],
    selected_filters: Optional[Dict[str, Any]] = None,
    has_all_data: bool = False
) -> str:
    """
    Generate an AI summary based on report description, filters, and data.
    
    Args:
        report_description: Description of the report from dashboard_views_and_queries.json
        report_data: Report data (all rows if has_all_data=True, otherwise first 10 rows)
        selected_filters: Optional dictionary of applied filters
        has_all_data: Whether all report data is available (True) or only a sample (False)
        
    Returns:
        Generated summary text
    """
    try:
        # Get LLM model (using GPT-5 mini as specified in plan)
        llm = GroqLLM().get_gpt_5_mini_ai_model()
        
        if selected_filters and len(selected_filters) > 0 and has_all_data:
            # Use detailed summary prompt when filters are applied and all data is available
            filters_text = json.dumps(selected_filters, indent=2)
            data_text = json.dumps(report_data, indent=2)
            
            prompt = PromptTemplate(
                template=AI_SUMMARY_PROMPT_WITH_FILTERS,
                input_variables=["report_description", "selected_filters", "report_data"]
            )
            
            formatted_prompt = prompt.format(
                report_description=report_description or "No description available",
                selected_filters=filters_text,
                report_data=data_text
            )
        else:
            # Use general summary prompt when no filters or limited data
            data_sample = report_data[:10] if report_data else []
            data_sample_text = json.dumps(data_sample, indent=2) if data_sample else "No data available"
            
            prompt = PromptTemplate(
                template=AI_SUMMARY_PROMPT_WITHOUT_FILTERS,
                input_variables=["report_description", "report_data_sample"]
            )
            
            formatted_prompt = prompt.format(
                report_description=report_description or "No description available",
                report_data_sample=data_sample_text
            )
        
        # Generate summary
        message = HumanMessage(content=formatted_prompt)
        response = llm.invoke([message])
        
        # Handle different response types
        if isinstance(response.content, list):
            # If content is a list, extract text from each item
            summary_parts = []
            for item in response.content:
                if isinstance(item, dict):
                    # Extract text from dict if present
                    if 'text' in item:
                        summary_parts.append(str(item['text']))
                    else:
                        summary_parts.append(str(item))
                else:
                    summary_parts.append(str(item))
            summary = ' '.join(summary_parts).strip()
        elif isinstance(response.content, dict):
            # If content is a dict, extract text field
            if 'text' in response.content:
                summary = str(response.content['text']).strip()
            else:
                summary = str(response.content).strip()
        else:
            # If content is a string, use it directly
            summary = str(response.content).strip()
        
        logger.info(f"Generated AI summary ({len(summary)} characters)")
        return summary
        
    except Exception as e:
        logger.error(f"Error generating AI summary: {e}", exc_info=True)
        return "Unable to generate summary at this time. Please try again later."

