"""
Batch operation models for vector storage in Knowledge Network Navigator.

This module defines data classes for batch processing, progress tracking,
and search query configuration used by the VectorManager.
"""
from dataclasses import dataclass
from typing import Dict, Any, Optional, List, Callable
import logging

logger = logging.getLogger(__name__)


@dataclass
class BatchProgress:
    """
    Progress tracking information for batch operations.
    
    Provides detailed progress information including completion count,
    batch information, and operation type for user feedback.
    """
    
    completed: int
    total: int
    current_batch: int
    total_batches: int
    operation: str
    
    def __post_init__(self):
        """Validate progress information after initialization."""
        if self.completed < 0:
            raise ValueError("Completed count cannot be negative")
        
        if self.total < 0:
            raise ValueError("Total count cannot be negative")
        
        if self.completed > self.total:
            raise ValueError("Completed count cannot exceed total")
        
        if self.current_batch < 0:
            raise ValueError("Current batch cannot be negative")
        
        if self.total_batches < 0:
            raise ValueError("Total batches cannot be negative")
        
        if self.current_batch > self.total_batches:
            raise ValueError("Current batch cannot exceed total batches")
        
        if not self.operation or not self.operation.strip():
            raise ValueError("Operation name cannot be empty")
    
    @property
    def percentage(self) -> float:
        """
        Calculate completion percentage.
        
        Returns:
            Percentage completion (0.0 to 100.0)
        """
        if self.total == 0:
            return 0.0
        return (self.completed / self.total) * 100.0
    
    @property
    def is_complete(self) -> bool:
        """
        Check if operation is complete.
        
        Returns:
            True if all items have been processed
        """
        return self.completed == self.total
    
    @property
    def remaining(self) -> int:
        """
        Get number of remaining items.
        
        Returns:
            Number of items still to be processed
        """
        return self.total - self.completed
    
    def __str__(self) -> str:
        """Return human-readable progress string."""
        return (f"{self.operation}: {self.completed}/{self.total} "
                f"({self.percentage:.1f}%)")


@dataclass
class BatchOperation:
    """
    Configuration for batch processing operations.
    
    Defines batch size, progress callback, and error handling
    strategy for vector storage operations.
    """
    
    batch_size: int = 100
    progress_callback: Optional[Callable] = None
    continue_on_error: bool = False
    max_retries: int = 3
    retry_delay_seconds: float = 1.0
    
    def __post_init__(self):
        """Validate batch operation configuration."""
        if self.batch_size <= 0:
            raise ValueError("Batch size must be positive")
        
        if self.max_retries < 0:
            raise ValueError("Max retries cannot be negative")
        
        if self.retry_delay_seconds < 0:
            raise ValueError("Retry delay cannot be negative")
    
    def should_retry(self, attempt: int) -> bool:
        """
        Check if operation should be retried.
        
        Args:
            attempt: Current attempt number (0-based)
            
        Returns:
            True if should retry, False otherwise
        """
        return attempt < self.max_retries
    
    def calculate_batches(self, total_items: int) -> int:
        """
        Calculate number of batches needed.
        
        Args:
            total_items: Total number of items to process
            
        Returns:
            Number of batches required
        """
        if total_items == 0:
            return 0
        return (total_items + self.batch_size - 1) // self.batch_size
    
    def get_batch_range(self, batch_index: int, total_items: int) -> tuple[int, int]:
        """
        Get start and end indices for a specific batch.
        
        Args:
            batch_index: Index of the batch (0-based)
            total_items: Total number of items
            
        Returns:
            Tuple of (start_index, end_index) for the batch
        """
        start_index = batch_index * self.batch_size
        end_index = min(start_index + self.batch_size, total_items)
        return start_index, end_index
    
    def __str__(self) -> str:
        """Return human-readable string representation."""
        return (f"BatchOperation(batch_size={self.batch_size}, "
                f"max_retries={self.max_retries}, "
                f"continue_on_error={self.continue_on_error})")


@dataclass
class BatchResult:
    """
    Result of a batch storage operation.
    
    Provides information about the success and failure counts
    of a batch operation for VectorManager storage methods.
    """
    
    success: bool = True
    total_processed: int = 0
    failed_count: int = 0
    errors: List[str] = None
    
    def __post_init__(self):
        """Initialize default values after creation."""
        if self.errors is None:
            self.errors = []
        
        # Validate counts
        if self.total_processed < 0:
            raise ValueError("Total processed cannot be negative")
        
        if self.failed_count < 0:
            raise ValueError("Failed count cannot be negative")
        
        if self.failed_count > self.total_processed:
            raise ValueError("Failed count cannot exceed total processed")
    
    @property
    def success_count(self) -> int:
        """Get the number of successfully processed items."""
        return self.total_processed - self.failed_count
    
    @property
    def success_rate(self) -> float:
        """Get the success rate as a percentage."""
        if self.total_processed == 0:
            return 100.0
        return (self.success_count / self.total_processed) * 100.0
    
    def add_error(self, error_message: str) -> None:
        """Add an error message to the result."""
        self.errors.append(error_message)
        self.failed_count += 1
        self.success = self.failed_count == 0
    
    def __str__(self) -> str:
        """Return human-readable string representation."""
        return (f"BatchResult(success={self.success}, "
                f"processed={self.total_processed}, "
                f"failed={self.failed_count}, "
                f"success_rate={self.success_rate:.1f}%)")