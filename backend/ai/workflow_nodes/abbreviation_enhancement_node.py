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

from backend.ai.Prompts import ABBREVIATION_ENHANCEMENT_PROMPT
from backend.streaming.state import State
from backend.ai.llm_model import GroqLLM
from langchain_core.prompts import PromptTemplate

# Configure logging
logger = logging.getLogger(__name__)

 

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