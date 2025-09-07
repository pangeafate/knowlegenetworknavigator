"""
Search models for vector operations in Knowledge Network Navigator.

This module defines data classes for search results and search queries
used by the VectorManager for semantic search operations.
"""
from dataclasses import dataclass
from typing import Dict, Any, Optional, List
import logging

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    """
    Result from a vector similarity search operation.
    
    Contains the matched vector ID, similarity score, payload data,
    and collection information for processing search results.
    Supports both 'payload' and 'metadata' patterns for compatibility.
    """
    
    id: str
    score: float
    payload: Dict[str, Any] = None
    collection: str = ""
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        """Validate search result after initialization."""
        if not self.id or not self.id.strip():
            raise ValueError("Search result ID cannot be empty")
        
        if not (0.0 <= self.score <= 1.0):
            raise ValueError("Search score must be between 0.0 and 1.0")
        
        # Handle both payload and metadata patterns
        if self.metadata is not None and self.payload is None:
            # Using metadata pattern - create payload for backward compatibility
            self.payload = self.metadata
        elif self.payload is not None and self.metadata is None:
            # Using payload pattern - create metadata for test compatibility
            self.metadata = self.payload
        elif self.payload is None and self.metadata is None:
            # Neither provided - initialize both
            self.payload = {}
            self.metadata = {}
        else:
            # Both provided - keep them synchronized
            if self.payload != self.metadata:
                # If they differ, payload takes precedence for backward compatibility
                self.metadata = self.payload
        
        # Collection can be optional for some use cases (like tests)
        if not self.collection:
            self.collection = ""
    
    def get_metadata(self, key: str, default: Any = None) -> Any:
        """
        Get metadata value from payload.
        
        Args:
            key: Metadata key to retrieve
            default: Default value if key not found
            
        Returns:
            Metadata value or default
        """
        return self.payload.get(key, default)
    
    def has_metadata(self, key: str) -> bool:
        """
        Check if metadata key exists in payload.
        
        Args:
            key: Metadata key to check
            
        Returns:
            True if key exists in payload
        """
        return key in self.payload
    
    def __str__(self) -> str:
        """Return human-readable string representation."""
        return f"SearchResult(id={self.id}, score={self.score:.3f}, collection={self.collection})"
    
    def __repr__(self) -> str:
        """Return detailed string representation for debugging."""
        return (f"SearchResult(id='{self.id}', score={self.score}, "
                f"collection='{self.collection}', payload={self.payload})")


@dataclass
class VectorSearchQuery:
    """
    Configuration for vector similarity search queries.
    
    Encapsulates search parameters including vector, filters,
    and result limits for semantic search operations.
    """
    
    vector: List[float]
    collection: str
    limit: int = 10
    filter_criteria: Optional[Dict[str, Any]] = None
    score_threshold: Optional[float] = None
    include_payload: bool = True
    include_vectors: bool = False
    
    def __post_init__(self):
        """Validate search query parameters."""
        if not self.vector:
            raise ValueError("Query vector cannot be empty")
        
        if len(self.vector) != 768:
            raise ValueError("Vector must be 768-dimensional")
        
        if not all(isinstance(x, (int, float)) for x in self.vector):
            raise ValueError("Vector must contain only numeric values")
        
        if not self.collection or not self.collection.strip():
            raise ValueError("Collection name cannot be empty")
        
        valid_collections = ["messages", "persons", "threads"]
        if self.collection not in valid_collections:
            raise ValueError(f"Collection must be one of: {valid_collections}")
        
        if self.limit <= 0:
            raise ValueError("Search limit must be positive")
        
        if self.score_threshold is not None:
            if not (0.0 <= self.score_threshold <= 1.0):
                raise ValueError("Score threshold must be between 0.0 and 1.0")
    
    def has_filters(self) -> bool:
        """
        Check if search query has filter criteria.
        
        Returns:
            True if filter criteria are specified
        """
        return self.filter_criteria is not None and len(self.filter_criteria) > 0
    
    def has_score_threshold(self) -> bool:
        """
        Check if search query has score threshold.
        
        Returns:
            True if score threshold is specified
        """
        return self.score_threshold is not None
    
    def __str__(self) -> str:
        """Return human-readable string representation."""
        return (f"VectorSearchQuery(collection={self.collection}, limit={self.limit}, "
                f"filters={bool(self.has_filters())}, "
                f"threshold={self.score_threshold})")


@dataclass  
class VectorSearchResult:
    """
    Result from a vector search operation with metadata.
    
    Similar to SearchResult but uses 'metadata' instead of 'payload' 
    to match test expectations and provide simpler interface.
    """
    
    id: str
    score: float
    metadata: Dict[str, Any]
    
    def __post_init__(self):
        """Validate search result after initialization."""
        if not self.id or not self.id.strip():
            raise ValueError("Search result ID cannot be empty")
        
        if not (0.0 <= self.score <= 1.0):
            raise ValueError("Search score must be between 0.0 and 1.0")
        
        if self.metadata is None:
            self.metadata = {}
    
    def get_metadata(self, key: str, default: Any = None) -> Any:
        """
        Get metadata value.
        
        Args:
            key: Metadata key to retrieve
            default: Default value if key not found
            
        Returns:
            Metadata value or default
        """
        return self.metadata.get(key, default)
    
    def has_metadata(self, key: str) -> bool:
        """
        Check if metadata key exists.
        
        Args:
            key: Metadata key to check
            
        Returns:
            True if key exists in metadata
        """
        return key in self.metadata
    
    def __str__(self) -> str:
        """Return human-readable string representation."""
        return f"VectorSearchResult(id={self.id}, score={self.score:.3f})"
    
    def __repr__(self) -> str:
        """Return detailed string representation for debugging."""
        return (f"VectorSearchResult(id='{self.id}', score={self.score}, "
                f"metadata={self.metadata})")


class VectorOperationError(Exception):
    """
    Exception raised when vector operations fail.
    
    Provides specific error information for vector storage and retrieval
    operations with operation context and cause details.
    """
    
    def __init__(self, message: str, operation: Optional[str] = None, cause: Optional[Exception] = None):
        """
        Initialize vector operation error.
        
        Args:
            message: Error description
            operation: Name of the failed operation
            cause: Original exception that caused this error
        """
        super().__init__(message)
        self.operation = operation
        self.cause = cause
    
    def __str__(self) -> str:
        """Return formatted error message."""
        base_msg = super().__str__()
        if self.operation:
            base_msg = f"[{self.operation}] {base_msg}"
        if self.cause:
            base_msg = f"{base_msg} (caused by: {self.cause})"
        return base_msg