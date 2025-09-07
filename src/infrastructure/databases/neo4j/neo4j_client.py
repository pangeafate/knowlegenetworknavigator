"""
Neo4j MCP client facade for Knowledge Network Navigator.

This module provides a facade that maintains backward compatibility
while delegating to focused, single-responsibility modules.
Following Clean Architecture and Facade pattern.
"""
from typing import Dict, List, Any, Optional, Tuple
import logging
from .exceptions import Neo4jConnectionError, Neo4jQueryError
from .connection_manager import Neo4jConnectionManager
from .query_executor import Neo4jQueryExecutor
from .transaction_manager import Neo4jTransactionManager
from .mcp_integration import register_mcp_functions

logger = logging.getLogger(__name__)


class Neo4jClient:
    """
    Neo4j client facade that maintains backward compatibility.
    
    This facade coordinates between specialized modules:
    - ConnectionManager: Connection lifecycle and validation
    - QueryExecutor: Query execution and performance monitoring  
    - TransactionManager: Transaction handling and health checks
    - McpIntegration: MCP tool registration and management
    """
    
    def __init__(
        self,
        connection_uri: str,
        username: str,
        password: str
    ):
        """
        Initialize Neo4j client with connection parameters.
        
        Args:
            connection_uri: Neo4j connection URI (e.g., bolt://localhost:7687)
            username: Database username
            password: Database password
            
        Raises:
            ValueError: If connection URI is invalid
        """
        # Initialize component modules
        self._connection_manager = Neo4jConnectionManager(connection_uri, username, password)
        self._query_executor = Neo4jQueryExecutor(connection_uri)
        self._transaction_manager = Neo4jTransactionManager(self._query_executor)
        
        logger.info(f"Neo4j client initialized for {connection_uri}")
    
    @property
    def connection_uri(self) -> str:
        """Get connection URI."""
        return self._connection_manager.connection_uri
    
    @property
    def username(self) -> str:
        """Get username."""
        return self._connection_manager.username
    
    @property
    def password(self) -> str:
        """Get password."""
        return self._connection_manager.password
    
    @property
    def _connected(self) -> bool:
        """Get connection state for backward compatibility."""
        return self._connection_manager.is_connected()
    
    def get_schema(self) -> Dict[str, Any]:
        """
        Get Neo4j database schema using MCP tools.
        
        Returns:
            Dictionary containing schema information
            
        Raises:
            Neo4jConnectionError: If connection to database fails
        """
        return self._query_executor.get_schema()
    
    def read_query(
        self,
        query: str,
        params: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Execute a read query using MCP tools.
        
        Args:
            query: Cypher query string
            params: Query parameters dictionary
            
        Returns:
            List of result records
            
        Raises:
            Neo4jQueryError: If query execution fails
        """
        return self._query_executor.execute_read_query(query, params)
    
    def write_query(
        self,
        query: str,
        params: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Execute a write query using MCP tools.
        
        Args:
            query: Cypher query string
            params: Query parameters dictionary
            
        Returns:
            List of result records
            
        Raises:
            Neo4jQueryError: If query execution fails
        """
        return self._query_executor.execute_write_query(query, params)
    
    def execute_transaction(
        self,
        queries: List[Tuple[str, Dict[str, Any]]]
    ) -> bool:
        """
        Execute multiple queries as a transaction.
        
        Args:
            queries: List of (query, params) tuples
            
        Returns:
            True if all queries succeeded
            
        Raises:
            Neo4jQueryError: If any query in transaction fails
        """
        return self._transaction_manager.execute_transaction(queries)
    
    def health_check(self) -> bool:
        """
        Check if Neo4j connection is healthy.
        
        Returns:
            True if connection is healthy, False otherwise
        """
        return self._transaction_manager.health_check()
    
    def close(self) -> None:
        """
        Close Neo4j connection and cleanup resources.
        
        Note: MCP handles connection lifecycle, so this is mainly
        for interface compatibility and internal state tracking.
        """
        self._connection_manager.close()
        logger.info("Neo4j client closed")


# Module-level function exports for backward compatibility
__all__ = [
    'Neo4jClient',
    'Neo4jConnectionError', 
    'Neo4jQueryError',
    'register_mcp_functions'
]