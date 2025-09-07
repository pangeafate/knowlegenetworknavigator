"""
Qdrant vector repository for Knowledge Network Navigator.

This module provides vector operations for Qdrant including upsert, search,
and retrieval operations for the Knowledge Network Navigator.
"""
from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Tuple, Union
import logging
from qdrant_client import QdrantClient as QdrantPythonClient
from qdrant_client.models import Filter, FieldCondition, MatchValue, PointStruct

from src.infrastructure.databases.qdrant.qdrant_client import QdrantOperationError
from src.infrastructure.databases.qdrant.vector_models import VectorRecord, VectorPayload

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    """
    Search result containing vector match information.
    
    Represents a single result from vector similarity search.
    """
    id: str
    score: float
    payload: Dict[str, Any]
    
    def __lt__(self, other) -> bool:
        """Compare by score for sorting."""
        return self.score < other.score
    
    def __le__(self, other) -> bool:
        """Compare by score for sorting."""
        return self.score <= other.score
    
    def __gt__(self, other) -> bool:
        """Compare by score for sorting."""
        return self.score > other.score
    
    def __ge__(self, other) -> bool:
        """Compare by score for sorting."""
        return self.score >= other.score


class VectorRepository:
    """
    Repository for vector operations in Qdrant.
    
    Provides high-level vector database operations for the Knowledge Network Navigator
    including storage, retrieval, and similarity search.
    """
    
    def __init__(self, client: QdrantPythonClient):
        """
        Initialize vector repository with Qdrant client.
        
        Args:
            client: Connected QdrantPythonClient instance
        """
        self.client = client
    
    def upsert_vector(
        self,
        collection_name: str,
        vector_record: VectorRecord
    ) -> bool:
        """
        Insert or update a single vector record.
        
        Args:
            collection_name: Name of the target collection
            vector_record: VectorRecord to upsert
            
        Returns:
            True if operation successful
            
        Raises:
            QdrantOperationError: If upsert operation fails
        """
        try:
            point = vector_record.to_qdrant_point()
            
            result = self.client.upsert(
                collection_name=collection_name,
                points=[point]
            )
            
            logger.debug(f"Upserted vector {vector_record.id} to {collection_name}")
            return True
            
        except Exception as e:
            error_msg = f"Failed to upsert vector {vector_record.id} to {collection_name}: {e}"
            logger.error(error_msg)
            raise QdrantOperationError(error_msg, operation="upsert_vector")
    
    def upsert_batch_vectors(
        self,
        collection_name: str,
        vector_records: List[VectorRecord]
    ) -> bool:
        """
        Insert or update multiple vector records in batch.
        
        Args:
            collection_name: Name of the target collection
            vector_records: List of VectorRecords to upsert
            
        Returns:
            True if operation successful
            
        Raises:
            QdrantOperationError: If batch upsert fails
        """
        if not vector_records:
            logger.debug("Empty vector list provided, skipping batch upsert")
            return True
            
        try:
            points = [record.to_qdrant_point() for record in vector_records]
            
            result = self.client.upsert(
                collection_name=collection_name,
                points=points
            )
            
            logger.info(f"Batch upserted {len(vector_records)} vectors to {collection_name}")
            return True
            
        except Exception as e:
            error_msg = f"Failed to batch upsert {len(vector_records)} vectors to {collection_name}: {e}"
            logger.error(error_msg)
            raise QdrantOperationError(error_msg, operation="upsert_batch_vectors")
    
    def search_vectors(
        self,
        collection_name: str,
        query_vector: List[float],
        top_k: int = 10,
        payload_filter: Optional[Dict[str, Any]] = None,
        score_threshold: Optional[float] = None
    ) -> List[SearchResult]:
        """
        Search for similar vectors in the collection.
        
        Args:
            collection_name: Name of the collection to search
            query_vector: Query vector for similarity search
            top_k: Number of top results to return
            payload_filter: Optional filter conditions for payload
            score_threshold: Minimum similarity score threshold
            
        Returns:
            List of SearchResult objects sorted by similarity score
            
        Raises:
            QdrantOperationError: If search operation fails
        """
        try:
            search_params = {
                "collection_name": collection_name,
                "query_vector": query_vector,
                "limit": top_k
            }
            
            if payload_filter:
                # Convert simple dict filter to proper Qdrant Filter structure
                conditions = []
                for key, value in payload_filter.items():
                    conditions.append(FieldCondition(key=key, match=MatchValue(value=value)))
                search_params["query_filter"] = Filter(must=conditions)
            
            if score_threshold:
                search_params["score_threshold"] = score_threshold
            
            results = self.client.search(**search_params)
            
            search_results = []
            for result in results:
                search_results.append(SearchResult(
                    id=result.id,
                    score=result.score,
                    payload=result.payload
                ))
            
            logger.debug(f"Found {len(search_results)} similar vectors in {collection_name}")
            return search_results
            
        except Exception as e:
            error_msg = f"Failed to search vectors in {collection_name}: {e}"
            logger.error(error_msg)
            raise QdrantOperationError(error_msg, operation="search_vectors")
    
    def get_vector_by_id(
        self,
        collection_name: str,
        vector_id: str
    ) -> Optional[VectorRecord]:
        """
        Retrieve a specific vector by its ID.
        
        Args:
            collection_name: Name of the collection
            vector_id: ID of the vector to retrieve
            
        Returns:
            VectorRecord if found, None otherwise
        """
        try:
            results = self.client.retrieve(
                collection_name=collection_name,
                ids=[vector_id]
            )
            
            if not results:
                return None
                
            point = results[0]
            payload = VectorPayload.from_dict(point.payload)
            
            return VectorRecord(
                id=point.id,
                vector=point.vector,
                payload=payload
            )
            
        except Exception as e:
            logger.warning(f"Failed to retrieve vector {vector_id} from {collection_name}: {e}")
            return None
    
    def delete_vector(self, collection_name: str, vector_id: str) -> bool:
        """
        Delete a single vector by ID.
        
        Args:
            collection_name: Name of the collection
            vector_id: ID of the vector to delete
            
        Returns:
            True if operation successful
            
        Raises:
            QdrantOperationError: If delete operation fails
        """
        try:
            result = self.client.delete(
                collection_name=collection_name,
                points_selector=[vector_id]
            )
            
            logger.debug(f"Deleted vector {vector_id} from {collection_name}")
            return True
            
        except Exception as e:
            error_msg = f"Failed to delete vector {vector_id} from {collection_name}: {e}"
            logger.error(error_msg)
            raise QdrantOperationError(error_msg, operation="delete_vector")
    
    def delete_batch_vectors(
        self,
        collection_name: str,
        vector_ids: List[str]
    ) -> bool:
        """
        Delete multiple vectors by their IDs.
        
        Args:
            collection_name: Name of the collection
            vector_ids: List of vector IDs to delete
            
        Returns:
            True if operation successful
            
        Raises:
            QdrantOperationError: If batch delete fails
        """
        try:
            result = self.client.delete(
                collection_name=collection_name,
                points_selector=vector_ids
            )
            
            logger.info(f"Batch deleted {len(vector_ids)} vectors from {collection_name}")
            return True
            
        except Exception as e:
            error_msg = f"Failed to batch delete {len(vector_ids)} vectors from {collection_name}: {e}"
            logger.error(error_msg)
            raise QdrantOperationError(error_msg, operation="delete_batch_vectors")
    
    def count_vectors(self, collection_name: str) -> int:
        """
        Get the total number of vectors in a collection.
        
        Args:
            collection_name: Name of the collection
            
        Returns:
            Number of vectors in the collection
        """
        try:
            info = self.client.get_collection(collection_name)
            return info.points_count
            
        except Exception as e:
            logger.warning(f"Failed to count vectors in {collection_name}: {e}")
            return 0
    
    def scroll_vectors(
        self,
        collection_name: str,
        limit: int = 100,
        offset: Optional[str] = None,
        payload_filter: Optional[Dict[str, Any]] = None
    ) -> Tuple[List[VectorRecord], Optional[str]]:
        """
        Scroll through vectors for pagination.
        
        Args:
            collection_name: Name of the collection
            limit: Maximum number of records to return
            offset: Pagination offset token
            payload_filter: Optional filter conditions
            
        Returns:
            Tuple of (vector records, next offset token)
        """
        try:
            scroll_params = {
                "collection_name": collection_name,
                "limit": limit
            }
            
            if offset:
                scroll_params["offset"] = offset
            
            if payload_filter:
                # Convert simple dict filter to proper Qdrant Filter structure
                conditions = []
                for key, value in payload_filter.items():
                    conditions.append(FieldCondition(key=key, match=MatchValue(value=value)))
                scroll_params["scroll_filter"] = Filter(must=conditions)
            
            points, next_offset = self.client.scroll(**scroll_params)
            
            vector_records = []
            for point in points:
                payload = VectorPayload.from_dict(point.payload)
                vector_records.append(VectorRecord(
                    id=point.id,
                    vector=point.vector,
                    payload=payload
                ))
            
            return vector_records, next_offset
            
        except Exception as e:
            logger.error(f"Failed to scroll vectors in {collection_name}: {e}")
            return [], None
    
    def clear_collection(self, collection_name: str) -> bool:
        """
        Remove all vectors from a collection.
        
        Args:
            collection_name: Name of the collection to clear
            
        Returns:
            True if operation successful
            
        Raises:
            QdrantOperationError: If clear operation fails
        """
        try:
            # Get collection info to check if it has points
            info = self.client.get_collection(collection_name)
            if info.points_count == 0:
                logger.info(f"Collection {collection_name} is already empty")
                return True
            
            # Delete all points
            result = self.client.delete(
                collection_name=collection_name,
                points_selector=Filter()  # Empty filter matches all points
            )
            
            logger.info(f"Cleared all vectors from collection {collection_name}")
            return True
            
        except Exception as e:
            error_msg = f"Failed to clear collection {collection_name}: {e}"
            logger.error(error_msg)
            raise QdrantOperationError(error_msg, operation="clear_collection")
    
    def collection_exists(self, collection_name: str) -> bool:
        """
        Check if a collection exists.
        
        Args:
            collection_name: Name of the collection to check
            
        Returns:
            True if collection exists, False otherwise
        """
        try:
            self.client.get_collection(collection_name)
            return True
        except Exception:
            return False