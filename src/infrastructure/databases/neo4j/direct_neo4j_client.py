"""
Direct Neo4j client using neo4j-driver package.

Replaces MCP-based Neo4j integration with direct database connection.
This enables the Flask web server to access real Neo4j data without 
depending on Claude's runtime context.
"""
from typing import Dict, List, Any, Optional
from urllib.parse import urlparse
import logging
from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable, AuthError, ConfigurationError

logger = logging.getLogger(__name__)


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


class DirectNeo4jClient:
    """
    Direct Neo4j client using neo4j-driver package.
    
    Provides database access without MCP dependencies, enabling
    real data access from Flask web server and other contexts.
    """
    
    def __init__(
        self,
        uri: str,
        username: str,
        password: str,
        max_connection_lifetime: int = 3600,
        max_connection_pool_size: int = 50,
        connection_timeout: int = 30
    ):
        """
        Initialize direct Neo4j client with connection parameters.
        
        Args:
            uri: Neo4j connection URI (e.g., bolt://localhost:7687)
            username: Database username
            password: Database password
            max_connection_lifetime: Max connection lifetime in seconds
            max_connection_pool_size: Max connections in pool
            connection_timeout: Connection timeout in seconds
            
        Raises:
            ValueError: If connection URI is invalid
            Neo4jConnectionError: If connection cannot be established
        """
        self._validate_connection_uri(uri)
        
        self.connection_uri = uri
        self.username = username
        self.password = password
        
        try:
            # Initialize Neo4j driver with connection pooling
            self.driver = GraphDatabase.driver(
                uri,
                auth=(username, password),
                max_connection_lifetime=max_connection_lifetime,
                max_connection_pool_size=max_connection_pool_size,
                connection_timeout=connection_timeout
            )
            
            logger.info(f"DirectNeo4jClient initialized for {uri}")
            
        except (ServiceUnavailable, AuthError, ConfigurationError) as e:
            logger.error(f"Failed to initialize Neo4j driver: {e}")
            raise Neo4jConnectionError(
                f"Failed to connect to Neo4j at {uri}: {e}",
                cause=e
            )
    
    def _validate_connection_uri(self, uri: str) -> None:
        """Validate Neo4j connection URI format."""
        if not uri:
            raise ValueError("Connection URI cannot be empty")
            
        try:
            parsed = urlparse(uri)
            if not parsed.scheme or not parsed.hostname:
                raise ValueError(f"Invalid Neo4j URI format: {uri}")
            if parsed.scheme not in ['bolt', 'neo4j', 'bolt+s', 'neo4j+s']:
                raise ValueError(f"Unsupported scheme in URI: {parsed.scheme}")
        except Exception as e:
            if isinstance(e, ValueError):
                raise
            raise ValueError(f"Invalid connection URI: {uri}") from e
    
    def read_query(
        self,
        query: str,
        params: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Execute a read query against Neo4j.
        
        Args:
            query: Cypher query string
            params: Query parameters dictionary
            
        Returns:
            List of result records as dictionaries
            
        Raises:
            Neo4jQueryError: If query execution fails
            Neo4jConnectionError: If database connection fails
        """
        if not query or not query.strip():
            raise ValueError("Query cannot be empty")
            
        if params is None:
            params = {}
        
        try:
            with self.driver.session() as session:
                result = session.run(query, params)
                return result.data()
                
        except ServiceUnavailable as e:
            logger.error(f"Neo4j connection unavailable: {e}")
            raise Neo4jConnectionError(
                f"Database connection unavailable: {e}",
                cause=e
            )
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            raise Neo4jQueryError(
                f"Failed to execute query: {e}",
                query=query
            )
    
    def write_query(
        self,
        query: str,
        params: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Execute a write query against Neo4j.
        
        Args:
            query: Cypher query string
            params: Query parameters dictionary
            
        Returns:
            List of result records as dictionaries
            
        Raises:
            Neo4jQueryError: If query execution fails
            Neo4jConnectionError: If database connection fails
        """
        if not query or not query.strip():
            raise ValueError("Query cannot be empty")
            
        if params is None:
            params = {}
        
        try:
            with self.driver.session() as session:
                result = session.run(query, params)
                return result.data()
                
        except ServiceUnavailable as e:
            logger.error(f"Neo4j connection unavailable: {e}")
            raise Neo4jConnectionError(
                f"Database connection unavailable: {e}",
                cause=e
            )
        except Exception as e:
            logger.error(f"Write query execution failed: {e}")
            raise Neo4jQueryError(
                f"Failed to execute write query: {e}",
                query=query
            )
    
    def get_schema(self) -> Dict[str, Any]:
        """
        Get Neo4j database schema information using direct queries.
        
        Returns:
            Dictionary containing node labels and relationship types
            
        Raises:
            Neo4jConnectionError: If connection to database fails
        """
        try:
            # Get node labels
            label_result = self.read_query("""
                CALL db.labels() YIELD label
                RETURN collect(label) as labels
            """)
            labels = label_result[0]['labels'] if label_result else []
            
            # Get relationship types
            rel_result = self.read_query("""
                CALL db.relationshipTypes() YIELD relationshipType
                RETURN collect(relationshipType) as types
            """)
            relationship_types = rel_result[0]['types'] if rel_result else []
            
            return {
                'nodes': [{'label': label} for label in labels],
                'relationships': [{'type': rel_type} for rel_type in relationship_types]
            }
            
        except Exception as e:
            logger.error(f"Failed to retrieve schema: {e}")
            raise Neo4jConnectionError(
                f"Failed to retrieve schema from Neo4j: {e}",
                cause=e
            )
    
    def health_check(self) -> bool:
        """
        Check if Neo4j connection is healthy.
        
        Returns:
            True if connection is healthy, False otherwise
        """
        try:
            result = self.read_query("RETURN 1 as result")
            return len(result) == 1 and result[0].get("result") == 1
            
        except Exception as e:
            logger.warning(f"Health check failed: {e}")
            return False
    
    def close(self) -> None:
        """
        Close Neo4j connection and cleanup resources.
        """
        try:
            if hasattr(self, 'driver') and self.driver:
                self.driver.close()
                logger.info("Neo4j driver connection closed")
        except Exception as e:
            logger.warning(f"Error closing Neo4j connection: {e}")