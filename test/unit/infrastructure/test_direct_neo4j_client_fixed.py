"""
Fixed unit tests for DirectNeo4jClient with proper mocking.
"""
import pytest
from unittest.mock import Mock, patch
from typing import List, Dict, Any

from test.utils.health_check_patterns import (
    Neo4jHealthCheckPattern,
    HealthCheckAssertions,
    create_neo4j_health_check_success_test,
    create_neo4j_health_check_failure_test
)


class TestDirectNeo4jClientFixed:
    """Unit tests for DirectNeo4jClient with corrected mocking"""
    
    def test_client_initialization_basic(self):
        """Test basic DirectNeo4jClient initialization"""
        # Mock the GraphDatabase.driver to avoid actual connection
        with patch('neo4j.GraphDatabase.driver') as mock_driver_constructor:
            mock_driver_constructor.return_value = Mock()
            
            from src.infrastructure.databases.neo4j.direct_neo4j_client import DirectNeo4jClient
            
            client = DirectNeo4jClient(
                uri="bolt://localhost:7687",
                username="neo4j",
                password="password"
            )
            
            assert client.connection_uri == "bolt://localhost:7687"
            assert client.username == "neo4j"
            assert client.password == "password"
            
            # Verify driver was initialized with correct parameters
            mock_driver_constructor.assert_called_once_with(
                "bolt://localhost:7687",
                auth=("neo4j", "password"),
                max_connection_lifetime=3600,
                max_connection_pool_size=50,
                connection_timeout=30
            )
    
    def test_invalid_uri_validation(self):
        """Test URI validation"""
        from src.infrastructure.databases.neo4j.direct_neo4j_client import DirectNeo4jClient
        
        with pytest.raises(ValueError, match="Invalid Neo4j URI format"):
            DirectNeo4jClient("invalid-uri", "neo4j", "password")
        
        with pytest.raises(ValueError, match="Unsupported scheme"):
            DirectNeo4jClient("http://localhost:7687", "neo4j", "password")
    
    @patch('neo4j.GraphDatabase.driver')
    def test_read_query_success(self, mock_driver_constructor):
        """Test successful read query execution"""
        # Setup mock objects
        mock_driver = Mock()
        mock_session = Mock()
        mock_result = Mock()
        
        # Configure the mock chain
        mock_driver_constructor.return_value = mock_driver
        mock_session_context = Mock()
        mock_session_context.__enter__ = Mock(return_value=mock_session)
        mock_session_context.__exit__ = Mock(return_value=None)
        mock_driver.session.return_value = mock_session_context
        
        # Configure result data
        mock_result.data.return_value = [{'name': 'John', 'age': 30}]
        mock_session.run.return_value = mock_result
        
        # Create client and test
        from src.infrastructure.databases.neo4j.direct_neo4j_client import DirectNeo4jClient
        
        client = DirectNeo4jClient("bolt://localhost:7687", "neo4j", "password")
        result = client.read_query("MATCH (p:Person) RETURN p.name as name, p.age as age")
        
        # Verify result
        assert result == [{'name': 'John', 'age': 30}]
        
        # Verify query was called correctly
        mock_session.run.assert_called_once_with(
            "MATCH (p:Person) RETURN p.name as name, p.age as age", 
            {}
        )
    
    @patch('neo4j.GraphDatabase.driver')
    def test_read_query_with_params(self, mock_driver_constructor):
        """Test read query with parameters"""
        # Setup mocks
        mock_driver = Mock()
        mock_session = Mock()
        mock_result = Mock()
        
        mock_driver_constructor.return_value = mock_driver
        mock_session_context = Mock()
        mock_session_context.__enter__ = Mock(return_value=mock_session)
        mock_session_context.__exit__ = Mock(return_value=None)
        mock_driver.session.return_value = mock_session_context
        
        mock_result.data.return_value = [{'count': 5}]
        mock_session.run.return_value = mock_result
        
        # Test with parameters
        from src.infrastructure.databases.neo4j.direct_neo4j_client import DirectNeo4jClient
        
        client = DirectNeo4jClient("bolt://localhost:7687", "neo4j", "password")
        result = client.read_query(
            "MATCH (p:Person {name: $name}) RETURN count(p) as count",
            params={'name': 'John'}
        )
        
        assert result == [{'count': 5}]
        mock_session.run.assert_called_once_with(
            "MATCH (p:Person {name: $name}) RETURN count(p) as count",
            {'name': 'John'}
        )
    
    @patch('neo4j.GraphDatabase.driver')
    def test_write_query_success(self, mock_driver_constructor):
        """Test successful write query execution"""
        # Setup mocks
        mock_driver = Mock()
        mock_session = Mock()
        mock_result = Mock()
        
        mock_driver_constructor.return_value = mock_driver
        mock_session_context = Mock()
        mock_session_context.__enter__ = Mock(return_value=mock_session)
        mock_session_context.__exit__ = Mock(return_value=None)
        mock_driver.session.return_value = mock_session_context
        
        mock_result.data.return_value = [{'created': 1}]
        mock_session.run.return_value = mock_result
        
        # Test write query
        from src.infrastructure.databases.neo4j.direct_neo4j_client import DirectNeo4jClient
        
        client = DirectNeo4jClient("bolt://localhost:7687", "neo4j", "password")
        result = client.write_query(
            "CREATE (p:Person {name: $name}) RETURN 1 as created",
            params={'name': 'Jane'}
        )
        
        assert result == [{'created': 1}]
        mock_session.run.assert_called_once_with(
            "CREATE (p:Person {name: $name}) RETURN 1 as created",
            {'name': 'Jane'}
        )
    
    @patch('neo4j.GraphDatabase.driver')
    def test_health_check_success(self, mock_driver_constructor):
        """Test successful health check using shared patterns"""
        # Setup mocks using shared pattern
        mock_driver, mock_session, mock_result = Neo4jHealthCheckPattern.setup_successful_health_check_mock(
            mock_driver_constructor
        )
        
        # Test health check
        from src.infrastructure.databases.neo4j.direct_neo4j_client import DirectNeo4jClient
        
        client = DirectNeo4jClient("bolt://localhost:7687", "neo4j", "password")
        is_healthy = client.health_check()
        
        # Use shared assertions
        HealthCheckAssertions.assert_health_status(is_healthy, True)
        Neo4jHealthCheckPattern.assert_health_check_query_called(mock_session)
    
    @patch('neo4j.GraphDatabase.driver')
    def test_health_check_failure(self, mock_driver_constructor):
        """Test health check failure using shared patterns"""
        # Setup mocks using shared pattern
        mock_driver, mock_session = Neo4jHealthCheckPattern.setup_failed_health_check_mock(
            mock_driver_constructor, "Connection failed"
        )
        
        # Test health check failure
        from src.infrastructure.databases.neo4j.direct_neo4j_client import DirectNeo4jClient
        
        client = DirectNeo4jClient("bolt://localhost:7687", "neo4j", "password")
        is_healthy = client.health_check()
        
        # Use shared assertion
        HealthCheckAssertions.assert_health_status(is_healthy, False)
    
    def test_empty_query_validation(self):
        """Test that empty queries are rejected"""
        with patch('neo4j.GraphDatabase.driver') as mock_driver_constructor:
            mock_driver_constructor.return_value = Mock()
            
            from src.infrastructure.databases.neo4j.direct_neo4j_client import DirectNeo4jClient
            
            client = DirectNeo4jClient("bolt://localhost:7687", "neo4j", "password")
            
            with pytest.raises(ValueError, match="Query cannot be empty"):
                client.read_query("")
            
            with pytest.raises(ValueError, match="Query cannot be empty"):
                client.read_query("   ")  # Whitespace only
    
    @patch('neo4j.GraphDatabase.driver')  
    def test_close_connection(self, mock_driver_constructor):
        """Test connection closing"""
        mock_driver = Mock()
        mock_driver_constructor.return_value = mock_driver
        
        from src.infrastructure.databases.neo4j.direct_neo4j_client import DirectNeo4jClient
        
        client = DirectNeo4jClient("bolt://localhost:7687", "neo4j", "password")
        client.close()
        
        # Verify driver.close() was called
        mock_driver.close.assert_called_once()
    
    @patch('neo4j.GraphDatabase.driver')
    def test_query_error_handling(self, mock_driver_constructor):
        """Test query error handling"""
        from src.infrastructure.databases.neo4j.direct_neo4j_client import DirectNeo4jClient, Neo4jQueryError
        
        # Setup mock that will fail
        mock_driver = Mock()
        mock_session = Mock()
        
        mock_driver_constructor.return_value = mock_driver
        mock_session_context = Mock()
        mock_session_context.__enter__ = Mock(return_value=mock_session)
        mock_session_context.__exit__ = Mock(return_value=None)
        mock_driver.session.return_value = mock_session_context
        
        # Make session.run raise an exception
        mock_session.run.side_effect = Exception("Invalid query")
        
        client = DirectNeo4jClient("bolt://localhost:7687", "neo4j", "password")
        
        with pytest.raises(Neo4jQueryError, match="Failed to execute query"):
            client.read_query("INVALID CYPHER")


class TestDirectNeo4jClientExceptions:
    """Test exception classes"""
    
    def test_neo4j_connection_error(self):
        """Test Neo4jConnectionError"""
        from src.infrastructure.databases.neo4j.direct_neo4j_client import Neo4jConnectionError
        
        error = Neo4jConnectionError("Connection failed")
        assert str(error) == "Connection failed"
        assert error.cause is None
        
        root_cause = Exception("Root cause")
        error_with_cause = Neo4jConnectionError("Connection failed", cause=root_cause)
        assert error_with_cause.cause == root_cause
    
    def test_neo4j_query_error(self):
        """Test Neo4jQueryError"""
        from src.infrastructure.databases.neo4j.direct_neo4j_client import Neo4jQueryError
        
        error = Neo4jQueryError("Query failed")
        assert str(error) == "Query failed"
        assert error.query is None
        
        query = "INVALID QUERY"
        error_with_query = Neo4jQueryError("Query failed", query=query)
        assert error_with_query.query == query