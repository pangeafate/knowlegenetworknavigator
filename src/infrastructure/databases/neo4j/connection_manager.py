"""
Neo4j connection management.

This module handles connection validation, state tracking, and lifecycle management
for Neo4j database connections. Following Single Responsibility Principle.
"""
from typing import Optional
from urllib.parse import urlparse
import logging

logger = logging.getLogger(__name__)


class Neo4jConnectionManager:
    """
    Manages Neo4j connection parameters and lifecycle.
    
    Responsibilities:
    - Connection URI validation
    - Connection state tracking
    - Connection parameter management
    """
    
    def __init__(self, connection_uri: str, username: str, password: str):
        """
        Initialize connection manager with parameters.
        
        Args:
            connection_uri: Neo4j connection URI (e.g., bolt://localhost:7687)
            username: Database username
            password: Database password
            
        Raises:
            ValueError: If connection URI is invalid
        """
        self._validate_connection_uri(connection_uri)
        
        self.connection_uri = connection_uri
        self.username = username
        self.password = password
        self._connected = False
        
        logger.info(f"Neo4j connection manager initialized for {connection_uri}")
    
    def _validate_connection_uri(self, uri: str) -> None:
        """
        Validate Neo4j connection URI format.
        
        Args:
            uri: Connection URI to validate
            
        Raises:
            ValueError: If URI format is invalid
        """
        try:
            parsed = urlparse(uri)
            if not parsed.scheme or not parsed.hostname:
                raise ValueError(f"Invalid Neo4j URI format: {uri}")
            if parsed.scheme not in ['bolt', 'neo4j', 'bolt+s', 'neo4j+s']:
                raise ValueError(f"Unsupported scheme in URI: {parsed.scheme}")
        except Exception as e:
            raise ValueError(f"Invalid connection URI: {uri}") from e
    
    def is_connected(self) -> bool:
        """Check if connection is currently active."""
        return self._connected
    
    def mark_connected(self) -> None:
        """Mark connection as active."""
        self._connected = True
        logger.debug("Connection marked as active")
    
    def mark_disconnected(self) -> None:
        """Mark connection as inactive."""
        self._connected = False
        logger.debug("Connection marked as inactive")
    
    def close(self) -> None:
        """
        Close connection and cleanup resources.
        
        Note: MCP handles connection lifecycle, so this is mainly
        for interface compatibility and internal state tracking.
        """
        self.mark_disconnected()
        logger.info("Neo4j connection manager closed")