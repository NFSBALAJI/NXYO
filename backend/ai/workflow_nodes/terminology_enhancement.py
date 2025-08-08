"""
Terminology Enhancement Node for LawKPI Queries

This module provides functionality to enhance user queries with relevant business terminology
context from the business terms mapping. It includes term detection, confidence scoring,
and query enhancement capabilities with LLM-powered vague term identification.

The module now uses k-Nearest Neighbors (kNN) algorithm with cosine similarity for
semantic search, which is the industry standard for matching user queries with business
terminology embeddings.
"""

import json
import re
import logging
import numpy as np
from pathlib import Path
from typing import List, Dict, Tuple, Optional

from backend.streaming.state import State
from backend.ai.llm_model import GroqLLM
from backend.ai.simple_vector_search import KNNSimilaritySearch, knn_cosine_search


# Configure logging
logger = logging.getLogger(__name__)

class VectorTerminologyEnhancer:
    """
    Enhanced terminology enhancer using k-Nearest Neighbors (kNN) algorithm with cosine similarity
    for semantic search of business terminology.
    """
    
    def __init__(self, confidence_threshold: float = 0.3, use_approximate_nn: bool = False):
        """
        Initialize the vector terminology enhancer with kNN algorithm.
        
        Args:
            confidence_threshold: Minimum confidence score for term inclusion (0.0 to 1.0) - lowered to 0.3
            use_approximate_nn: Whether to use approximate nearest neighbor search for scalability
        """
        self.confidence_threshold = confidence_threshold
        self.use_approximate_nn = use_approximate_nn
        self.terminology_data = []
        self.embeddings = None
        self.knn_searcher = None
        self.llm_manager = None
        self._initialize_llm_manager()
        self._load_terminology_data()
        self._create_embeddings()
        self._initialize_llm()
    
    def _initialize_llm_manager(self):
        """Initialize LLM manager for embeddings and LLM operations."""
        try:
            self.llm_manager = GroqLLM()
        except Exception as e:
            logger.warning(f"Failed to initialize LLM manager: {str(e)}")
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
        try:
            script_dir = Path(__file__).parent.parent
            json_file_path = script_dir.parent.parent / "json_data" / "business_terms_mapping.json"
            
            with open(json_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Handle new JSON structure with contexts
            if 'contexts' in data:
                # Extract all terms from all contexts
                all_terms = []
                for context in data['contexts']:
                    context_name = context.get('name', 'unknown')
                    terms = context.get('terms', [])
                    for term in terms:
                        # Add context information to each term
                        term_with_context = {
                            **term,
                            'context': context_name
                        }
                        all_terms.append(term_with_context)
                
                self.terminology_data = all_terms
                logger.info(f"Loaded {len(self.terminology_data)} business terms from {len(data['contexts'])} contexts for kNN semantic search")
                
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
                logger.info(f"Loaded {len(self.terminology_data)} business terms (legacy format) for kNN semantic search")
            
        except Exception as e:
            logger.error(f"Failed to load terminology data: {str(e)}")
            self.terminology_data = []
    
    def _create_embeddings(self):
        """Create embeddings for all business terms using OpenAI."""
        if not self.llm_manager or not self.terminology_data:
            logger.warning("Cannot create embeddings: LLM manager or terminology data not available")
            return
        
        try:
            # Prepare texts for embedding (use only the term from JSON)
            texts_to_embed = []
            metadata = []
            for i, term in enumerate(self.terminology_data):
                # Use only the term for embedding
                term_text = term.get('term', '').strip()
                # Skip empty terms
                if not term_text:
                    continue
                texts_to_embed.append(term_text)
                metadata.append({
                    'id': i,
                    'term': term.get('term', ''),
                    'meaning': term.get('meaning', ''),
                    'technical_details': term.get('technical_details', ''),
                    'context': term.get('context', 'unknown')  # Include context information
                })
            
            # Validate that we have texts to embed
            if not texts_to_embed:
                logger.warning("No valid terms found for embedding")
                return
            
            logger.info(f"Creating embeddings for {len(texts_to_embed)} terms using kNN algorithm")
            logger.info(f"Sample terms: {texts_to_embed[:3]}")  # Log first 3 terms for debugging
            
            # Create embeddings using LLM manager
            embeddings_list = self.llm_manager.create_embeddings(texts_to_embed)
            self.embeddings = np.array(embeddings_list)
            
            logger.info(f"Created embeddings with shape: {self.embeddings.shape}")
            
            # Create kNN searcher with cosine similarity
            self.knn_searcher = KNNSimilaritySearch(
                self.embeddings, 
                metadata, 
                use_approximate_nn=self.use_approximate_nn
            )
            
            # Get kNN stats for debugging
            knn_stats = self.knn_searcher.get_knn_stats()
            logger.info(f"kNN searcher stats: {knn_stats}")
            
            logger.info(f"Created kNN searcher with {len(self.terminology_data)} business terms")
            
        except Exception as e:
            logger.error(f"Failed to create embeddings: {str(e)}")
            self.embeddings = None
            self.knn_searcher = None
    
    def semantic_search(self, query: str, top_k: int = 1, threshold: float = 0.6) -> List[Dict]:
        """
        Perform semantic search on business terms using k-Nearest Neighbors (kNN) algorithm.
        
        This method uses the kNN algorithm with cosine similarity to find the most
        semantically similar business terms to the user query.
        
        Args:
            query: The search query
            top_k: Maximum number of results to return (default 1)
            threshold: Minimum cosine similarity threshold (0.0 to 1.0) - lowered to 0.3
            
        Returns:
            List of matching terms with similarity scores (max 1 result)
        """
        if not self.llm_manager or self.knn_searcher is None:
            logger.warning("Semantic search not available: LLM manager or kNN searcher not initialized")
            return []
        
        try:
            # Create embedding for the query
            query_embedding = np.array(self.llm_manager.create_single_embedding(query))
            
            # Search using kNN algorithm with cosine similarity
            search_results = self.knn_searcher.semantic_search(
                query_embedding, 
                top_k=3,  # Get top 3 results for debugging
                similarity_threshold=threshold
            )
            
            logger.info(f"kNN search for query '{query}' returned {len(search_results)} results")
            
            # Log all results for debugging
            for i, result in enumerate(search_results):
                metadata = result['metadata']
                logger.info(f"  Result {i+1}: {metadata['term']} (Score: {result['score']:.3f})")
            
            # Convert results to expected format and return only the best one
            matches = []
            for result in search_results[:1]:  # Only take the best match
                metadata = result['metadata']
                term_data = {
                    'term': metadata['term'],
                    'meaning': metadata['meaning'],
                    'technical_details': metadata['technical_details'],
                    'context': metadata.get('context', 'unknown'),  # Include context information
                    'similarity_score': result['score']  # Cosine similarity score
                }
                matches.append(term_data)
            
            return matches
            
        except Exception as e:
            logger.error(f"Error in kNN semantic search: {str(e)}")
            return []
    
    def hybrid_search(self, query: str, top_k: int = 1) -> List[Dict]:
        """
        Perform hybrid search combining exact matching and kNN semantic search.
        
        This method combines traditional exact matching with the kNN algorithm
        for optimal term detection in business terminology.
        
        Args:
            query: The search query
            top_k: Maximum number of results to return (default 1)
            
        Returns:
            List of matching terms with combined scores (max 1 result)
        """
        results = []
        
        # 1. Try exact matching first (DISABLED FOR NOW)
        exact_matches = []
        
        # 2. Try kNN semantic search with lower threshold (restrict to 1 result)
        semantic_matches = self.semantic_search(query, top_k=1, threshold=0.3)  # Lowered threshold from 0.7 to 0.3
        for match in semantic_matches:
            results.append({
                **match,
                'confidence': match['similarity_score'],
                'match_type': 'knn_semantic'
            })
        
        # 3. Sort by confidence and return top result only
        results.sort(key=lambda x: x['confidence'], reverse=True)
        return results[:1]
    
    def _find_exact_matches(self, query: str) -> List[Dict]:
        """Find exact matches for terms in the query."""
        query_lower = query.lower()
        matches = []
        
        for term in self.terminology_data:
            term_lower = term['term'].lower()
            meaning_lower = term.get('meaning', '').lower()
            technical_details_lower = term.get('technical_details', '').lower()
            
            # Check if term appears in query (exact phrase match)
            if term_lower in query_lower:
                matches.append(term.copy())
            # Check if query words appear in term (word-level match)
            elif any(word in term_lower for word in query_lower.split() if len(word) > 3):
                matches.append(term.copy())
            # NEW: Check if key sub-terms from technical_details appear in query
            elif self._check_sub_terms_in_query(query_lower, technical_details_lower, meaning_lower):
                matches.append(term.copy())
        
        # Sort matches by relevance (more specific matches first)
        def match_score(term):
            term_lower = term['term'].lower()
            meaning_lower = term.get('meaning', '').lower()
            technical_details_lower = term.get('technical_details', '').lower()
            score = 0
            
            # Penalize empty terms heavily
            if not term['term'].strip():
                score -= 1000
            
            # Exact phrase match gets highest score
            if term_lower in query_lower:
                score += 1000
            
            # Count how many query words match in term
            query_words = [word for word in query_lower.split() if len(word) > 3]
            matching_words = sum(1 for word in query_words if word in term_lower)
            score += matching_words * 100
            
            # NEW: Bonus for sub-term matches in technical_details
            if self._check_sub_terms_in_query(query_lower, technical_details_lower, meaning_lower):
                score += 500  # High score for sub-term matches
                
                # Extra bonus for exact sub-term matches in technical details
                if 'total outstanding' in query_lower and 'total outstanding' in technical_details_lower:
                    score += 300  # Additional bonus for exact sub-term match
                    
                    # Higher bonus for more detailed technical definitions
                    # Count how many key terms from the query appear in technical details
                    query_key_terms = [word for word in query_lower.split() if len(word) > 3]
                    matching_tech_terms = sum(1 for term in query_key_terms if term in technical_details_lower)
                    score += matching_tech_terms * 50  # Bonus for each matching term in technical details
            
            # Prefer terms that are not too long (avoid overly broad matches)
            if len(term['term']) <= 50:
                score += 50 - len(term['term'])
            
            return score
        
        matches.sort(key=match_score, reverse=True)
        
        return matches
    
    def _check_sub_terms_in_query(self, query_lower: str, technical_details_lower: str, meaning_lower: str) -> bool:
        """
        Check if key sub-terms from technical_details or meaning appear in the query.
        
        Args:
            query_lower: Lowercase query
            technical_details_lower: Lowercase technical details
            meaning_lower: Lowercase meaning
            
        Returns:
            True if any key sub-terms match
        """
        # Extract meaningful phrases from technical_details and meaning
        # Look for patterns like "Term: Definition" or "Term = Definition"
        import re
        
        # Find all potential sub-terms in technical_details and meaning
        all_text = f"{technical_details_lower} {meaning_lower}"
        
        # Extract terms that follow patterns like "Term: Definition" or "Term = Definition"
        term_patterns = [
            r'([a-z\s]+):\s*([^.\n]+)',  # Pattern: "Term: Definition"
            r'([a-z\s]+)\s*=\s*([^.\n]+)',  # Pattern: "Term = Definition"
        ]
        
        extracted_terms = []
        for pattern in term_patterns:
            matches = re.findall(pattern, all_text)
            for match in matches:
                term = match[0].strip()
                if len(term) > 3 and len(term) < 50:  # Reasonable term length
                    extracted_terms.append(term)
        
        # Also extract meaningful phrases from the query
        query_phrases = [phrase.strip() for phrase in query_lower.split() if len(phrase.strip()) > 3]
        
        # Check if any query phrases match extracted terms
        for query_phrase in query_phrases:
            for extracted_term in extracted_terms:
                if query_phrase in extracted_term or extracted_term in query_phrase:
                    return True
        
        return False
    
    def enhance_query(self, query: str) -> Tuple[str, List[Dict], float]:
        """
        Enhance the query with relevant business terminology context using kNN algorithm.
        
        Args:
            query: Original user query
            
        Returns:
            Tuple of (enhanced_query, relevant_terms, overall_confidence)
        """
        # Perform hybrid search (restrict to 1 result)
        matches = self.hybrid_search(query, top_k=1)
        
        # Filter by confidence threshold
        high_confidence_matches = [
            match for match in matches 
            if match['confidence'] >= self.confidence_threshold
        ]
        
        # Use LLM to enhance query if we have good matches
        enhanced_query = self._enhance_query_with_llm(query, high_confidence_matches)
        
        # Calculate overall confidence
        overall_confidence = 0.0
        if high_confidence_matches:
            overall_confidence = high_confidence_matches[0]['confidence']
        
        return enhanced_query, high_confidence_matches, overall_confidence
    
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
            return query
        
        try:
            # Prepare context from the single best match
            match = matches[0]  # Only use the best match
            term_name = match.get('term', '')
            meaning = match.get('meaning', '')
            technical_details = match.get('technical_details', '')
            
            # Use technical details as-is if available, otherwise fall back to meaning
            context_to_use = technical_details if technical_details else meaning
            
            terms_context = f"Available Business Term:\nTerm: {term_name}\n"
            if context_to_use:
                terms_context += f"Context: {context_to_use}\n"
            terms_context += "-" * 50 + "\n"
            
            prompt = f"""
You are an expert in law firm business terminology. Your task is to enhance the user query by adding relevant business terminology context to clarify vague or ambiguous terms.

User Query: "{query}"

{terms_context}

Instructions:
1. Identify any vague, ambiguous, or unclear terms in the query
2. For each vague term, find the most relevant business term from the available term above
3. Add clarification notes to the query using the format: "Note: '[vague_term]' refers to [context]" just after the query.
4. Focus on terms that could have multiple interpretations in a law firm context
5. Only add clarifications that would significantly help understand the query
6. Keep the original query intact and add clarifications after it
7. Use the technical details exactly as provided for precise clarifications
8. Limit to 1 clarification maximum to avoid information overload

Return the enhanced query with clarifications added. The enhanced query should be clear and actionable for a law firm analytics system.

Enhanced Query:
"""
            
            response = self.llm.invoke(prompt)
            enhanced_query = response.content.strip()
            
            # Fallback to original query if enhancement fails
            if not enhanced_query or len(enhanced_query) < len(query):
                return query
            
            return enhanced_query
            
        except Exception as e:
            logger.error(f"Error in LLM query enhancement: {str(e)}")
            return query

    def get_knn_stats(self) -> Dict:
        """Get statistics about the kNN search implementation."""
        if self.knn_searcher:
            return self.knn_searcher.get_knn_stats()
        return {"error": "kNN searcher not initialized"}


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
        
        # Prepare context additions
        context_additions = []
        for term in relevant_terms:
            context_additions.append({
                'term': term['term'],
                'meaning': term['meaning'],
                'technical_details': term['technical_details'],
                'confidence': term['confidence'],
                'match_type': term.get('match_type', 'semantic')
            })
        
        # Generate enhancement summary
        enhancement_summary = {
            'total_terms_detected': len(relevant_terms),
            'high_confidence_terms': len(relevant_terms),
            'enhancement_applied': len(relevant_terms) > 0,
            'detected_terms': [
                {
                    'term': term['term'],
                    'confidence': term['confidence'],
                    'match_type': term.get('match_type', 'semantic')
                }
                for term in relevant_terms
            ],
            'included_terms': [
                {
                    'term': term['term'],
                    'confidence': term['confidence']
                }
                for term in relevant_terms
            ]
        }
        
        logger.info(f"The Final enhanced query is: {enhanced_query} \n Vector query enhancement completed - Terms detected: {len(relevant_terms)}, "
                   f"Overall confidence: {overall_confidence:.2f}")
        
        return {
            'enhanced_query': enhanced_query,
            'detected_terms': relevant_terms,
            'context_additions': context_additions,
            'query_confidence_score': overall_confidence,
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