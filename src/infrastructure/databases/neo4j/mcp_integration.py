"""
MCP (Model Context Protocol) integration for Neo4j.

This module handles MCP function registration, tool wrappers, and fallback handling.
Following Single Responsibility Principle - only MCP integration concerns.
"""
from typing import Dict, List, Any, Optional, Callable
import logging

logger = logging.getLogger(__name__)

# MCP function wrappers - to be overridden by external context
_mcp_get_schema: Optional[Callable[[], Dict[str, Any]]] = None
_mcp_read_cypher: Optional[Callable[[str, Dict[str, Any]], List[Dict[str, Any]]]] = None
_mcp_write_cypher: Optional[Callable[[str, Dict[str, Any]], List[Dict[str, Any]]]] = None


class McpIntegration:
    """
    Manages MCP function registration and tool integration.
    
    Responsibilities:
    - MCP function registration
    - Tool availability checking
    - Function wrapper management
    """
    
    @staticmethod
    def register_mcp_functions(
        get_schema_func: Callable[[], Dict[str, Any]],
        read_cypher_func: Callable[[str, Dict[str, Any]], List[Dict[str, Any]]],
        write_cypher_func: Callable[[str, Dict[str, Any]], List[Dict[str, Any]]]
    ) -> None:
        """
        Register MCP function callbacks from external context.
        
        Args:
            get_schema_func: Function to get Neo4j schema
            read_cypher_func: Function to execute read queries
            write_cypher_func: Function to execute write queries
        """
        global _mcp_get_schema, _mcp_read_cypher, _mcp_write_cypher
        _mcp_get_schema = get_schema_func
        _mcp_read_cypher = read_cypher_func  
        _mcp_write_cypher = write_cypher_func
        
        logger.info("MCP functions registered successfully")
    
    @staticmethod
    def is_mcp_available() -> bool:
        """Check if MCP functions are registered and available."""
        return all([
            _mcp_get_schema is not None,
            _mcp_read_cypher is not None,
            _mcp_write_cypher is not None
        ])
    
    @staticmethod
    def get_schema_function() -> Optional[Callable[[], Dict[str, Any]]]:
        """Get registered schema function."""
        return _mcp_get_schema
    
    @staticmethod
    def get_read_function() -> Optional[Callable[[str, Dict[str, Any]], List[Dict[str, Any]]]]:
        """Get registered read query function."""
        return _mcp_read_cypher
    
    @staticmethod
    def get_write_function() -> Optional[Callable[[str, Dict[str, Any]], List[Dict[str, Any]]]]:
        """Get registered write query function."""
        return _mcp_write_cypher
    
    @staticmethod
    def validate_functions_available() -> None:
        """
        Validate that required MCP functions are available.
        
        Raises:
            ValueError: If MCP functions are not registered
        """
        if not McpIntegration.is_mcp_available():
            raise ValueError("MCP functions not registered. Call register_mcp_functions first.")


# Module-level function for backward compatibility
def register_mcp_functions(get_schema_func, read_cypher_func, write_cypher_func):
    """Register MCP function callbacks from external context."""
    McpIntegration.register_mcp_functions(get_schema_func, read_cypher_func, write_cypher_func)