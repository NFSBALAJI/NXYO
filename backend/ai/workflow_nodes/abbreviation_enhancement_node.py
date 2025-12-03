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
