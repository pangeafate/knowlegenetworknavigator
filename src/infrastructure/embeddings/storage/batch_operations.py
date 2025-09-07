"""
Batch operations module for VectorManager.

This module provides internal batch processing functionality including
retry logic, progress tracking, and error handling for vector storage.
"""
import logging
import time
from typing import List
from qdrant_client.models import PointStruct

from .batch_models import BatchOperation, BatchProgress
from .search_models import VectorOperationError

logger = logging.getLogger(__name__)


class BatchProcessor:
    """
    Internal batch processing handler for vector operations.
    
    Handles batch upsert operations with retry logic and progress tracking.
    """
    
    def __init__(self, qdrant_client):
        """
        Initialize batch processor with Qdrant client.
        
        Args:
            qdrant_client: Connected Qdrant client instance
        """
        self.qdrant_client = qdrant_client
    
    def process_vectors_batch(
        self,
        vectors: List,
        collection: str,
        operation_name: str,
        batch_operation: BatchOperation
    ) -> bool:
        """
        Process vectors in batches with retry logic and progress tracking.
        
        Args:
            vectors: List of vector records to store
            collection: Target collection name
            operation_name: Name of operation for progress tracking
            batch_operation: Batch operation configuration
            
        Returns:
            True if all vectors processed successfully
            
        Raises:
            VectorOperationError: If batch operation fails
        """
        total_vectors = len(vectors)
        total_batches = batch_operation.calculate_batches(total_vectors)
        completed_count = 0
        
        logger.info(f"Processing {total_vectors} vectors in {total_batches} batches")
        
        for batch_index in range(total_batches):
            start_idx, end_idx = batch_operation.get_batch_range(batch_index, total_vectors)
            batch_vectors = vectors[start_idx:end_idx]
            
            # Convert to Qdrant points
            points = [vector.to_qdrant_point() for vector in batch_vectors]
            
            # Attempt batch upsert with retry logic
            success = self._process_single_batch(
                points=points,
                collection=collection,
                batch_index=batch_index,
                batch_operation=batch_operation
            )
            
            if not success and not batch_operation.continue_on_error:
                raise VectorOperationError(
                    f"Failed to process batch {batch_index + 1} after {batch_operation.max_retries} retries",
                    operation=operation_name
                )
            
            # Update progress
            if success:
                completed_count += len(batch_vectors)
            
            if batch_operation.progress_callback:
                progress = BatchProgress(
                    completed=completed_count,
                    total=total_vectors,
                    current_batch=batch_index + 1,
                    total_batches=total_batches,
                    operation=operation_name
                )
                batch_operation.progress_callback(progress)
        
        logger.info(f"Successfully processed {completed_count}/{total_vectors} vectors")
        return True
    
    def _process_single_batch(
        self,
        points: List[PointStruct],
        collection: str,
        batch_index: int,
        batch_operation: BatchOperation
    ) -> bool:
        """
        Process a single batch with retry logic.
        
        Args:
            points: Qdrant points to upsert
            collection: Target collection name
            batch_index: Index of current batch
            batch_operation: Batch operation configuration
            
        Returns:
            True if batch processed successfully
        """
        for attempt in range(batch_operation.max_retries + 1):
            try:
                self.qdrant_client.upsert(
                    collection_name=collection,
                    points=points
                )
                return True
                
            except Exception as e:
                if attempt < batch_operation.max_retries:
                    logger.warning(f"Batch {batch_index + 1} attempt {attempt + 1} failed, retrying: {e}")
                    time.sleep(batch_operation.retry_delay_seconds)
                else:
                    if batch_operation.continue_on_error:
                        logger.error(f"Batch {batch_index + 1} failed after all retries, continuing: {e}")
                        return False
                    else:
                        raise e
        
        return False