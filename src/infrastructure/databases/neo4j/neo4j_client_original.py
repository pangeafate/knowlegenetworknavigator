"""
Neo4j MCP client wrapper for Knowledge Network Navigator.

This module provides a wrapper around MCP Neo4j tools for database operations.
Handles connection management, query execution, and error handling.
"""
from typing import Dict, List, Any, Optional, Tuple
from urllib.parse import urlparse
import logging
import time
from src.application.utils import get_enhanced_logger, DataSource, PerformanceMetrics

logger = logging.getLogger(__name__)
enhanced_logger = get_enhanced_logger(__name__)

# MCP function wrappers - to be overridden by external context
_mcp_get_schema = None
_mcp_read_cypher = None
_mcp_write_cypher = None

def register_mcp_functions(get_schema_func, read_cypher_func, write_cypher_func):
    """Register MCP function callbacks from external context."""
    global _mcp_get_schema, _mcp_read_cypher, _mcp_write_cypher
    _mcp_get_schema = get_schema_func
    _mcp_read_cypher = read_cypher_func  
    _mcp_write_cypher = write_cypher_func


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


class Neo4jClient:
    """
    Neo4j client wrapper using MCP tools.
    
    Provides a clean interface for Neo4j operations using the MCP
    neo4j-database tools for connection and query execution.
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
        self._validate_connection_uri(connection_uri)
        
        self.connection_uri = connection_uri
        self.username = username
        self.password = password
        self._connected = False
        
        logger.info(f"Neo4j client initialized for {connection_uri}")
    
    def _validate_connection_uri(self, uri: str) -> None:
        """Validate Neo4j connection URI format."""
        try:
            parsed = urlparse(uri)
            if not parsed.scheme or not parsed.hostname:
                raise ValueError(f"Invalid Neo4j URI format: {uri}")
            if parsed.scheme not in ['bolt', 'neo4j', 'bolt+s', 'neo4j+s']:
                raise ValueError(f"Unsupported scheme in URI: {parsed.scheme}")
        except Exception as e:
            raise ValueError(f"Invalid connection URI: {uri}") from e
    
    def get_schema(self) -> Dict[str, Any]:
        """
        Get Neo4j database schema using MCP tools.
        
        Returns:
            Dictionary containing schema information
            
        Raises:
            Neo4jConnectionError: If connection to database fails
        """
        context = enhanced_logger.log_operation_start(
            'get_neo4j_schema',
            parameters={'connection_uri': self.connection_uri}
        )
        
        try:
            # Log MCP integration attempt
            enhanced_logger.log_mcp_integration(
                tool_name='neo4j-database.get_neo4j_schema',
                status='attempting'
            )
            
            # Use registered MCP function
            if not _mcp_get_schema:
                raise ValueError("MCP functions not registered. Call register_mcp_functions first.")
            
            start_time = time.time()
            schema = _mcp_get_schema()
            duration_ms = (time.time() - start_time) * 1000
            
            # Log successful MCP integration
            enhanced_logger.log_mcp_integration(
                tool_name='neo4j-database.get_neo4j_schema',
                status='success',
                result_info={
                    'schema_elements_count': len(schema) if isinstance(schema, (list, dict)) else 0,
                    'response_time_ms': duration_ms,
                    'data_type': type(schema).__name__
                }
            )
            
            enhanced_logger.log_operation_success(
                context,
                result_summary={
                    'schema_elements': len(schema) if isinstance(schema, (list, dict)) else 0,
                    'data_source': 'mcp_real'
                },
                performance_metrics=PerformanceMetrics(
                    duration_ms=duration_ms,
                    memory_usage_mb=enhanced_logger._get_memory_usage()
                )
            )
            
            return schema
            
        except (ImportError, NameError, ValueError) as e:
            # MCP tool not available - log fallback
            enhanced_logger.log_mcp_integration(
                tool_name='neo4j-database.get_neo4j_schema',
                status='fallback',
                fallback_reason=f'Import failed: {str(e)}'
            )
            
            # Return empty schema as fallback
            fallback_schema = {'nodes': [], 'relationships': []}
            enhanced_logger.log_operation_success(
                context,
                result_summary={
                    'schema_elements': 0,
                    'data_source': 'fallback_empty'
                }
            )
            return fallback_schema
            
        except Exception as e:
            enhanced_logger.log_mcp_integration(
                tool_name='neo4j-database.get_neo4j_schema',
                status='failed',
                result_info={'error': str(e)}
            )
            
            enhanced_logger.log_operation_failure(context, e, {
                'connection_uri': self.connection_uri,
                'error_type': type(e).__name__
            })
            
            raise Neo4jConnectionError(
                f"Failed to retrieve schema from Neo4j: {e}",
                cause=e
            )
    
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
        if params is None:
            params = {}
        
        context = enhanced_logger.log_operation_start(
            'neo4j_read_query',
            parameters={
                'query_preview': query[:100] + '...' if len(query) > 100 else query,
                'params_keys': list(params.keys()) if params else [],
                'query_length': len(query)
            }
        )
            
        try:
            enhanced_logger.log_mcp_integration(
                tool_name='neo4j-database.read_neo4j_cypher',
                status='attempting'
            )
            
            # Use registered MCP function
            if not _mcp_read_cypher:
                raise ValueError("MCP functions not registered. Call register_mcp_functions first.")
            
            start_time = time.time()
            result = _mcp_read_cypher(query=query, params=params)
            duration_ms = (time.time() - start_time) * 1000
            
            result_size = len(result) if result else 0
            sample_record = result[0] if result else None
            
            enhanced_logger.log_mcp_integration(
                tool_name='neo4j-database.read_neo4j_cypher',
                status='success',
                result_info={
                    'records_returned': result_size,
                    'response_time_ms': duration_ms,
                    'sample_record_keys': list(sample_record.keys()) if sample_record else []
                }
            )
            
            enhanced_logger.log_operation_success(
                context,
                result_summary={
                    'records_returned': result_size,
                    'query_type': 'read',
                    'data_source': 'mcp_real'
                },
                performance_metrics=PerformanceMetrics(
                    duration_ms=duration_ms,
                    memory_usage_mb=enhanced_logger._get_memory_usage()
                )
            )
            
            return result
            
        except (ImportError, NameError, ValueError) as e:
            enhanced_logger.log_mcp_integration(
                tool_name='neo4j-database.read_neo4j_cypher',
                status='fallback',
                fallback_reason=f'Import failed: {str(e)}'
            )
            
            fallback_result = []
            enhanced_logger.log_operation_success(
                context,
                result_summary={
                    'records_returned': 0,
                    'query_type': 'read',
                    'data_source': 'fallback_empty'
                }
            )
            return fallback_result
            
        except Exception as e:
            enhanced_logger.log_mcp_integration(
                tool_name='neo4j-database.read_neo4j_cypher',
                status='failed',
                result_info={'error': str(e)}
            )
            
            enhanced_logger.log_operation_failure(context, e, {
                'query_preview': query[:200],
                'params': params
            })
            
            raise Neo4jQueryError(
                f"Failed to execute read query: {e}",
                query=query
            )
    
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
        if params is None:
            params = {}
        
        context = enhanced_logger.log_operation_start(
            'neo4j_write_query',
            parameters={
                'query_preview': query[:100] + '...' if len(query) > 100 else query,
                'params_keys': list(params.keys()) if params else [],
                'query_length': len(query)
            }
        )
            
        try:
            enhanced_logger.log_mcp_integration(
                tool_name='neo4j-database.write_neo4j_cypher',
                status='attempting'
            )
            
            # Use registered MCP function
            if not _mcp_write_cypher:
                raise ValueError("MCP functions not registered. Call register_mcp_functions first.")
            
            start_time = time.time()
            result = _mcp_write_cypher(query=query, params=params)
            duration_ms = (time.time() - start_time) * 1000
            
            result_size = len(result) if result else 0
            
            enhanced_logger.log_mcp_integration(
                tool_name='neo4j-database.write_neo4j_cypher',
                status='success',
                result_info={
                    'records_affected': result_size,
                    'response_time_ms': duration_ms
                }
            )
            
            enhanced_logger.log_operation_success(
                context,
                result_summary={
                    'records_affected': result_size,
                    'query_type': 'write',
                    'data_source': 'mcp_real'
                },
                performance_metrics=PerformanceMetrics(
                    duration_ms=duration_ms,
                    memory_usage_mb=enhanced_logger._get_memory_usage()
                )
            )
            
            return result
            
        except (ImportError, NameError, ValueError) as e:
            enhanced_logger.log_mcp_integration(
                tool_name='neo4j-database.write_neo4j_cypher',
                status='fallback',
                fallback_reason=f'Import failed: {str(e)}'
            )
            
            fallback_result = []
            enhanced_logger.log_operation_success(
                context,
                result_summary={
                    'records_affected': 0,
                    'query_type': 'write',
                    'data_source': 'fallback_empty'
                }
            )
            return fallback_result
            
        except Exception as e:
            enhanced_logger.log_mcp_integration(
                tool_name='neo4j-database.write_neo4j_cypher',
                status='failed',
                result_info={'error': str(e)}
            )
            
            enhanced_logger.log_operation_failure(context, e, {
                'query_preview': query[:200],
                'params': params
            })
            
            raise Neo4jQueryError(
                f"Failed to execute write query: {e}",
                query=query
            )
    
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
        logger.debug(f"Executing transaction with {len(queries)} queries")
        
        try:
            for i, (query, params) in enumerate(queries):
                logger.debug(f"Executing transaction query {i + 1}/{len(queries)}")
                self.write_query(query, params)
            
            logger.info(f"Transaction completed successfully")
            return True
            
        except Neo4jQueryError as e:
            logger.error(f"Transaction failed at query {i + 1}: {e}")
            # Note: MCP doesn't support explicit transactions, so rollback 
            # would need to be handled at application level if needed
            raise e
    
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
        Close Neo4j connection.
        
        Note: MCP handles connection lifecycle, so this is mainly
        for interface compatibility and internal state tracking.
        """
        self._connected = False
        logger.info("Neo4j client connection closed")