"""
Terminology Enhancement Node for LawKPI Queries

This module provides functionality to enhance user queries with relevant business terminology
context from the business terms mapping. It includes term detection, confidence scoring,
and query enhancement capabilities with LLM-powered vague term identification.

The module uses LangChain's InMemoryVectorStore for semantic search, providing
efficient similarity matching for user queries with business terminology.
"""

import json
import re
import logging
from pathlib import Path
from typing import List, Dict, Tuple, Optional

from backend.streaming.state import State
from backend.ai.llm_model import GroqLLM
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS

# Configure logging
logger = logging.getLogger(__name__)

class VectorTerminologyEnhancer:
    """
    Enhanced terminology enhancer using LangChain's InMemoryVectorStore
    for semantic search of business terminology.
    """
    
    def __init__(self, confidence_threshold: float = 0.3):
        """
        Initialize the vector terminology enhancer with InMemoryVectorStore.
        
        Args:
            confidence_threshold: Minimum confidence score for term inclusion (0.0 to 1.0)
        """
        self.confidence_threshold = confidence_threshold
        self.terminology_data = []
        self.non_common_terms = []
        self.common_terms = []
        self.llm_manager = None
        self.vector_store = None  # Main vector store (all terms)
        self.non_common_vector_store = None  # Non-common terms only
        self.common_vector_store = None  # Common terms only
        
        self._initialize_llm_manager()
        self._initialize_llm()
        self._load_terminology_data()
    

    
    def _create_vector_store_for_terms(self, terms: List[Dict], store_name: str):
        """Helper method to create a vector store from a list of terms."""
        if not terms:
            logger.warning(f"No terms provided for {store_name} vector store")
            return None
            
        # Extract text strings and metadata
        text_strings = []
        metadatas = []
        for i, term in enumerate(terms):
            if isinstance(term, dict):
                text_content = term.get('term', '')
                if text_content.strip():
                    text_strings.append(text_content)
                    metadatas.append({
                        'term': term.get('term', ''),
                        'meaning': term.get('meaning', ''),
                        'technical_details': term.get('technical_details', ''),
                        'context': term.get('context', 'unknown'),
                        'original_index': i
                    })
        
        if not text_strings:
            logger.warning(f"No valid text strings found for {store_name} vector store")
            return None
            
        try:
            embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
            vector_store = FAISS.from_texts(
                texts=text_strings,
                embedding=embeddings,
                metadatas=metadatas
            )
            logger.info(f"Created {store_name} vector store with {len(text_strings)} terms")
            return vector_store
        except Exception as e:
            logger.error(f"Failed to create {store_name} vector store: {str(e)}")
            return None

    
    def _initialize_llm_manager(self):
        """Initialize LLM manager for embeddings and LLM operations."""
        logger.info("Initializing LLM manager...")
        try:
            self.llm_manager = GroqLLM()
            logger.info("LLM manager initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize LLM manager: {str(e)}")
            logger.error(f"LLM manager error type: {type(e).__name__}")
            self.llm_manager = None
    
    def _initialize_llm(self):
        """Initialize the LLM for vague term identification."""
        try:
            self.llm = GroqLLM().get_model()
        except Exception as e:
            logger.warning(f"Failed to initialize LLM for vague term identification: {str(e)}")
            self.llm = None

    
    def _load_terminology_data(self):
        """Load business terminology data from JSON file with new contexts structure."""
        logger.info("Starting _load_terminology_data method")
        
        # We can proceed without LLM manager since we're using OpenAI embeddings directly
        logger.info("Using OpenAI embeddings directly for vector store")
            
        try:
            script_dir = Path(__file__).parent.parent
            json_file_path = script_dir.parent.parent / "json_data" / "business_terms_mapping.json"
            
            with open(json_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Handle new JSON structure with contexts
            if 'contexts' in data:
                # Separate common and non-common contexts for prioritized search
                common_terms = []
                non_common_terms = []
                
                for context in data['contexts']:
                    context_name = context.get('name', 'unknown')
                    terms = context.get('terms', [])
                    
                    for term in terms:
                        # Add context information to each term
                        term_with_context = {
                            **term,
                            'context': context_name
                        }
                        
                        if context_name.lower() == 'common':
                            common_terms.append(term_with_context)
                        else:
                            non_common_terms.append(term_with_context)
                
                # Store both sets
                self.terminology_data = non_common_terms + common_terms  # All terms
                self.non_common_terms = non_common_terms
                self.common_terms = common_terms
                
                logger.info(f"Loaded {len(non_common_terms)} non-common terms and {len(common_terms)} common terms from {len(data['contexts'])} contexts")
                
                # Log context information for debugging
                context_counts = {}
                for term in self.terminology_data:
                    context = term.get('context', 'unknown')
                    context_counts[context] = context_counts.get(context, 0) + 1
                
                for context, count in context_counts.items():
                    logger.info(f"  Context '{context}': {count} terms")
                    
            else:
                # Fallback to old structure (flat array)
                self.terminology_data = data if isinstance(data, list) else []
                logger.info(f"Loaded {len(self.terminology_data)} business terms (legacy format) for semantic search")
            
            # Extract text strings from terminology data for vector store
            text_strings = []
            metadatas = []
            for i, term in enumerate(self.terminology_data):
                if isinstance(term, dict):
                    # Use the 'term' field as the text to embed
                    text_content = term.get('term', '')
                    if text_content.strip():
                        text_strings.append(text_content)
                        metadatas.append({
                            'term': term.get('term', ''),
                            'meaning': term.get('meaning', ''),
                            'technical_details': term.get('technical_details', ''),
                            'context': term.get('context', 'unknown'),
                            'original_index': i
                        })
                else:
                    # Fallback for simple string format
                    text_content = str(term)
                    if text_content.strip():
                        text_strings.append(text_content)
                        metadatas.append({
                            'term': text_content,
                            'meaning': '',
                            'technical_details': '',
                            'context': 'unknown',
                            'original_index': i
                        })
            
            # Create separate vector stores for prioritized search
            logger.info("Creating specialized vector stores...")
            
            # Create non-common vector store (priority search)
            self.non_common_vector_store = self._create_vector_store_for_terms(
                self.non_common_terms, "non-common"
            )
            
            # Create common vector store (fallback search)
            self.common_vector_store = self._create_vector_store_for_terms(
                self.common_terms, "common"
            )
            
            # Create main vector store with all terms (backup)
            if text_strings:
                try:
                    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
                    self.vector_store = FAISS.from_texts(
                        texts=text_strings,
                        embedding=embeddings,
                        metadatas=metadatas
                    )
                    logger.info(f"Created main vector store with {len(text_strings)} terms")
                except Exception as vs_error:
                    logger.error(f"Failed to create main vector store: {str(vs_error)}")
                    self.vector_store = None
            else:
                logger.warning("No valid text strings found for main vector store creation")

        except Exception as e:
            logger.error(f"Failed to load terminology data: {str(e)}")
            self.terminology_data = []
    
    def hybrid_search(self, query: str, top_k: int = 1) -> List[Dict]:
        """
        Perform prioritized semantic search: non-common contexts first, then common as fallback.
        
        Args:
            query: The search query
            top_k: Maximum number of results to return (default 1)
            
        Returns:
            List of matching terms with relevance scores
        """
        logger.debug(f"hybrid_search called with query: '{query}', top_k: {top_k}")
        logger.debug(f"Non-common store: {self.non_common_vector_store is not None}, "
                    f"Common store: {self.common_vector_store is not None}")
        
        if not (self.non_common_vector_store or self.common_vector_store or self.vector_store):
            logger.warning("No vector stores initialized")
            return []
            
        try:
            # Step 1: Search non-common contexts first (priority search)
            non_common_results = []
            if self.non_common_vector_store:
                logger.info(f"Searching non-common contexts for query: '{query}'")
                non_common_results = self.non_common_vector_store.similarity_search_with_relevance_scores(
                    query, k=top_k * 2
                )
                
                if non_common_results:
                    logger.info(f"Found {len(non_common_results)} results in non-common contexts:")
                    for i, (doc, score) in enumerate(non_common_results[:3]):
                        context = doc.metadata.get('context', 'unknown')
                        logger.info(f"  #{i+1}: score={score:.4f}, context='{context}', text='{doc.page_content[:50]}...'")
            
            # Use dynamic threshold
            dynamic_threshold = max(0.05, self.confidence_threshold * 0.3)
            
            # Filter non-common results by threshold
            good_non_common = [
                (doc, score) for doc, score in non_common_results 
                if score >= dynamic_threshold
            ]
            
            # Step 2: If we have good non-common results, return them
            if good_non_common:
                logger.info(f"Using {len(good_non_common)} results from non-common contexts (threshold: {dynamic_threshold:.4f})")
                formatted_results = good_non_common
            else:
                # Step 3: Fallback to common contexts
                logger.info("No good results in non-common contexts, searching common contexts...")
                common_results = []
                
                if self.common_vector_store:
                    common_results = self.common_vector_store.similarity_search_with_relevance_scores(
                        query, k=top_k * 2
                    )
                    
                    if common_results:
                        logger.info(f"Found {len(common_results)} results in common context:")
                        for i, (doc, score) in enumerate(common_results[:3]):
                            logger.info(f"  #{i+1}: score={score:.4f}, text='{doc.page_content[:50]}...'")
                
                # Filter common results by threshold
                good_common = [
                    (doc, score) for doc, score in common_results 
                    if score >= dynamic_threshold
                ]
                
                if good_common:
                    logger.info(f"Using {len(good_common)} results from common context")
                    formatted_results = good_common
                else:
                    # Step 4: Last resort - take best results regardless of threshold
                    all_results = non_common_results + common_results
                    if all_results:
                        all_results.sort(key=lambda x: x[1], reverse=True)
                        formatted_results = all_results[:top_k]
                        logger.warning(f"No results met threshold {dynamic_threshold:.4f}. Taking top {len(formatted_results)} results.")
                    else:
                        logger.warning("No results found in any context")
                        return []
            
            # Sort by relevance score (higher is better) and return top results
            # Note: Scores can remain as numpy types since they're used internally only
            formatted_results.sort(key=lambda x: x[1], reverse=True)
            return formatted_results[:top_k]
            
        except Exception as e:
            logger.error(f"Error in hybrid_search: {str(e)}")
            logger.error(f"Error type: {type(e).__name__}")
            logger.error(f"Query was: '{query}', top_k: {top_k}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return []
    
    
    def enhance_query(self, query: str) -> Tuple[str, List[Dict], float]:
        """
        Enhance the query with relevant business terminology context using vector similarity search.
        
        Args:
            query: Original user query
            
        Returns:
            Tuple of (enhanced_query, relevant_terms, overall_confidence)
        """
        # Perform hybrid search (get multiple results for LLM to decide)
        search_results = self.hybrid_search(query, top_k=3)
        
        # Convert search results to expected format
        processed_matches = []
        for doc, score in search_results:
            # Use score directly for internal logic (no need to convert for serialization)
            
            # Extract data from document metadata and content
            match_data = {
                'term': str(doc.metadata.get('term', doc.page_content)),
                'meaning': str(doc.metadata.get('meaning', '')),
                'technical_details': str(doc.metadata.get('technical_details', '')),
                'context': str(doc.metadata.get('context', 'unknown')),
                'confidence': score,  # Keep as numpy for internal use
                'score': score
            }
            processed_matches.append(match_data)
        
        logger.info(f"Processed {len(processed_matches)} matches for LLM enhancement")
        if processed_matches:
            best_match = processed_matches[0]
            logger.info(f"Best match: {best_match['term']} (score: {best_match['score']:.4f}, context: {best_match['context']})")
        
        # Use LLM to enhance query if we have matches
        enhanced_query = self._enhance_query_with_llm(query, processed_matches)
        
        # Calculate overall confidence for internal use
        overall_confidence = 0.0
        if processed_matches:
            overall_confidence = processed_matches[0]['confidence']
        
        return enhanced_query, processed_matches, overall_confidence
    
    def _enhance_query_with_llm(self, query: str, matches: List[Dict]) -> str:
        """
        Use LLM to enhance the query with business terminology context.
        
        Args:
            query: Original user query
            matches: List of relevant business terms (max 1)
            
        Returns:
            Enhanced query with business terminology context
        """
        if not self.llm or not matches:
            logger.info(f"No LLM ({self.llm is not None}) or no matches ({len(matches)}) - returning original query")
            return query
        
        try:
            # Prepare context from multiple matches with relevance scores
            logger.info(f"Enhancing query with {len(matches)} potential terms")
            
            terms_context = "Available Business Terms (with relevance scores):\n\n"
            
            for i, match in enumerate(matches, 1):
                term_name = match.get('term', '')
                meaning = match.get('meaning', '')
                technical_details = match.get('technical_details', '')
                context = match.get('context', '')
                score = match.get('score', 0.0)
                
                logger.info(f"Term {i}: '{term_name}' (score: {score:.4f}, context: {context})")
                
                # Use technical details as-is if available, otherwise fall back to meaning
                context_to_use = technical_details if technical_details else meaning
                
                if context_to_use:  # Only include terms that have meaningful context
                    terms_context += f"Term {i}: {term_name}\n"
                    terms_context += f"Relevance Score: {score:.3f}\n"
                    terms_context += f"Business Context: {context}\n"
                    terms_context += f"Definition: {context_to_use}\n"
                    terms_context += "-" * 50 + "\n"
            
            if terms_context == "Available Business Terms (with relevance scores):\n\n":
                logger.warning("No terms with meaningful context available for enhancement")
                return query
            
            prompt = f"""
You are an expert in law firm business terminology. Your task is to enhance the user query by adding relevant business terminology context to clarify vague or ambiguous terms.

User Query: "{query}"

{terms_context}

Instructions:
1. Analyze the user query for vague or ambiguous terms that could benefit from clarification
2. Review ALL provided business terms, their relevance scores, and definitions
3. Consider relevance scores (higher = more relevant) but prioritize contextual relevance to the query
4. Select the MOST RELEVANT terms (maximum 2) that would genuinely help add meaning to the query. For e.g 
   If the query is "What is the average case value by practice area?" choose only terms which add meaning to case value as this is vague term.
   If the query is "What is the revenue per employee?" only select terms which are relevant to revenue for employee. do not select terms for practice area/ billable hours. reason: pracice area or billable hours are not relevant for employee revenue..
5. For each selected term:
   - Only include if it directly relates to concepts in the query
   - Use the technical details exactly as provided for precise clarifications
6. If NO terms are directly relevant to the query's intent, return the original query unchanged
7. Keep the original query structure and add clarifications parenthetically or as extensions
8. Prioritize clarity and actionability for a law firm analytics system
9. **Important**: Only include terms that add meaningful context - avoid generic or loosely related terms

Return the enhanced query with clarifications added. The enhanced query should be clear and actionable for a law firm analytics system.

Enhanced Query:
"""
            
            logger.info(f"Sending prompt to LLM for enhancement...")
            response = self.llm.invoke(prompt)
            enhanced_query = response.content.strip()
            
            logger.info(f"LLM response: '{enhanced_query}'")
            
            # Fallback to original query if enhancement fails
            if not enhanced_query or len(enhanced_query) < len(query):
                logger.warning("LLM enhancement failed or returned shorter query, using original")
                return query
            
            logger.info(f"Query enhanced from: '{query}' -> '{enhanced_query}'")
            return enhanced_query
            
        except Exception as e:
            logger.error(f"Error in LLM query enhancement: {str(e)}")
            return query

    def get_vector_store_stats(self) -> Dict:
        """Get statistics about the vector store implementation."""
        return {
            "vector_store_type": "FAISS",
            "total_terms_loaded": len(self.terminology_data),
            "non_common_terms": len(self.non_common_terms) if hasattr(self, 'non_common_terms') else 0,
            "common_terms": len(self.common_terms) if hasattr(self, 'common_terms') else 0,
            "non_common_store_initialized": self.non_common_vector_store is not None,
            "common_store_initialized": self.common_vector_store is not None,
            "main_store_initialized": self.vector_store is not None,
            "confidence_threshold": self.confidence_threshold,
            "search_strategy": "prioritized (non-common first, then common fallback)"
        }
    
    def update_confidence_threshold(self, new_threshold: float):
        """Update the confidence threshold dynamically."""
        old_threshold = self.confidence_threshold
        self.confidence_threshold = max(0.01, min(1.0, new_threshold))  # Clamp between 0.01 and 1.0
        logger.info(f"Updated confidence threshold from {old_threshold} to {self.confidence_threshold}")


# Global instances for caching
_terminology_enhancer = None
_vector_terminology_enhancer = None


def get_vector_terminology_enhancer() -> VectorTerminologyEnhancer:
    """Get the global vector terminology enhancer instance."""
    global _vector_terminology_enhancer
    if _vector_terminology_enhancer is None:
        _vector_terminology_enhancer = VectorTerminologyEnhancer()
    return _vector_terminology_enhancer


def enhance_query_with_terminology(state: State) -> Dict:
    """
    Main node function to enhance user queries with business terminology using vector search.
    
    Args:
        state: Current workflow state
        
    Returns:
        Updated state with enhanced query and terminology information
    """
    # Prefer enhanced query from abbreviation node if available
    abbreviations_expanded = state.get('abbreviations_expanded', False)
    abbreviations_expanded_query = state.get('abbreviations_expanded_query', '')
    # Backward/forward compatibility: some nodes return 'enhanced_query' instead
    abbreviations_enhanced_fallback = state.get('enhanced_query', '')
    original_query = state.get('query', '')

    if abbreviations_expanded:
        # Choose the first available enhanced form
        query = abbreviations_expanded_query or abbreviations_enhanced_fallback or original_query
    else:
        query = original_query
    thread_id = state.get('thread_id', 'unknown')
    user_id = state.get('user_id', 'unknown')
    
    logger.info(f"Enhancing query with vector terminology - Thread: {thread_id}, User: {user_id}")
    
    if not query:
        logger.warning("No query found in state, skipping enhancement")
        return {
            'enhanced_query': query,
            'detected_terms': [],
            'context_additions': [],
            'query_confidence_score': 0.0,
            'enhancement_summary': {
                'enhancement_applied': False,
                'reason': 'No query provided'
            }
        }
    
    try:
        # Get vector terminology enhancer
        enhancer = get_vector_terminology_enhancer()
        
        # Enhance query using vector search and LLM
        enhanced_query, relevant_terms, overall_confidence = enhancer.enhance_query(query)
        
        # Prepare context additions (exclude scores from serialization)
        context_additions = []
        for term in relevant_terms:
            context_additions.append({
                'term': term['term'],
                'meaning': term['meaning'],
                'technical_details': term['technical_details'],
                'match_type': term.get('match_type', 'semantic')
                # Note: Excluding 'confidence' to avoid numpy serialization issues
            })
        
        # Generate enhancement summary (exclude scores to avoid serialization issues)
        enhancement_summary = {
            'total_terms_detected': len(relevant_terms),
            'high_confidence_terms': len(relevant_terms),
            'enhancement_applied': len(relevant_terms) > 0,
            'detected_terms': [
                {
                    'term': term['term'],
                    'match_type': term.get('match_type', 'semantic')
                    # Note: Excluding 'confidence' to avoid numpy serialization issues
                }
                for term in relevant_terms
            ],
            'included_terms': [
                {
                    'term': term['term']
                    # Note: Excluding 'confidence' to avoid numpy serialization issues
                }
                for term in relevant_terms
            ]
        }
        
        logger.info(f"The Final enhanced query is: {enhanced_query} \n Vector query enhancement completed - Terms detected: {len(relevant_terms)}, "
                   f"Overall confidence: {overall_confidence:.2f}")
        
        # Convert overall confidence to native Python float to avoid serialization issues
        python_confidence = float(overall_confidence) if hasattr(overall_confidence, 'item') else float(overall_confidence)
        
        return {
            'enhanced_query': enhanced_query,
            'detected_terms': context_additions,  # Use cleaned context_additions instead of raw relevant_terms
            'context_additions': context_additions,
            'query_confidence_score': python_confidence,
            'enhancement_summary': enhancement_summary
        }
        
    except Exception as e:
        logger.error(f"Error in vector terminology enhancement: {str(e)}", exc_info=True)
        # Return original query on error
        return {
            'enhanced_query': query,
            'detected_terms': [],
            'context_additions': [],
            'query_confidence_score': 0.0,
            'enhancement_summary': {
                'enhancement_applied': False,
                'reason': f'Error: {str(e)}'
            }
        } 