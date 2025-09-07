"""
Neo4j query execution engine.

This module handles the execution of Cypher queries.
Following Single Responsibility Principle - only query execution concerns.
"""
from typing import Dict, List, Any, Optional
import time
import logging
from .exceptions import Neo4jConnectionError, Neo4jQueryError
from .mcp_integration import McpIntegration
from .operation_logger import Neo4jOperationLogger

logger = logging.getLogger(__name__)


class Neo4jQueryExecutor:
    """
    Executes Neo4j queries using MCP tools.
    
    Responsibilities:
    - Query execution (read/write)
    - Error handling with fallbacks
    """
    
    def __init__(self, connection_uri: str):
        """
        Initialize query executor.
        
        Args:
            connection_uri: Neo4j connection URI for logging context
        """
        self.connection_uri = connection_uri
        self.logger = Neo4jOperationLogger(connection_uri)
    
    def get_schema(self) -> Dict[str, Any]:
        """
        Get Neo4j database schema using MCP tools.
        
        Returns:
            Dictionary containing schema information
            
        Raises:
            Neo4jConnectionError: If connection to database fails
        """
        context = self.logger.start_operation(
            'get_neo4j_schema',
            parameters={'connection_uri': self.connection_uri}
        )
        
        start_time = time.time()
        try:
            self.logger.log_mcp_attempt('neo4j-database.get_neo4j_schema')
            McpIntegration.validate_functions_available()
            
            schema_func = McpIntegration.get_schema_function()
            schema = schema_func()
            
            self.logger.log_schema_operation(start_time, schema, context)
            return schema
            
        except (ImportError, NameError, ValueError) as e:
            self.logger.log_fallback_operation(
                'neo4j-database.get_neo4j_schema',
                'get_schema',
                str(e),
                context
            )
            return {'nodes': [], 'relationships': []}
            
        except Exception as e:
            self.logger.log_schema_operation(start_time, {}, context, error=e)
            raise Neo4jConnectionError(
                f"Failed to retrieve schema from Neo4j: {e}",
                cause=e
            )
    
    def execute_read_query(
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
        
        context = self.logger.start_operation(
            'neo4j_read_query',
            parameters={
                'query_preview': query[:100] + '...' if len(query) > 100 else query,
                'params_keys': list(params.keys()) if params else [],
                'query_length': len(query)
            }
        )
        
        start_time = time.time()
        try:
            self.logger.log_mcp_attempt('neo4j-database.read_neo4j_cypher')
            McpIntegration.validate_functions_available()
            
            read_func = McpIntegration.get_read_function()
            result = read_func(query=query, params=params)
            
            self.logger.log_query_operation('read', start_time, query, params, result, context)
            return result
            
        except (ImportError, NameError, ValueError) as e:
            self.logger.log_fallback_operation(
                'neo4j-database.read_neo4j_cypher',
                'read_query',
                str(e),
                context
            )
            return []
            
        except Exception as e:
            self.logger.log_query_operation('read', start_time, query, params, [], context, error=e)
            raise Neo4jQueryError(
                f"Failed to execute read query: {e}",
                query=query
            )
    
    def execute_write_query(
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
        
        context = self.logger.start_operation(
            'neo4j_write_query',
            parameters={
                'query_preview': query[:100] + '...' if len(query) > 100 else query,
                'params_keys': list(params.keys()) if params else [],
                'query_length': len(query)
            }
        )
        
        start_time = time.time()
        try:
            self.logger.log_mcp_attempt('neo4j-database.write_neo4j_cypher')
            McpIntegration.validate_functions_available()
            
            write_func = McpIntegration.get_write_function()
            result = write_func(query=query, params=params)
            
            self.logger.log_query_operation('write', start_time, query, params, result, context)
            return result
            
        except (ImportError, NameError, ValueError) as e:
            self.logger.log_fallback_operation(
                'neo4j-database.write_neo4j_cypher',
                'write_query',
                str(e),
                context
            )
            return []
            
        except Exception as e:
            self.logger.log_query_operation('write', start_time, query, params, [], context, error=e)
            raise Neo4jQueryError(
                f"Failed to execute write query: {e}",
                query=query
            )