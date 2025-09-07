"""
Unit tests for Neo4jGraphService relationships and statistics methods.

Continuation of test coverage for relationships and statistics functionality.
"""
import pytest
from typing import List, Dict, Any
from unittest.mock import Mock, patch, MagicMock

from src.infrastructure.adapters.neo4j_graph_service import Neo4jGraphService


class TestNeo4jGraphServiceRelationships:
    """Test suite for Neo4jGraphService relationship methods."""
    
    def test_get_relationships_with_stats_success(self):
        """Test successful relationship retrieval."""
        # Arrange
        service = Neo4jGraphService()
        expected_data = [
            {
                'source': 'person1',
                'target': 'person2',
                'type': 'REPLIED_TO',
                'strength': 0.7,
                'interaction_count': 23
            }
        ]
        with patch('main.mcp__neo4j_database__read_neo4j_cypher') as mock_cypher:
            mock_cypher.return_value = expected_data
            
            # Act
            result = service.get_relationships_with_stats()
        
        # Assert
        assert result == expected_data
        mock_cypher.assert_called_once()
        
        # Verify query structure
        call_args = mock_cypher.call_args
        query = call_args[0][0]
        assert "MATCH (source)-[r]->(target)" in query
        assert "RETURN source.id as source, target.id as target" in query
        assert "type(r) as type" in query
    
    def test_get_relationships_with_type_filter(self):
        """Test relationship retrieval with type filtering."""
        # Arrange
        service = Neo4jGraphService()
        rel_types = ['REPLIED_TO', 'MENTIONED']
        
        with patch('main.mcp__neo4j_database__read_neo4j_cypher') as mock_cypher:
            mock_cypher.return_value = []
            
            # Act
            service.get_relationships_with_stats(relationship_types=rel_types)
        
        # Assert
        call_args = mock_cypher.call_args
        query, params = call_args[0]
        assert "type(r) IN $relationship_types" in query
        assert params['relationship_types'] == rel_types
    
    def test_get_relationships_with_limit(self):
        """Test relationship retrieval with limit."""
        # Arrange
        service = Neo4jGraphService()
        limit = 50
        
        with patch('main.mcp__neo4j_database__read_neo4j_cypher') as mock_cypher:
            mock_cypher.return_value = []
            
            # Act
            service.get_relationships_with_stats(limit=limit)
        
        # Assert
        call_args = mock_cypher.call_args
        query, params = call_args[0]
        assert "LIMIT $limit" in query
        assert params['limit'] == limit
    
    def test_get_relationships_exception_handling(self):
        """Test relationship error handling."""
        # Arrange
        service = Neo4jGraphService()
        with patch('main.mcp__neo4j_database__read_neo4j_cypher') as mock_cypher:
            mock_cypher.side_effect = Exception("Database error")
            
            # Act
            result = service.get_relationships_with_stats()
        
        # Assert
        assert result == []
        mock_cypher.assert_called_once()
    
    def test_get_relationships_fallback_to_mock(self):
        """Test relationships fallback to mock data."""
        # Arrange
        service = Neo4jGraphService()
        
        # Act
        with patch('main.mcp__neo4j_database__read_neo4j_cypher', side_effect=ImportError):
            result = service.get_relationships_with_stats()
        
        # Assert
        assert isinstance(result, list)
        assert len(result) > 0
        assert all('source' in rel for rel in result)
        assert all('target' in rel for rel in result)
        assert all('type' in rel for rel in result)
    
    def test_get_relationships_mock_data_with_limit(self):
        """Test mock relationship data respects limit."""
        # Arrange
        service = Neo4jGraphService()
        limit = 2
        
        # Act
        with patch('main.mcp__neo4j_database__read_neo4j_cypher', side_effect=ImportError):
            result = service.get_relationships_with_stats(limit=limit)
        
        # Assert
        assert len(result) <= limit


class TestNeo4jGraphServiceStatistics:
    """Test suite for Neo4jGraphService statistics methods."""
    
    def test_get_graph_statistics_success(self):
        """Test successful statistics retrieval."""
        # Arrange
        service = Neo4jGraphService()
        
        # Mock node count query result
        node_data = [
            {'nodeType': 'Person', 'count': 5},
            {'nodeType': 'Topic', 'count': 3},
            {'nodeType': 'Message', 'count': 10}
        ]
        
        # Mock relationship count query result
        rel_data = [{'totalLinks': 8}]
        
        with patch('main.mcp__neo4j_database__read_neo4j_cypher') as mock_cypher:
            mock_cypher.side_effect = [node_data, rel_data]
            
            # Act
            result = service.get_graph_statistics()
        
        # Assert
        assert result['totalNodes'] == 18
        assert result['personNodes'] == 5
        assert result['topicNodes'] == 3
        assert result['messageNodes'] == 10
        assert result['totalLinks'] == 8
        assert result['avgConnections'] == 8 / 5  # totalLinks / personNodes
        assert mock_cypher.call_count == 2
    
    def test_get_graph_statistics_zero_persons(self):
        """Test statistics calculation with zero person nodes."""
        # Arrange
        service = Neo4jGraphService()
        
        node_data = [{'nodeType': 'Topic', 'count': 3}]
        rel_data = [{'totalLinks': 5}]
        
        with patch('main.mcp__neo4j_database__read_neo4j_cypher') as mock_cypher:
            mock_cypher.side_effect = [node_data, rel_data]
            
            # Act
            result = service.get_graph_statistics()
        
        # Assert
        assert result['avgConnections'] == 0
        assert result['personNodes'] == 0
    
    def test_get_graph_statistics_exception_handling(self):
        """Test statistics error handling falls back to mock."""
        # Arrange
        service = Neo4jGraphService()
        
        with patch('main.mcp__neo4j_database__read_neo4j_cypher') as mock_cypher:
            mock_cypher.side_effect = Exception("Query failed")
            
            # Act
            result = service.get_graph_statistics()
        
        # Assert
        expected_mock = service._get_mock_statistics()
        assert result == expected_mock
    
    def test_get_graph_statistics_fallback_to_mock(self):
        """Test statistics fallback when MCP not available."""
        # Arrange
        service = Neo4jGraphService()
        
        # Act
        with patch('main.mcp__neo4j_database__read_neo4j_cypher', side_effect=ImportError):
            result = service.get_graph_statistics()
        
        # Assert
        expected_mock = service._get_mock_statistics()
        assert result == expected_mock
        assert 'totalNodes' in result
        assert 'totalLinks' in result
        assert 'avgConnections' in result
    
    def test_mock_statistics_structure(self):
        """Test mock statistics returns expected structure."""
        # Arrange
        service = Neo4jGraphService()
        
        # Act
        result = service._get_mock_statistics()
        
        # Assert
        required_keys = [
            'totalNodes', 'totalLinks', 'personNodes', 
            'topicNodes', 'messageNodes', 'avgConnections'
        ]
        for key in required_keys:
            assert key in result
            assert isinstance(result[key], (int, float))