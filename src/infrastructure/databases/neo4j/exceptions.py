"""
Neo4j client exceptions.

This module contains custom exception classes for Neo4j operations.
Following Single Responsibility Principle - only exception definitions.
"""
from typing import Optional


class Neo4jConnectionError(Exception):
    """Exception raised when Neo4j connection fails."""
    
    def __init__(self, message: str, cause: Optional[Exception] = None):
        super().__init__(message)
        self.cause = cause


class Neo4jQueryError(Exception):
    """Exception raised when Neo4j query execution fails."""
    
    def __init__(self, message: str, query: Optional[str] = None):
        super().__init__(message)
        self.query = query