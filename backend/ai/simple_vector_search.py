"""
Enhanced Vector Search using k-Nearest Neighbors (kNN) Algorithm

This module provides efficient vector similarity search using the k-Nearest Neighbors (kNN) 
algorithm with cosine similarity, implemented using FAISS for optimal performance.
The kNN algorithm finds the top k closest vectors in embedding space to the query vector
by measuring cosine similarity, which is ideal for semantic search applications.

Key Features:
- k-Nearest Neighbors (kNN) algorithm for similarity computation
- Cosine similarity as the primary similarity metric
- FAISS IndexFlatIP for efficient inner product calculations
- Support for both exact kNN and approximate nearest neighbor search
- Configurable similarity thresholds and result limits
"""

import logging
import numpy as np
from typing import List, Dict, Tuple, Optional
import faiss

logger = logging.getLogger(__name__)

class KNNSimilaritySearch:
    """
    k-Nearest Neighbors (kNN) similarity search using FAISS with cosine similarity.
    
    This implementation uses the kNN algorithm to find the most semantically similar
    vectors to a query vector by measuring cosine similarity in embedding space.
    The algorithm is optimized for semantic search tasks where matching user queries
    with business terminology embeddings is the primary goal.
    """
    
    def __init__(self, vectors: np.ndarray = None, metadata: List[Dict] = None, 
                 use_approximate_nn: bool = False, nlist: int = 100):
        """
        Initialize kNN similarity search.
        
        Args:
            vectors: numpy array of shape (n_vectors, dimension) - embeddings to search in
            metadata: List of metadata dictionaries for each vector
            use_approximate_nn: Whether to use approximate nearest neighbor search for scalability
            nlist: Number of clusters for approximate search (only used if use_approximate_nn=True)
        """
        self.vectors = vectors
        self.metadata = metadata or []
        self.index = None
        self.use_approximate_nn = use_approximate_nn
        self.nlist = nlist
        
        if vectors is not None:
            self._create_knn_index()
    
    def _create_knn_index(self):
        """Create FAISS index optimized for kNN search with cosine similarity."""
        if self.vectors is None:
            return
        
        try:
            # Normalize vectors for cosine similarity
            normalized_vectors = self._normalize_vectors(self.vectors)
            
            if self.use_approximate_nn and len(self.vectors) > self.nlist:
                # Use IndexIVFFlat for approximate kNN search (scalable)
                quantizer = faiss.IndexFlatIP(normalized_vectors.shape[1])
                self.index = faiss.IndexIVFFlat(quantizer, normalized_vectors.shape[1], 
                                               min(self.nlist, len(self.vectors) // 10))
                self.index.train(normalized_vectors.astype(np.float32))
                self.index.add(normalized_vectors.astype(np.float32))
                logger.info(f"Created approximate kNN index (IVFFlat) with {len(self.vectors)} vectors")
            else:
                # Use IndexFlatIP for exact kNN search (most accurate)
                self.index = faiss.IndexFlatIP(normalized_vectors.shape[1])
                self.index.add(normalized_vectors.astype(np.float32))
                logger.info(f"Created exact kNN index (FlatIP) with {len(self.vectors)} vectors")
            
        except Exception as e:
            logger.error(f"Failed to create kNN index: {str(e)}")
            self.index = None
    
    def _normalize_vectors(self, vectors: np.ndarray) -> np.ndarray:
        """
        Normalize vectors for cosine similarity computation.
        
        Cosine similarity is computed as the inner product of normalized vectors,
        which captures the orientation regardless of magnitude.
        """
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        norms[norms == 0] = 1  # Avoid division by zero
        return vectors / norms
    
    def knn_search(self, query_vector: np.ndarray, k: int = 5, threshold: float = 0.5) -> List[Dict]:
        """
        Perform k-Nearest Neighbors (kNN) search using cosine similarity.
        
        This is the core kNN algorithm that finds the top k closest vectors to the query
        by measuring cosine similarity in embedding space.
        
        Args:
            query_vector: Query vector of shape (dimension,)
            k: Number of nearest neighbors to return (k in kNN)
            threshold: Minimum cosine similarity threshold (0.0 to 1.0)
            
        Returns:
            List of dictionaries with 'id', 'score', and 'metadata' keys, sorted by similarity
        """
        if self.index is None:
            return self._fallback_knn_search(query_vector, k, threshold)
        
        try:
            # Normalize query vector for cosine similarity
            query_vector = self._normalize_vectors(query_vector.reshape(1, -1)).flatten()
            
            # Perform kNN search using FAISS index
            if self.use_approximate_nn and hasattr(self.index, 'nprobe'):
                # Set search parameters for approximate search
                self.index.nprobe = min(10, self.index.nlist)
            
            scores, indices = self.index.search(
                query_vector.reshape(1, -1).astype(np.float32), 
                k
            )
            
            # Process kNN results
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx != -1 and score >= threshold:  # -1 indicates no result
                    result = {
                        'id': int(idx),
                        'score': float(score),  # Cosine similarity score (0.0 to 1.0)
                        'metadata': self.metadata[idx] if idx < len(self.metadata) else {}
                    }
                    results.append(result)
            
            # Sort by similarity score (highest first)
            results.sort(key=lambda x: x['score'], reverse=True)
            return results
            
        except Exception as e:
            logger.error(f"Failed to perform kNN search: {str(e)}")
            return self._fallback_knn_search(query_vector, k, threshold)
    
    def _fallback_knn_search(self, query_vector: np.ndarray, k: int = 5, threshold: float = 0.0) -> List[Dict]:
        """
        Fallback kNN search using pairwise distance computation when index is not available.
        
        This implements the kNN algorithm using brute-force pairwise cosine similarity
        calculations as a fallback when the FAISS index is unavailable.
        """
        if self.vectors is None:
            return []
        
        try:
            # Normalize vectors for cosine similarity
            normalized_vectors = self._normalize_vectors(self.vectors)
            normalized_query = self._normalize_vectors(query_vector.reshape(1, -1)).flatten()
            
            # Compute cosine similarities using inner product of normalized vectors
            query_reshaped = normalized_query.reshape(1, -1).astype(np.float32)
            
            # Calculate cosine similarities (inner product of normalized vectors)
            similarities = faiss.pairwise_distances(
                query_reshaped, 
                normalized_vectors.astype(np.float32), 
                metric=faiss.METRIC_INNER_PRODUCT
            ).flatten()
            
            # Get top-k nearest neighbors (kNN algorithm)
            top_indices = np.argsort(similarities)[-k:][::-1]
            
            results = []
            for idx in top_indices:
                score = similarities[idx]
                if score >= threshold:
                    result = {
                        'id': int(idx),
                        'score': float(score),
                        'metadata': self.metadata[idx] if idx < len(self.metadata) else {}
                    }
                    results.append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to perform fallback kNN search: {str(e)}")
            return []
    
    def semantic_search(self, query_vector: np.ndarray, top_k: int = 5, 
                       similarity_threshold: float = 0.6) -> List[Dict]:
        """
        Semantic search using kNN algorithm optimized for business terminology matching.
        
        This method is specifically designed for semantic search tasks where user queries
        need to be matched with business terminology embeddings using kNN with cosine similarity.
        
        Args:
            query_vector: Query vector of shape (dimension,)
            top_k: Maximum number of semantically similar terms to return
            similarity_threshold: Minimum cosine similarity threshold for semantic relevance
            
        Returns:
            List of semantically similar terms with confidence scores
        """
        return self.knn_search(query_vector, k=top_k, threshold=similarity_threshold)
    
    def batch_knn_search(self, query_vectors: np.ndarray, k: int = 5, 
                        threshold: float = 0.5) -> List[List[Dict]]:
        """
        Perform kNN search for multiple query vectors simultaneously.
        
        This is useful for batch processing multiple queries efficiently using the kNN algorithm.
        
        Args:
            query_vectors: Query vectors of shape (n_queries, dimension)
            k: Number of nearest neighbors to return per query
            threshold: Minimum cosine similarity threshold
            
        Returns:
            List of result lists, one for each query
        """
        if self.vectors is None:
            return []
        
        try:
            # Normalize vectors for cosine similarity
            normalized_vectors = self._normalize_vectors(self.vectors)
            normalized_queries = self._normalize_vectors(query_vectors)
            
            # Use FAISS pairwise_distances for batch kNN similarity calculation
            similarities = faiss.pairwise_distances(
                normalized_queries.astype(np.float32), 
                normalized_vectors.astype(np.float32), 
                metric=faiss.METRIC_INNER_PRODUCT
            )
            
            # Process kNN results for each query
            all_results = []
            for query_idx in range(len(query_vectors)):
                query_similarities = similarities[query_idx]
                # Get top-k nearest neighbors for this query
                top_indices = np.argsort(query_similarities)[-k:][::-1]
                
                query_results = []
                for idx in top_indices:
                    score = query_similarities[idx]
                    if score >= threshold:
                        result = {
                            'id': int(idx),
                            'score': float(score),
                            'metadata': self.metadata[idx] if idx < len(self.metadata) else {}
                        }
                        query_results.append(result)
                
                all_results.append(query_results)
            
            return all_results
            
        except Exception as e:
            logger.error(f"Failed to perform batch kNN search: {str(e)}")
            return []
    
    def add_vectors(self, vectors: np.ndarray, metadata: List[Dict] = None):
        """
        Add vectors to the kNN search index.
        
        Args:
            vectors: numpy array of shape (n_vectors, dimension)
            metadata: List of metadata dictionaries for each vector
        """
        if self.vectors is None:
            self.vectors = vectors
        else:
            self.vectors = np.vstack([self.vectors, vectors])
        
        if metadata:
            self.metadata.extend(metadata)
        else:
            self.metadata.extend([{"id": i} for i in range(len(self.metadata), len(self.metadata) + len(vectors))])
        
        # Recreate kNN index with new vectors
        self._create_knn_index()
    
    def get_knn_stats(self) -> Dict:
        """Get statistics about the kNN search index."""
        stats = {
            "total_vectors": len(self.vectors) if self.vectors is not None else 0,
            "has_index": self.index is not None,
            "index_type": type(self.index).__name__ if self.index else None,
            "algorithm": "k-Nearest Neighbors (kNN)",
            "similarity_metric": "Cosine Similarity",
            "use_approximate_nn": self.use_approximate_nn,
        }
        
        if self.index:
            stats.update({
                "index_vectors": self.index.ntotal,
                "index_dimension": self.index.d,
            })
            
            if hasattr(self.index, 'nlist'):
                stats["nlist"] = self.index.nlist
        
        return stats


# Backward compatibility - keep the old class name
class SimpleVectorSearch(KNNSimilaritySearch):
    """
    Backward compatibility wrapper for SimpleVectorSearch.
    Now uses kNN algorithm with cosine similarity under the hood.
    """
    
    def search_similar(self, query_vector: np.ndarray, k: int = 5, threshold: float = 0.5) -> List[Dict]:
        """
        Backward compatibility method - now uses kNN search.
        
        Args:
            query_vector: Query vector of shape (dimension,)
            k: Number of results to return
            threshold: Minimum similarity score threshold
            
        Returns:
            List of dictionaries with 'id', 'score', and 'metadata' keys
        """
        return self.knn_search(query_vector, k, threshold)


# Convenience function for kNN similarity search
def knn_cosine_search(
    query_vector: np.ndarray, 
    vectors: np.ndarray, 
    k: int = 5, 
    threshold: float = 0.0,
    use_approximate_nn: bool = False
) -> List[Dict]:
    """
    One-shot kNN cosine similarity search using the k-Nearest Neighbors algorithm.
    
    Args:
        query_vector: Query vector of shape (dimension,)
        vectors: Vectors to search in, shape (n_vectors, dimension)
        k: Number of nearest neighbors to return (k in kNN)
        threshold: Minimum cosine similarity score threshold
        use_approximate_nn: Whether to use approximate nearest neighbor search
        
    Returns:
        List of dictionaries with 'id', 'score' keys, sorted by similarity
    """
    searcher = KNNSimilaritySearch(vectors, use_approximate_nn=use_approximate_nn)
    return searcher.knn_search(query_vector, k, threshold)


# Backward compatibility function
def simple_cosine_search(
    query_vector: np.ndarray, 
    vectors: np.ndarray, 
    k: int = 5, 
    threshold: float = 0.0
) -> List[Dict]:
    """
    Backward compatibility function - now uses kNN algorithm.
    
    Args:
        query_vector: Query vector of shape (dimension,)
        vectors: Vectors to search in, shape (n_vectors, dimension)
        k: Number of results to return
        threshold: Minimum similarity score threshold
        
    Returns:
        List of dictionaries with 'id', 'score' keys
    """
    return knn_cosine_search(query_vector, vectors, k, threshold) 