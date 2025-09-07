"""
Unit tests for Neo4jGraphService mock data methods.

Tests for private mock data methods to ensure complete coverage.
"""
import pytest
from src.infrastructure.adapters.neo4j_graph_service import Neo4jGraphService


class TestNeo4jGraphServiceMockMethods:
    """Test suite for Neo4jGraphService mock data methods."""
    
    def test_get_mock_persons_data_no_filters(self):
        """Test mock persons data without filters."""
        # Arrange
        service = Neo4jGraphService()
        
        # Act
        result = service._get_mock_persons_data(limit=None, min_message_count=None)
        
        # Assert
        assert isinstance(result, list)
        assert len(result) == 3  # Based on implementation
        
        # Verify structure
        for person in result:
            assert 'id' in person
            assert 'name' in person
            assert 'message_count' in person
            assert 'first_seen' in person
            assert 'last_seen' in person
    
    def test_get_mock_persons_data_with_limit(self):
        """Test mock persons data with limit filter."""
        # Arrange
        service = Neo4jGraphService()
        limit = 2
        
        # Act
        result = service._get_mock_persons_data(limit=limit, min_message_count=None)
        
        # Assert
        assert len(result) == limit
    
    def test_get_mock_persons_data_with_min_message_count(self):
        """Test mock persons data with message count filter."""
        # Arrange
        service = Neo4jGraphService()
        min_count = 40
        
        # Act
        result = service._get_mock_persons_data(limit=None, min_message_count=min_count)
        
        # Assert
        for person in result:
            assert person['message_count'] >= min_count
    
    def test_get_mock_persons_data_with_both_filters(self):
        """Test mock persons data with both filters applied."""
        # Arrange
        service = Neo4jGraphService()
        limit = 1
        min_count = 40
        
        # Act
        result = service._get_mock_persons_data(limit=limit, min_message_count=min_count)
        
        # Assert
        assert len(result) <= limit
        for person in result:
            assert person['message_count'] >= min_count
    
    def test_get_mock_persons_data_filters_out_all_records(self):
        """Test filters that exclude all records."""
        # Arrange
        service = Neo4jGraphService()
        min_count = 1000  # Higher than any mock data
        
        # Act
        result = service._get_mock_persons_data(limit=None, min_message_count=min_count)
        
        # Assert
        assert result == []
    
    def test_get_mock_topics_data_no_filters(self):
        """Test mock topics data without filters."""
        # Arrange
        service = Neo4jGraphService()
        
        # Act
        result = service._get_mock_topics_data(limit=None, min_activity_level=None)
        
        # Assert
        assert isinstance(result, list)
        assert len(result) == 2  # Based on implementation
        
        # Verify structure
        for topic in result:
            assert 'id' in topic
            assert 'name' in topic
            assert 'activity_level' in topic
            assert 'message_count' in topic
    
    def test_get_mock_topics_data_with_limit(self):
        """Test mock topics data with limit."""
        # Arrange
        service = Neo4jGraphService()
        limit = 1
        
        # Act
        result = service._get_mock_topics_data(limit=limit, min_activity_level=None)
        
        # Assert
        assert len(result) == limit
    
    def test_get_mock_topics_data_with_activity_filter(self):
        """Test mock topics data with activity level filter."""
        # Arrange
        service = Neo4jGraphService()
        min_activity = 0.7
        
        # Act
        result = service._get_mock_topics_data(limit=None, min_activity_level=min_activity)
        
        # Assert
        for topic in result:
            assert topic['activity_level'] >= min_activity
    
    def test_get_mock_topics_data_high_activity_filter(self):
        """Test mock topics data with high activity filter that excludes some records."""
        # Arrange
        service = Neo4jGraphService()
        min_activity = 0.9  # Higher than some mock data
        
        # Act
        result = service._get_mock_topics_data(limit=None, min_activity_level=min_activity)
        
        # Assert
        # Should only include topics with activity >= 0.9
        for topic in result:
            assert topic['activity_level'] >= min_activity
    
    def test_get_mock_relationships_data_no_limit(self):
        """Test mock relationships data without limit."""
        # Arrange
        service = Neo4jGraphService()
        
        # Act
        result = service._get_mock_relationships_data(limit=None)
        
        # Assert
        assert isinstance(result, list)
        assert len(result) == 3  # Based on implementation
        
        # Verify structure
        for rel in result:
            assert 'source' in rel
            assert 'target' in rel
            assert 'type' in rel
            assert 'strength' in rel
            assert 'interaction_count' in rel
    
    def test_get_mock_relationships_data_with_limit(self):
        """Test mock relationships data with limit."""
        # Arrange
        service = Neo4jGraphService()
        limit = 2
        
        # Act
        result = service._get_mock_relationships_data(limit=limit)
        
        # Assert
        assert len(result) == limit
    
    def test_get_mock_relationships_data_zero_limit(self):
        """Test mock relationships data with zero limit."""
        # Arrange
        service = Neo4jGraphService()
        limit = 0
        
        # Act
        result = service._get_mock_relationships_data(limit=limit)
        
        # Assert
        assert result == []
    
    def test_mock_data_consistency(self):
        """Test that mock data is consistent across calls."""
        # Arrange
        service = Neo4jGraphService()
        
        # Act
        persons1 = service._get_mock_persons_data(None, None)
        persons2 = service._get_mock_persons_data(None, None)
        
        topics1 = service._get_mock_topics_data(None, None)
        topics2 = service._get_mock_topics_data(None, None)
        
        # Assert
        assert persons1 == persons2
        assert topics1 == topics2
    
    def test_mock_data_types_correct(self):
        """Test that mock data has correct types."""
        # Arrange
        service = Neo4jGraphService()
        
        # Act
        persons = service._get_mock_persons_data(None, None)
        topics = service._get_mock_topics_data(None, None)
        relationships = service._get_mock_relationships_data(None)
        stats = service._get_mock_statistics()
        
        # Assert persons data types
        for person in persons:
            assert isinstance(person['message_count'], int)
            assert isinstance(person['id'], str)
            assert isinstance(person['name'], str)
        
        # Assert topics data types
        for topic in topics:
            assert isinstance(topic['activity_level'], float)
            assert isinstance(topic['message_count'], int)
        
        # Assert relationships data types
        for rel in relationships:
            assert isinstance(rel['strength'], float)
            assert isinstance(rel['interaction_count'], int)
        
        # Assert statistics data types
        assert isinstance(stats['totalNodes'], int)
        assert isinstance(stats['avgConnections'], float)