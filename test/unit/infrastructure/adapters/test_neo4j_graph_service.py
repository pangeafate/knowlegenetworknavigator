"""
Unit tests for Neo4jGraphService.

Tests cover all public methods with comprehensive edge cases, error handling,
and mock verification following AAA pattern and TDD principles.
"""
import pytest
import logging
from typing import List, Dict, Any
from unittest.mock import Mock, patch, MagicMock

from src.infrastructure.adapters.neo4j_graph_service import Neo4jGraphService


class TestNeo4jGraphService:
    """Test suite for Neo4jGraphService class."""
    
    def test_init_creates_logger(self):
        """Test that initialization creates logger properly."""
        # Arrange & Act
        service = Neo4jGraphService()
        
        # Assert
        assert hasattr(service, 'logger')
        assert isinstance(service.logger, logging.Logger)
        assert service.logger.name == 'src.infrastructure.adapters.neo4j_graph_service'
    
    def test_get_persons_with_stats_success(self):
        """Test successful person retrieval with stats (using mock data)."""
        # Arrange
        service = Neo4jGraphService()
        
        # Act
        result = service.get_persons_with_stats()
        
        # Assert - should fall back to mock data since MCP not available
        assert isinstance(result, list)
        assert len(result) > 0
        assert all('id' in person for person in result)
        assert all('name' in person for person in result)
        assert all('message_count' in person for person in result)
        
        # Verify data comes from mock implementation
        expected_person = {'id': 'person1', 'name': 'Alice', 'message_count': 45}
        assert any(person['id'] == expected_person['id'] for person in result)
    
    def test_get_persons_with_limit(self):
        """Test person retrieval with limit parameter."""
        # Arrange
        service = Neo4jGraphService()
        limit = 10
        
        with patch('main.mcp__neo4j_database__read_neo4j_cypher') as mock_cypher:
            mock_cypher.return_value = []
            
            # Act
            service.get_persons_with_stats(limit=limit)
            
            # Assert
            call_args = mock_cypher.call_args
            query, params = call_args[0]
            assert "LIMIT $limit" in query
            assert params['limit'] == limit
    
    def test_get_persons_with_min_message_count(self):
        """Test person retrieval with minimum message count filter."""
        # Arrange
        service = Neo4jGraphService()
        min_count = 20
        
        with patch('main.mcp__neo4j_database__read_neo4j_cypher') as mock_cypher:
            mock_cypher.return_value = []
            
            # Act
            service.get_persons_with_stats(min_message_count=min_count)
            
            # Assert
            call_args = mock_cypher.call_args
            query, params = call_args[0]
            assert "p.message_count >= $min_message_count" in query
            assert params['min_message_count'] == min_count
    
    def test_get_persons_with_both_filters(self):
        """Test person retrieval with both limit and min_message_count."""
        # Arrange
        service = Neo4jGraphService()
        limit = 5
        min_count = 30
        
        with patch('main.mcp__neo4j_database__read_neo4j_cypher') as mock_cypher:
            mock_cypher.return_value = []
            
            # Act
            service.get_persons_with_stats(limit=limit, min_message_count=min_count)
            
            # Assert
            call_args = mock_cypher.call_args
            query, params = call_args[0]
            assert "p.message_count >= $min_message_count" in query
            assert "LIMIT $limit" in query
            assert params['limit'] == limit
            assert params['min_message_count'] == min_count
    
    def test_get_persons_exception_handling(self):
        """Test error handling when Neo4j query fails."""
        # Arrange
        service = Neo4jGraphService()
        
        with patch('main.mcp__neo4j_database__read_neo4j_cypher') as mock_cypher:
            mock_cypher.side_effect = Exception("Neo4j connection failed")
            
            # Act
            result = service.get_persons_with_stats()
            
            # Assert
            assert result == []
            mock_cypher.assert_called_once()
    
    def test_get_persons_fallback_to_mock_data(self):
        """Test fallback to mock data when MCP tools not available."""
        # Arrange
        service = Neo4jGraphService()
        
        # Act
        with patch('main.mcp__neo4j_database__read_neo4j_cypher', side_effect=ImportError):
            result = service.get_persons_with_stats()
        
        # Assert
        assert isinstance(result, list)
        assert len(result) > 0
        assert all('id' in person for person in result)
        assert all('name' in person for person in result)
    
    def test_get_persons_mock_data_with_filters(self):
        """Test mock data filtering works correctly."""
        # Arrange
        service = Neo4jGraphService()
        
        # Act - test with minimum message count filter
        with patch('main.mcp__neo4j_database__read_neo4j_cypher', side_effect=ImportError):
            result = service.get_persons_with_stats(min_message_count=40, limit=2)
        
        # Assert
        assert len(result) <= 2
        assert all(person['message_count'] >= 40 for person in result)
    
    def test_get_topics_with_stats_success(self):
        """Test successful topic retrieval with stats."""
        # Arrange
        service = Neo4jGraphService()
        expected_data = [
            {
                'id': 'topic1',
                'name': 'Machine Learning',
                'activity_level': 0.8,
                'message_count': 128
            }
        ]
        
        with patch('main.mcp__neo4j_database__read_neo4j_cypher') as mock_cypher:
            mock_cypher.return_value = expected_data
            
            # Act
            result = service.get_topics_with_stats()
            
            # Assert
            assert result == expected_data
            mock_cypher.assert_called_once()
            
            # Verify query structure
            call_args = mock_cypher.call_args
            query = call_args[0][0]
            assert "MATCH (t:Topic)" in query
            assert "RETURN t.id as id, t.name as name" in query
            assert "ORDER BY t.activity_level DESC" in query
    
    def test_get_topics_with_activity_filter(self):
        """Test topic retrieval with activity level filter."""
        # Arrange
        service = Neo4jGraphService()
        min_activity = 0.5
        
        with patch('main.mcp__neo4j_database__read_neo4j_cypher') as mock_cypher:
            mock_cypher.return_value = []
            
            # Act
            service.get_topics_with_stats(min_activity_level=min_activity)
            
            # Assert
            call_args = mock_cypher.call_args
            query, params = call_args[0]
            assert "t.activity_level >= $min_activity_level" in query
            assert params['min_activity_level'] == min_activity
    
    def test_get_topics_fallback_to_mock_data(self):
        """Test topics fallback to mock data when MCP not available."""
        # Arrange
        service = Neo4jGraphService()
        
        # Act
        with patch('main.mcp__neo4j_database__read_neo4j_cypher', side_effect=ImportError):
            result = service.get_topics_with_stats()
        
        # Assert
        assert isinstance(result, list)
        assert len(result) > 0
        assert all('id' in topic for topic in result)
        assert all('activity_level' in topic for topic in result)