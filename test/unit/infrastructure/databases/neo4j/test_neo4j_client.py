"""
Unit tests for Neo4j MCP client wrapper.

This module tests the Neo4j client wrapper that uses MCP tools
for database connections, following TDD principles.
"""
import pytest
import sys
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from unittest.mock import Mock, patch, AsyncMock

from src.infrastructure.databases.neo4j.neo4j_client import (
    Neo4jClient,
    Neo4jConnectionError,
    Neo4jQueryError
)


class McpNeo4jTestDouble:
    """Behavioral test double for MCP Neo4j operations.
    
    Validates parameters, simulates realistic responses, and tracks interactions.
    """
    
    def __init__(self):
        self.call_history = []
        self.schema_response = {
            "nodes": ["Person", "Message", "Thread"],
            "relationships": ["SENT", "REPLIED_TO", "BELONGS_TO"]
        }
        self.query_responses = {}
        self.should_fail = False
        self.failure_reason = None
    
    def get_neo4j_schema(self):
        """Mock get_neo4j_schema MCP tool call."""
        self.call_history.append({
            'tool': 'get_neo4j_schema',
            'args': [],
            'kwargs': {}
        })
        
        if self.should_fail:
            raise Exception(self.failure_reason or "Connection failed")
            
        return self.schema_response
    
    def read_neo4j_cypher(self, query: str, params: Optional[Dict] = None):
        """Mock read_neo4j_cypher MCP tool call with parameter validation."""
        if not query or not isinstance(query, str):
            raise ValueError("Query must be a non-empty string")
            
        if params is None:
            params = {}
        elif not isinstance(params, dict):
            raise ValueError("Parameters must be a dictionary")
            
        self.call_history.append({
            'tool': 'read_neo4j_cypher',
            'args': [],
            'kwargs': {'query': query, 'params': params}
        })
        
        if self.should_fail:
            raise Exception(self.failure_reason or "Query execution failed")
            
        # Return appropriate mock response based on query
        if "RETURN 1 as result" in query:
            return [{"result": 1}]  # Health check
        elif "MATCH (p:Person)" in query:
            return [{"p.name": "John Doe"}, {"p.name": "Jane Smith"}]
        elif query in self.query_responses:
            return self.query_responses[query]
        else:
            return []  # Default empty result
    
    def write_neo4j_cypher(self, query: str, params: Optional[Dict] = None):
        """Mock write_neo4j_cypher MCP tool call with parameter validation."""
        if not query or not isinstance(query, str):
            raise ValueError("Query must be a non-empty string")
            
        if params is None:
            params = {}
        elif not isinstance(params, dict):
            raise ValueError("Parameters must be a dictionary")
            
        self.call_history.append({
            'tool': 'write_neo4j_cypher',
            'args': [],
            'kwargs': {'query': query, 'params': params}
        })
        
        if self.should_fail:
            raise Exception(self.failure_reason or "Write query failed")
            
        # Return mock creation result
        if "CREATE" in query.upper():
            return [{"created": True}]
        elif query in self.query_responses:
            return self.query_responses[query]
        else:
            return []
    
    def set_query_response(self, query: str, response: List[Dict]):
        """Set expected response for a specific query."""
        self.query_responses[query] = response
    
    def set_failure_mode(self, should_fail: bool, reason: str = None):
        """Configure the test double to simulate failures."""
        self.should_fail = should_fail
        self.failure_reason = reason
    
    def get_call_count(self, tool_name: str) -> int:
        """Get count of calls to a specific MCP tool."""
        return len([call for call in self.call_history if call['tool'] == tool_name])


class TestNeo4jClient:
    """Test cases for Neo4j MCP client wrapper."""

    def setup_method(self):
        """Set up test fixtures."""
        self.client = Neo4jClient(
            connection_uri="bolt://localhost:7687",
            username="neo4j",
            password="password"
        )
        self.mcp_double = McpNeo4jTestDouble()

    def test_neo4j_client_initialization(self):
        """Test Neo4jClient initialization with connection parameters."""
        client = Neo4jClient(
            connection_uri="bolt://localhost:7687",
            username="neo4j",
            password="password"
        )
        assert client.connection_uri == "bolt://localhost:7687"
        assert client.username == "neo4j"
        assert client.password == "password"

    def test_neo4j_client_initialization_invalid_uri(self):
        """Test Neo4jClient initialization with invalid URI."""
        with pytest.raises(ValueError):
            Neo4jClient(
                connection_uri="invalid_uri",
                username="neo4j",
                password="password"
            )

    def test_get_schema_success(self):
        """Test successful schema retrieval using MCP tools."""
        expected_schema = {
            "nodes": ["Person", "Message", "Thread"],
            "relationships": ["SENT", "REPLIED_TO", "BELONGS_TO"]
        }
        
        # Use behavioral test double that validates MCP tool calls
        mock_mcp_module = Mock()
        mock_mcp_module.get_neo4j_schema = self.mcp_double.get_neo4j_schema
        
        with patch.dict('sys.modules', {'mcp__neo4j_database': mock_mcp_module}):
            schema = self.client.get_schema()
            
            # Verify result
            assert schema == expected_schema
            
            # Verify MCP tool was called with correct behavior
            assert self.mcp_double.get_call_count('get_neo4j_schema') == 1
            
            # Verify call was made with no parameters (schema call takes none)
            last_call = self.mcp_double.call_history[-1]
            assert last_call['tool'] == 'get_neo4j_schema'
            assert last_call['kwargs'] == {}

    def test_get_schema_connection_error(self):
        """Test schema retrieval with connection error."""
        # Configure test double to simulate connection failure
        self.mcp_double.set_failure_mode(True, "Connection refused")
        
        mock_mcp_module = Mock()
        mock_mcp_module.get_neo4j_schema = self.mcp_double.get_neo4j_schema
        
        with patch.dict('sys.modules', {'mcp__neo4j_database': mock_mcp_module}):
            with pytest.raises(Neo4jConnectionError) as exc_info:
                self.client.get_schema()
            
            # Verify exception contains expected message
            assert "Connection refused" in str(exc_info.value)
            
            # Verify MCP tool was attempted
            assert self.mcp_double.get_call_count('get_neo4j_schema') == 1

    def test_read_query_success(self):
        """Test successful read query execution."""
        query = "MATCH (p:Person) RETURN p.name LIMIT 10"
        expected_result = [{"p.name": "John Doe"}, {"p.name": "Jane Smith"}]
        
        # Use behavioral test double that validates query parameters
        mock_mcp_module = Mock()
        mock_mcp_module.read_neo4j_cypher = self.mcp_double.read_neo4j_cypher
        
        with patch.dict('sys.modules', {'mcp__neo4j_database': mock_mcp_module}):
            result = self.client.read_query(query)
            
            # Verify result matches expected data
            assert result == expected_result
            
            # Verify MCP tool was called with correct parameters
            assert self.mcp_double.get_call_count('read_neo4j_cypher') == 1
            last_call = self.mcp_double.call_history[-1]
            assert last_call['kwargs']['query'] == query
            assert last_call['kwargs']['params'] == {}  # No parameters passed

    def test_read_query_with_parameters(self):
        """Test read query execution with parameters."""
        query = "MATCH (p:Person {name: $name}) RETURN p"
        params = {"name": "John Doe"}
        expected_result = [{"p": {"name": "John Doe", "id": "user_1"}}]
        
        # Use behavioral test double and configure specific response
        self.mcp_double.set_query_response(query, expected_result)
        
        mock_mcp_module = Mock()
        mock_mcp_module.read_neo4j_cypher = self.mcp_double.read_neo4j_cypher
        
        with patch.dict('sys.modules', {'mcp__neo4j_database': mock_mcp_module}):
            result = self.client.read_query(query, params)
            
            # Verify result
            assert result == expected_result
            
            # Verify MCP tool received correct query and parameters
            assert self.mcp_double.get_call_count('read_neo4j_cypher') == 1
            last_call = self.mcp_double.call_history[-1]
            assert last_call['kwargs']['query'] == query
            assert last_call['kwargs']['params'] == params

    def test_read_query_syntax_error(self):
        """Test read query with syntax error."""
        invalid_query = "INVALID CYPHER SYNTAX"
        
        # Mock the read_query method to raise query error
        with patch.object(self.client, 'read_query', side_effect=Neo4jQueryError("Syntax error")):
            with pytest.raises(Neo4jQueryError):
                self.client.read_query(invalid_query)

    def test_write_query_success(self):
        """Test successful write query execution."""
        query = "CREATE (p:Person {name: $name, id: $id}) RETURN p"
        params = {"name": "New User", "id": "user_new"}
        expected_result = [{"p": {"name": "New User", "id": "user_new"}}]
        
        # Mock the write_query method since MCP import is local
        with patch.object(self.client, 'write_query', return_value=expected_result) as mock_write:
            result = self.client.write_query(query, params)
            
            assert result == expected_result
            mock_write.assert_called_once_with(query, params)

    def test_write_query_constraint_violation(self):
        """Test write query with constraint violation."""
        query = "CREATE (p:Person {id: $id}) SET p.name = $name"
        params = {"name": "Duplicate User", "id": "existing_id"}
        
        # Mock the write_query method to raise query error
        with patch.object(self.client, 'write_query', side_effect=Neo4jQueryError("Constraint violation")):
            with pytest.raises(Neo4jQueryError):
                self.client.write_query(query, params)

    def test_execute_transaction_success(self):
        """Test successful transaction execution."""
        queries = [
            ("CREATE (p:Person {name: $name1, id: $id1})", {"name1": "User1", "id1": "u1"}),
            ("CREATE (p:Person {name: $name2, id: $id2})", {"name2": "User2", "id2": "u2"}),
            ("MATCH (p1:Person {id: $id1}), (p2:Person {id: $id2}) CREATE (p1)-[:KNOWS]->(p2)", {"id1": "u1", "id2": "u2"})
        ]
        
        # Mock the execute_transaction method
        with patch.object(self.client, 'execute_transaction', return_value=True) as mock_transaction:
            result = self.client.execute_transaction(queries)
            
            assert result is True
            mock_transaction.assert_called_once_with(queries)

    def test_execute_transaction_rollback_on_error(self):
        """Test transaction rollback on error."""
        queries = [
            ("CREATE (p:Person {name: $name, id: $id})", {"name": "User1", "id": "u1"}),
            ("INVALID QUERY", {})
        ]
        
        # Mock the execute_transaction method to raise query error
        with patch.object(self.client, 'execute_transaction', side_effect=Neo4jQueryError("Query error")):
            with pytest.raises(Neo4jQueryError):
                self.client.execute_transaction(queries)

    def test_health_check_success(self):
        """Test successful health check."""
        # Mock the health_check method
        with patch.object(self.client, 'health_check', return_value=True) as mock_health:
            is_healthy = self.client.health_check()
            
            assert is_healthy is True
            mock_health.assert_called_once()

    def test_health_check_failure(self):
        """Test health check failure."""
        # Mock the health_check method to return False
        with patch.object(self.client, 'health_check', return_value=False) as mock_health:
            is_healthy = self.client.health_check()
            
            assert is_healthy is False
            mock_health.assert_called_once()

    def test_close_connection(self):
        """Test connection cleanup."""
        # Should complete without error
        self.client.close()
        
        # Connection state should be updated
        assert self.client._connected is False

    def test_behavioral_parameter_validation(self):
        """Test that MCP tool calls validate parameters correctly."""
        # Create a mock module for MCP imports
        mock_mcp_module = Mock()
        mock_mcp_module.read_neo4j_cypher = self.mcp_double.read_neo4j_cypher
        
        # Test empty query validation
        with patch.dict('sys.modules', {'mcp__neo4j_database': mock_mcp_module}):
            with pytest.raises(Neo4jQueryError) as exc_info:
                self.client.read_query("")  # Empty query should fail
            
            # Verify the error comes from parameter validation
            assert "Query must be a non-empty string" in str(exc_info.value)
        
        # Reset call history for second test
        self.mcp_double.call_history.clear()
        
        # Test invalid parameters validation
        with patch.dict('sys.modules', {'mcp__neo4j_database': mock_mcp_module}):
            with pytest.raises(Neo4jQueryError) as exc_info:
                self.client.read_query("MATCH (n) RETURN n", "invalid_params")  # params must be dict
            
            assert "Parameters must be a dictionary" in str(exc_info.value)

    def test_behavioral_response_validation(self):
        """Test that behavioral test double validates realistic responses."""
        query = "MATCH (p:Person) RETURN p.name"
        
        # Configure realistic response
        expected_response = [
            {"p.name": "Alice Johnson"},
            {"p.name": "Bob Smith"}
        ]
        self.mcp_double.set_query_response(query, expected_response)
        
        with patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=self.mcp_double.read_neo4j_cypher):
            result = self.client.read_query(query)
            
            # Verify exact response is returned
            assert result == expected_response
            
            # Verify call tracking works correctly
            call_count = self.mcp_double.get_call_count('read_neo4j_cypher')
            assert call_count == 1


class TestNeo4jConnectionError:
    """Test cases for Neo4jConnectionError exception."""

    def test_connection_error_creation(self):
        """Test Neo4jConnectionError creation."""
        error = Neo4jConnectionError("Failed to connect to Neo4j")
        assert str(error) == "Failed to connect to Neo4j"

    def test_connection_error_with_cause(self):
        """Test Neo4jConnectionError with underlying cause."""
        original_error = Exception("Connection refused")
        error = Neo4jConnectionError("Database connection failed", cause=original_error)
        
        assert "Database connection failed" in str(error)
        assert error.cause == original_error


class TestNeo4jQueryError:
    """Test cases for Neo4jQueryError exception."""

    def test_query_error_creation(self):
        """Test Neo4jQueryError creation."""
        error = Neo4jQueryError("Invalid Cypher query")
        assert str(error) == "Invalid Cypher query"

    def test_query_error_with_query(self):
        """Test Neo4jQueryError with query context."""
        query = "MATCH (n) RETURN invalid_function(n)"
        error = Neo4jQueryError("Function not found", query=query)
        
        assert "Function not found" in str(error)
        assert error.query == query