"""
Abbreviation Enhancement Node for LawKPI Queries

This module provides functionality to enhance user queries by expanding abbreviations
and acronyms from a law firm stakeholder perspective. The node uses LLM knowledge
to identify and expand legal, business, and industry-specific abbreviations that
are commonly used in law firm contexts.

The node analyzes the query and updates abbreviations to make them more explicit
and understandable for downstream processing and database operations.
"""

import logging
from typing import Dict, Any

from backend.streaming.state import State
from backend.ai.llm_model import GroqLLM
from langchain_core.prompts import PromptTemplate

# Configure logging
logger = logging.getLogger(__name__)

 

# Prompt template for abbreviation enhancement
ABBREVIATION_ENHANCEMENT_PROMPT = """You are an expert legal and business analyst working for a law firm. Your task is to identify and expand abbreviations, acronyms, and shortened terms in queries from a law firm stakeholder perspective.

CONTEXT:
- You are analyzing queries from law firm executives (CEO, CMO, COO)
- The queries relate to law firm operations, attorney performance, cases, matters, clients, and business metrics
- Focus on legal, business, and industry-specific abbreviations commonly used in law firms

INSTRUCTIONS:
1. First decide if the query contains abbreviations/acronyms/initialisms (e.g., all-caps tokens like "KPI", "ROI", "FTE"; symbols like "P&L"; alphanumeric quarter/fiscal tokens like "Q1", "FY24"; short forms like "dept", "div", "corp", "atty", "hrs", "avg").
2. If NONE are present, return the Original Query EXACTLY as-is. Do not rewrite, rephrase, change casing, punctuation, spacing, or add any text. Do NOT annotate normal words (e.g., attorney, matter, client, revenue, month, department, division).
3. If SOME are present, expand ONLY those terms to their full forms from a law firm business perspective.
4. After each expanded term, add a bracket with: the original abbreviation, then a concise law‑firm‑relevant definition or formula. Use the format "(ABBR - definition)".
5. Maintain the original query structure and wording; do not paraphrase unrelated parts.
6. Expand only business/legal abbreviations; do not annotate ordinary words.
7. If an abbreviation has multiple meanings, choose the most relevant one for a law firm context.

EXAMPLES:
- "Show me ROI for Q1" → "Show me Return on Investment (ROI - (Gain from Investment - Cost of Investment) / Cost of Investment) for Quarter 1 (Q1 - first quarter of the year)"
- "What's the avg atty billable hrs?" → "What's the average attorney (atty - legal professional) billable hours (hrs - hours)?"
- "KPI dashboard for corp law div" → "Key Performance Indicator (KPI - measurable metric indicating performance) dashboard for corporate (corp - corporate) law division (div - division)"
- "P&L for litigation dept" → "Profit and Loss (P&L - income minus expenses) for litigation department (dept - department)"
- "What is our revenue FTE per employee" → "What is our revenue Full-Time Equivalent (FTE - total hours worked by full-time employee / number of available hours per month) per employee"

NEGATIVE EXAMPLES (no abbreviations present → return unchanged):
- "List revenue by attorney last month" → "List revenue by attorney last month"
- "Show total clients by practice area" → "Show total clients by practice area"

Original Query: {query}

Enhanced Query (either return the original query unchanged OR expand abbreviations with brackets as specified):"""

def abbreviation_enhancement_node(state: State) -> Dict[str, Any]:
    """
    Node that enhances queries by expanding abbreviations from a law firm perspective.
    
    Args:
        state: The current state containing the query to enhance
        
    Returns:
        Dictionary containing the enhanced query with expanded abbreviations
    """
    try:
        logger.info("Starting abbreviation enhancement for query")
        
        # Get the original query from state
        original_query = state.get('query', '')
        
        if not original_query:
            logger.warning("No query found in state")
            return {"enhanced_query": original_query, "abbreviations_expanded": False}
        
        # Initialize LLM
        llm = GroqLLM().get_model()
        
        # Create prompt template
        prompt = PromptTemplate(
            template=ABBREVIATION_ENHANCEMENT_PROMPT,
            input_variables=["query"]
        )
        
        # Create chain and invoke
        chain = prompt | llm
        logger.info(f"Processing query for abbreviation enhancement: {original_query}")
        
        
        response = chain.invoke({"query": original_query})
        enhanced_query = response.content.strip()
        
        # Check if any enhancement was made
        abbreviations_expanded = enhanced_query.lower() != original_query.lower()
        
        logger.info(f"Abbreviation enhancement completed. Expansions made: {abbreviations_expanded}")
        
        if abbreviations_expanded:
            logger.info(f"Original: {original_query}")
            logger.info(f"Enhanced: {enhanced_query}")
        
        return {
            "enhanced_query": enhanced_query,
            "abbreviations_expanded": abbreviations_expanded,
            "original_query": original_query
        }
        
    except Exception as e:
        logger.error(f"Error in abbreviation enhancement node: {str(e)}")
        # Return original query if enhancement fails
        return {
            "enhanced_query": state.get('query', ''),
            "abbreviations_expanded": False,
            "original_query": state.get('query', ''),
            "error": str(e)
        }

def enhance_query_abbreviations(query: str) -> Dict[str, Any]:
    """
    Standalone function to enhance abbreviations in a query.
    
    Args:
        query: The query string to enhance
        
    Returns:
        Dictionary containing enhancement results
    """
    # Create a mock state for the node function
    mock_state = {"query": query}
    return abbreviation_enhancement_node(mock_state)