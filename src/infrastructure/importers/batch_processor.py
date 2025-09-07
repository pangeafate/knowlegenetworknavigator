"""
Batch processor for efficient data import operations.

This module provides batch processing capabilities to optimize
import performance by grouping operations and managing memory usage
efficiently during large data imports.
"""
import logging
from dataclasses import dataclass
from typing import List, TypeVar, Generic, Callable, Optional, Iterator
import time

logger = logging.getLogger(__name__)

T = TypeVar('T')


@dataclass
class BatchProcessorConfig:
    """Configuration for batch processor."""
    batch_size: int = 1000
    max_memory_mb: int = 100  
    enable_progress: bool = True
    retry_failed_batches: bool = True
    max_retries: int = 3


@dataclass
class BatchResult:
    """Result of batch processing operation."""
    total_processed: int = 0
    successful: int = 0
    failed: int = 0
    processing_time_seconds: float = 0.0
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate as percentage."""
        if self.total_processed == 0:
            return 100.0
        return (self.successful / self.total_processed) * 100.0


class BatchProcessor(Generic[T]):
    """
    Generic batch processor for efficient data processing.
    
    Handles batching, memory management, and progress tracking
    for large-scale data import operations.
    """
    
    def __init__(self, config: Optional[BatchProcessorConfig] = None):
        """
        Initialize batch processor.
        
        Args:
            config: BatchProcessorConfig with processing parameters
        """
        self.config = config or BatchProcessorConfig()
        logger.info(f"BatchProcessor initialized with batch_size={self.config.batch_size}")

    def process_batches(
        self,
        items: List[T],
        processor_func: Callable[[List[T]], int],
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> BatchResult:
        """
        Process items in batches using the provided processor function.
        
        Args:
            items: List of items to process
            processor_func: Function that processes a batch and returns success count
            progress_callback: Optional callback for progress updates
            
        Returns:
            BatchResult with processing statistics
        """
        start_time = time.time()
        result = BatchResult(total_processed=len(items))
        
        if not items:
            return result
            
        batches = self._create_batches(items)
        
        if progress_callback:
            progress_callback(0, len(items))
        
        processed_count = 0
        
        for batch in batches:
            try:
                success_count = processor_func(batch)
                result.successful += success_count
                result.failed += len(batch) - success_count
                
                processed_count += len(batch)
                
                if progress_callback and self.config.enable_progress:
                    progress_callback(processed_count, len(items))
                    
            except Exception as e:
                logger.error(f"Batch processing failed: {e}")
                result.failed += len(batch)
                processed_count += len(batch)
        
        result.processing_time_seconds = time.time() - start_time
        
        logger.info(
            f"Batch processing completed: {result.successful}/{result.total_processed} "
            f"successful ({result.success_rate:.1f}%) in {result.processing_time_seconds:.2f}s"
        )
        
        return result

    def _create_batches(self, items: List[T]) -> Iterator[List[T]]:
        """
        Split items into batches of configured size.
        
        Args:
            items: List of items to batch
            
        Yields:
            Batches of items
        """
        for i in range(0, len(items), self.config.batch_size):
            yield items[i:i + self.config.batch_size]

    def estimate_memory_usage(self, sample_item: T, item_count: int) -> float:
        """
        Estimate memory usage for processing given number of items.
        
        Args:
            sample_item: Sample item to estimate size
            item_count: Number of items to process
            
        Returns:
            Estimated memory usage in MB
        """
        import sys
        
        item_size_bytes = sys.getsizeof(sample_item)
        batch_memory_mb = (item_size_bytes * self.config.batch_size) / (1024 * 1024)
        
        return batch_memory_mb

    def optimize_batch_size(self, sample_item: T) -> int:
        """
        Optimize batch size based on memory constraints.
        
        Args:
            sample_item: Sample item to estimate size
            
        Returns:
            Optimized batch size
        """
        import sys
        
        item_size_bytes = sys.getsizeof(sample_item)
        max_items_per_batch = int(
            (self.config.max_memory_mb * 1024 * 1024) / item_size_bytes
        )
        
        # Use the smaller of configured batch size or memory-constrained size
        optimized_size = min(self.config.batch_size, max_items_per_batch)
        
        if optimized_size != self.config.batch_size:
            logger.info(f"Batch size optimized from {self.config.batch_size} to {optimized_size} for memory constraints")
            self.config.batch_size = optimized_size
            
        return optimized_size