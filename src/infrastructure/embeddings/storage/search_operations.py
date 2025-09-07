"""
Search operations module for VectorManager.

This module provides semantic search functionality with filtering
and query building for vector similarity operations.
"""
import logging
from typing import List, Optional, Dict, Any
from qdrant_client.models import Filter, FieldCondition, MatchValue

from .search_models import SearchResult, VectorOperationError

logger = logging.getLogger(__name__)


class SearchProcessor:
    """
    Internal search processing handler for vector operations.
    
    Handles similarity search operations with metadata filtering
    and result processing.
    """
    
    def __init__(self, qdrant_client):
        """
        Initialize search processor with Qdrant client.
        
        Args:
            qdrant_client: Connected Qdrant client instance
        """
        self.qdrant_client = qdrant_client
    
    def perform_similarity_search(
        self,
        vector: List[float],
        collection: str,
        limit: int = 10,
        filter_criteria: Optional[Dict[str, Any]] = None,
        score_threshold: Optional[float] = None
    ) -> List[SearchResult]:
        """
        Perform similarity search with optional filtering.
        
        Args:
            vector: Query vector for similarity search
            collection: Target collection name
            limit: Maximum number of results
            filter_criteria: Optional metadata filters
            score_threshold: Optional minimum similarity score
            
        Returns:
            List of SearchResult objects ordered by similarity score
            
        Raises:
            ValueError: If parameters are invalid
            VectorOperationError: If search operation fails
        """
        # Validate inputs
        self._validate_search_parameters(vector, collection, limit, score_threshold)
        
        logger.debug(f"Performing similarity search in '{collection}' collection")
        
        try:
            # Build query filter if criteria provided
            query_filter = None
            if filter_criteria:
                query_filter = self._build_query_filter(filter_criteria)
            
            # Perform search
            search_results = self.qdrant_client.search(
                collection_name=collection,
                query_vector=vector,
                limit=limit,
                query_filter=query_filter,
                score_threshold=score_threshold,
                with_payload=True,
                with_vectors=False
            )
            
            # Convert to SearchResult objects
            results = []
            for result in search_results:
                search_result = SearchResult(
                    id=str(result.id),
                    score=float(result.score),
                    payload=result.payload or {},
                    collection=collection
                )
                results.append(search_result)
            
            logger.debug(f"Found {len(results)} similar vectors")
            return results
            
        except Exception as e:
            error_msg = f"Failed to perform similarity search: {e}"
            logger.error(error_msg)
            raise VectorOperationError(
                error_msg,
                operation="search_similar",
                cause=e
            )
    
    def _validate_search_parameters(
        self,
        vector: List[float],
        collection: str,
        limit: int,
        score_threshold: Optional[float]
    ) -> None:
        """
        Validate search parameters.
        
        Args:
            vector: Query vector to validate
            collection: Collection name to validate
            limit: Search limit to validate
            score_threshold: Score threshold to validate
            
        Raises:
            ValueError: If any parameter is invalid
        """
        if not vector or len(vector) != 768:
            raise ValueError("Vector must be 768-dimensional")
        
        if not all(isinstance(x, (int, float)) for x in vector):
            raise ValueError("Vector must contain only numeric values")
        
        valid_collections = ["messages", "persons", "threads"]
        if collection not in valid_collections:
            raise ValueError(f"Invalid collection name. Must be one of: {valid_collections}")
        
        if limit <= 0:
            raise ValueError("Search limit must be positive")
        
        if score_threshold is not None and not (0.0 <= score_threshold <= 1.0):
            raise ValueError("Score threshold must be between 0.0 and 1.0")
    
    def _build_query_filter(self, filter_criteria: Dict[str, Any]) -> Optional[Filter]:
        """
        Build Qdrant filter from criteria dictionary.
        
        Args:
            filter_criteria: Dictionary of field:value filter criteria
            
        Returns:
            Qdrant Filter object or None if no valid conditions
        """
        conditions = []
        
        for field, value in filter_criteria.items():
            if isinstance(value, (str, int, float, bool)):
                condition = FieldCondition(
                    key=field,
                    match=MatchValue(value=value)
                )
                conditions.append(condition)
            elif isinstance(value, list):
                # Handle list values (e.g., expertise_areas)
                for item in value:
                    condition = FieldCondition(
                        key=field,
                        match=MatchValue(value=item)
                    )
                    conditions.append(condition)
        
        return Filter(must=conditions) if conditions else None