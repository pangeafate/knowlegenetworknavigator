"""
Vector storage package for Knowledge Network Navigator.

This package provides vector storage operations including batch processing,
similarity search, and progress tracking for semantic search functionality.
"""
from .models import (
    SearchResult,
    BatchProgress,
    BatchOperation,
    VectorSearchQuery,
    VectorOperationError
)
from .vector_manager import VectorManager

__all__ = [
    'VectorManager',
    'SearchResult',
    'BatchProgress',
    'BatchOperation', 
    'VectorSearchQuery',
    'VectorOperationError'
]