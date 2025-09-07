"""
VectorManager for efficient Qdrant vector operations in Knowledge Network Navigator.

This module provides high-level vector storage and retrieval operations
with batch processing, progress tracking, and error handling for semantic search.
"""
import logging
import time
from typing import List, Optional, Callable, Dict, Any

from src.infrastructure.databases.qdrant.qdrant_client import QdrantClient
from src.infrastructure.databases.qdrant.vector_models import (
    MessageVector, PersonVector, ThreadVector
)
from .models import BatchOperation, SearchResult, VectorOperationError, BatchResult
from .batch_operations import BatchProcessor
from .search_operations import SearchProcessor
from src.application.utils import get_enhanced_logger, PerformanceMetrics, DataSource

logger = logging.getLogger(__name__)


class VectorManager:
    """
    High-level vector storage and retrieval manager.
    
    Provides efficient batch operations, similarity search, and progress
    tracking for vector embeddings stored in Qdrant database.
    """
    
    def __init__(
        self, 
        client: QdrantClient,
        default_batch_size: int = 100,
        default_max_retries: int = 3
    ):
        """
        Initialize VectorManager with Qdrant client.
        
        Args:
            client: Connected QdrantClient instance
            default_batch_size: Default size for batch operations
            default_max_retries: Default number of operation retries
            
        Raises:
            ValueError: If client is None
            VectorOperationError: If client is not connected
        """
        if client is None:
            raise ValueError("QdrantClient cannot be None")
        
        if not client.is_connected:
            raise VectorOperationError(
                "Client is not connected to Qdrant server",
                operation="initialization"
            )
        
        self.client = client
        self._batch_size = default_batch_size
        self.batch_size = default_batch_size  # Keep backward compatibility
        self.max_retries = default_max_retries
        self._ready = True
        
        # Collection names for configuration access
        self._message_collection = "messages"
        self._person_collection = "persons" 
        self._thread_collection = "threads"
        
        self.enhanced_logger = get_enhanced_logger(__name__)
        
        # Initialize operation processors
        qdrant_client = self.client.get_client()
        self.batch_processor = BatchProcessor(qdrant_client)
        self.search_processor = SearchProcessor(qdrant_client)
        
        logger.info("VectorManager initialized successfully")
    
    @property
    def is_ready(self) -> bool:
        """Check if VectorManager is ready for operations."""
        return self._ready and self.client.is_connected
    
    def health_check(self) -> bool:
        """
        Perform health check on VectorManager and underlying connections.
        
        Returns:
            True if all systems are healthy, False otherwise
        """
        try:
            if not self.client.is_connected:
                logger.warning("Health check failed: Client not connected")
                return False
            
            # Test client connection by getting collections
            qdrant_client = self.client.get_client()
            qdrant_client.get_collections()
            
            logger.info("Health check passed: All systems healthy")
            return True
        except Exception as e:
            logger.warning(f"Health check failed: {e}")
            return False
    
    def cleanup(self) -> None:
        """
        Clean up VectorManager resources and mark as not ready.
        
        This method marks the manager as not ready but preserves the client
        reference for potential reconnection.
        """
        logger.info("Cleaning up VectorManager resources")
        self._ready = False
        logger.info("VectorManager cleanup completed")
    
    def _validate_ready_state(self) -> None:
        """Validate that VectorManager is ready for operations."""
        if not self.is_ready:
            raise VectorOperationError(
                "VectorManager is not ready for operations",
                operation="ready_state_validation"
            )
    
    def store_message_embeddings(
        self,
        embeddings: List[MessageVector],
        progress_callback: Optional[Callable] = None
    ) -> bool:
        """
        Store message embeddings in batch with progress tracking.
        
        Args:
            embeddings: List of MessageVector objects to store
            progress_callback: Optional callback for progress updates
            
        Returns:
            True if all embeddings stored successfully
            
        Raises:
            VectorOperationError: If storage operation fails
        """
        self._validate_ready_state()
        
        context = self.enhanced_logger.log_operation_start(
            'store_message_embeddings',
            parameters={'embedding_count': len(embeddings), 'batch_size': self.batch_size}
        )
        
        if not embeddings:
            self.enhanced_logger.log_operation_success(
                context, result_summary={'stored_count': 0, 'data_source': 'empty_input'}
            )
            return True
        
        # Analyze vector data quality
        sample_vector = embeddings[0] if embeddings else None
        vector_dimensions = len(sample_vector.vector_embedding) if sample_vector and sample_vector.vector_embedding else 0
        
        # Log detailed vector operation
        self.enhanced_logger.log_vector_operation(
            operation='batch_store',
            collection='messages',
            vector_count=len(embeddings),
            vector_dimensions=vector_dimensions,
            actual_payload={
                'sample_message_id': sample_vector.message_id if sample_vector else None,
                'sample_content': sample_vector.content[:50] + '...' if sample_vector and len(sample_vector.content) > 50 else sample_vector.content if sample_vector else None
            }
        )
        
        try:
            start_time = time.time()
            batch_operation = BatchOperation(
                batch_size=self.batch_size,
                progress_callback=progress_callback,
                max_retries=self.max_retries
            )
            
            result = self.batch_processor.process_vectors_batch(
                vectors=[msg.to_vector_record() for msg in embeddings],
                collection="messages",
                operation_name="storing_messages",
                batch_operation=batch_operation
            )
            
            duration_ms = (time.time() - start_time) * 1000
            
            self.enhanced_logger.log_operation_success(
                context,
                result_summary={
                    'stored_count': len(embeddings) if result else 0,
                    'data_source': 'qdrant_storage',
                    'batch_processed': True
                },
                performance_metrics=PerformanceMetrics(
                    duration_ms=duration_ms,
                    memory_usage_mb=self.enhanced_logger._get_memory_usage()
                )
            )
            
            return result
            
        except Exception as e:
            self.enhanced_logger.log_operation_failure(context, e, {
                'embedding_count': len(embeddings),
                'batch_size': self.batch_size,
                'collection': 'messages'
            })
            raise VectorOperationError(
                f"Failed to store message embeddings: {e}",
                operation="store_message_embeddings",
                cause=e
            )
    
    def store_person_profiles(
        self,
        profiles: List[PersonVector],
        progress_callback: Optional[Callable] = None
    ) -> BatchResult:
        """
        Store person profile vectors in batch with progress tracking.
        
        Args:
            profiles: List of PersonVector objects to store
            progress_callback: Optional callback for progress updates
            
        Returns:
            BatchResult indicating success and processing counts
            
        Raises:
            VectorOperationError: If storage operation fails
            ValueError: If profiles is None
        """
        if profiles is None:
            raise ValueError("Persons cannot be None")
        
        if not profiles:
            logger.info("No person profiles to store")
            return BatchResult(success=True, total_processed=0, failed_count=0)
        
        logger.info(f"Starting storage of {len(profiles)} person profiles")
        
        try:
            batch_operation = BatchOperation(
                batch_size=self.batch_size,
                progress_callback=progress_callback,
                max_retries=self.max_retries
            )
            
            success = self.batch_processor.process_vectors_batch(
                vectors=[profile.to_vector_record() for profile in profiles],
                collection="persons",
                operation_name="storing_profiles",
                batch_operation=batch_operation
            )
            
            return BatchResult(
                success=success,
                total_processed=len(profiles),
                failed_count=0 if success else len(profiles)
            )
            
        except Exception as e:
            error_msg = f"Failed to store person profiles: {e}"
            logger.error(error_msg)
            raise VectorOperationError(
                error_msg,
                operation="store_person_profiles",
                cause=e
            )
    
    def store_thread_embeddings(
        self,
        embeddings: List[ThreadVector],
        progress_callback: Optional[Callable] = None
    ) -> BatchResult:
        """
        Store thread embeddings in batch with progress tracking.
        
        Args:
            embeddings: List of ThreadVector objects to store
            progress_callback: Optional callback for progress updates
            
        Returns:
            BatchResult indicating success and processing counts
            
        Raises:
            VectorOperationError: If storage operation fails
            ValueError: If embeddings is None or contains invalid data
        """
        if embeddings is None:
            raise ValueError("Threads cannot be None")
        
        if not embeddings:
            logger.info("No thread embeddings to store")
            return BatchResult(success=True, total_processed=0, failed_count=0)
        
        logger.info(f"Starting storage of {len(embeddings)} thread embeddings")
        
        # Validate thread vectors before processing
        for thread in embeddings:
            if not thread.thread_id or not thread.thread_id.strip():
                raise ValueError("Thread ID cannot be empty")
        
        try:
            batch_operation = BatchOperation(
                batch_size=self.batch_size,
                progress_callback=progress_callback,
                max_retries=self.max_retries
            )
            
            success = self.batch_processor.process_vectors_batch(
                vectors=[thread.to_vector_record() for thread in embeddings],
                collection="threads",
                operation_name="storing_threads",
                batch_operation=batch_operation
            )
            
            return BatchResult(
                success=success,
                total_processed=len(embeddings),
                failed_count=0 if success else len(embeddings)
            )
            
        except Exception as e:
            error_msg = f"Failed to store thread embeddings: {e}"
            logger.error(error_msg)
            raise VectorOperationError(
                error_msg,
                operation="store_thread_embeddings",
                cause=e
            )
    
    def search_similar(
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
        return self.search_processor.perform_similarity_search(
            vector=vector,
            collection=collection,
            limit=limit,
            filter_criteria=filter_criteria,
            score_threshold=score_threshold
        )
    
    def search_similar_messages(
        self,
        vector: List[float],
        limit: int = 10,
        metadata_filter: Optional[Dict[str, Any]] = None,
        score_threshold: Optional[float] = None
    ) -> List[SearchResult]:
        """
        Search for similar messages in the message collection.
        
        Args:
            vector: Query vector for similarity search
            limit: Maximum number of results to return
            metadata_filter: Optional metadata filters to apply
            score_threshold: Optional minimum similarity score threshold
            
        Returns:
            List of SearchResult objects ordered by similarity score
            
        Raises:
            ValueError: If parameters are invalid
            VectorOperationError: If search operation fails
        """
        self._validate_search_input(vector, limit)
        
        return self.search_similar(
            vector=vector,
            collection=self._message_collection,
            limit=limit,
            filter_criteria=metadata_filter,
            score_threshold=score_threshold
        )
    
    def search_similar_persons(
        self,
        vector: List[float],
        limit: int = 10,
        metadata_filter: Optional[Dict[str, Any]] = None,
        score_threshold: Optional[float] = None
    ) -> List[SearchResult]:
        """
        Search for similar persons in the person collection.
        
        Args:
            vector: Query vector for similarity search
            limit: Maximum number of results to return
            metadata_filter: Optional metadata filters to apply
            score_threshold: Optional minimum similarity score threshold
            
        Returns:
            List of SearchResult objects ordered by similarity score
            
        Raises:
            ValueError: If parameters are invalid
            VectorOperationError: If search operation fails
        """
        self._validate_search_input(vector, limit)
        
        return self.search_similar(
            vector=vector,
            collection=self._person_collection,
            limit=limit,
            filter_criteria=metadata_filter,
            score_threshold=score_threshold
        )
    
    def search_similar_threads(
        self,
        vector: List[float],
        limit: int = 10,
        metadata_filter: Optional[Dict[str, Any]] = None,
        score_threshold: Optional[float] = None
    ) -> List[SearchResult]:
        """
        Search for similar threads in the thread collection.
        
        Args:
            vector: Query vector for similarity search
            limit: Maximum number of results to return
            metadata_filter: Optional metadata filters to apply
            score_threshold: Optional minimum similarity score threshold
            
        Returns:
            List of SearchResult objects ordered by similarity score
            
        Raises:
            ValueError: If parameters are invalid
            VectorOperationError: If search operation fails
        """
        self._validate_search_input(vector, limit)
        
        return self.search_similar(
            vector=vector,
            collection=self._thread_collection,
            limit=limit,
            filter_criteria=metadata_filter,
            score_threshold=score_threshold
        )
    
    def _validate_search_input(self, vector: List[float], limit: int) -> None:
        """
        Validate search input parameters.
        
        Args:
            vector: Query vector to validate
            limit: Limit parameter to validate
            
        Raises:
            ValueError: If any parameter is invalid
        """
        if vector is None:
            raise ValueError("Query vector cannot be None")
        
        if not isinstance(vector, list):
            raise ValueError("Query vector must be a list")
        
        if len(vector) != 768:  # Standard embedding dimension
            raise ValueError("Invalid vector dimensions")
        
        if limit <= 0:
            raise ValueError("Limit must be positive")