"""
Neo4j operation logging and performance tracking.

This module handles enhanced logging, performance metrics, and MCP integration logging.
Following Single Responsibility Principle - only logging concerns.
"""
from typing import Dict, Any, Optional
import time
import logging
from src.application.utils import get_enhanced_logger, PerformanceMetrics

logger = logging.getLogger(__name__)
enhanced_logger = get_enhanced_logger(__name__)


class Neo4jOperationLogger:
    """
    Handles logging and performance tracking for Neo4j operations.
    
    Responsibilities:
    - Operation context logging
    - Performance metrics collection
    - MCP integration status tracking
    - Error logging with context
    """
    
    def __init__(self, connection_uri: str):
        """
        Initialize operation logger.
        
        Args:
            connection_uri: Neo4j connection URI for logging context
        """
        self.connection_uri = connection_uri
    
    def log_schema_operation(
        self,
        start_time: float,
        schema: Dict[str, Any],
        context: Any,
        error: Optional[Exception] = None
    ) -> None:
        """
        Log schema retrieval operation.
        
        Args:
            start_time: Operation start timestamp
            schema: Retrieved schema data
            context: Logging context
            error: Optional error that occurred
        """
        duration_ms = (time.time() - start_time) * 1000
        
        if error:
            enhanced_logger.log_mcp_integration(
                tool_name='neo4j-database.get_neo4j_schema',
                status='failed',
                result_info={'error': str(error)}
            )
            
            enhanced_logger.log_operation_failure(context, error, {
                'connection_uri': self.connection_uri,
                'error_type': type(error).__name__
            })
        else:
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
    
    def log_query_operation(
        self,
        operation_type: str,
        start_time: float,
        query: str,
        params: Dict[str, Any],
        result: Any,
        context: Any,
        error: Optional[Exception] = None
    ) -> None:
        """Log query execution operation."""
        duration_ms = (time.time() - start_time) * 1000
        tool_name = f'neo4j-database.{operation_type}_neo4j_cypher'
        
        if error:
            self._log_query_error(tool_name, context, error, query, params)
        else:
            self._log_query_success(tool_name, operation_type, result, context, duration_ms)
    
    def _log_query_error(self, tool_name: str, context: Any, error: Exception, query: str, params: Dict[str, Any]) -> None:
        """Log query execution error."""
        enhanced_logger.log_mcp_integration(tool_name=tool_name, status='failed', result_info={'error': str(error)})
        enhanced_logger.log_operation_failure(context, error, {'query_preview': query[:200], 'params': params})
    
    def _log_query_success(self, tool_name: str, operation_type: str, result: Any, context: Any, duration_ms: float) -> None:
        """Log successful query execution."""
        result_size = len(result) if result else 0
        sample_record = result[0] if result else None
        
        result_info = {'response_time_ms': duration_ms}
        if operation_type == 'read':
            result_info.update({'records_returned': result_size, 'sample_record_keys': list(sample_record.keys()) if sample_record else []})
        else:
            result_info['records_affected'] = result_size
        
        enhanced_logger.log_mcp_integration(tool_name=tool_name, status='success', result_info=result_info)
        
        result_summary = {
            f'records_{"returned" if operation_type == "read" else "affected"}': result_size,
            'query_type': operation_type,
            'data_source': 'mcp_real'
        }
        
        enhanced_logger.log_operation_success(
            context, result_summary=result_summary,
            performance_metrics=PerformanceMetrics(duration_ms=duration_ms, memory_usage_mb=enhanced_logger._get_memory_usage())
        )
    
    def log_fallback_operation(self, tool_name: str, operation_name: str, fallback_reason: str, context: Any) -> None:
        """Log fallback operation when MCP is not available."""
        enhanced_logger.log_mcp_integration(tool_name=tool_name, status='fallback', fallback_reason=f'Import failed: {fallback_reason}')
        
        result_summary = {'data_source': 'fallback_empty'}
        if 'schema' in operation_name:
            result_summary['schema_elements'] = 0
        elif 'read' in operation_name:
            result_summary.update({'records_returned': 0, 'query_type': 'read'})
        elif 'write' in operation_name:
            result_summary.update({'records_affected': 0, 'query_type': 'write'})
        
        enhanced_logger.log_operation_success(context, result_summary=result_summary)
    
    def start_operation(self, operation_name: str, parameters: Dict[str, Any]) -> Any:
        """
        Start logging context for an operation.
        
        Args:
            operation_name: Name of the operation
            parameters: Operation parameters
            
        Returns:
            Logging context object
        """
        return enhanced_logger.log_operation_start(operation_name, parameters=parameters)
    
    def log_mcp_attempt(self, tool_name: str) -> None:
        """
        Log MCP integration attempt.
        
        Args:
            tool_name: MCP tool being called
        """
        enhanced_logger.log_mcp_integration(tool_name=tool_name, status='attempting')