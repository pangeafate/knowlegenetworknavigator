"""
Test suite for GraphDataService fallback functionality - TDD Implementation.

This test file focuses on testing the fallback behavior when the primary
file service fails or returns empty data, ensuring the service falls back
to Neo4j as the secondary data source.

Tests will initially FAIL until the service is implemented.
"""
import pytest
from unittest.mock import Mock
from typing import Dict, List, Any

# Import the service that DOESN'T EXIST YET - this will initially fail
try:
    from src.application.services.graph_data_service import GraphDataService
except ImportError:
    # Expected failure during TDD Red phase
    GraphDataService = None


class TestGraphDataServiceFallback:
    """Test suite for GraphDataService fallback functionality."""

    @pytest.fixture
    def mock_neo4j_service(self):
        """Create mock Neo4jGraphService with fallback data."""
        mock = Mock()
        mock.get_persons_with_stats.return_value = [
            {
                'id': 'neo4j_person_1',
                'name': 'Neo4j Person',
                'message_count': 10,
                'first_seen': '2024-01-01T00:00:00Z',
                'last_seen': '2024-12-31T23:59:59Z'
            }
        ]
        mock.get_topics_with_stats.return_value = [
            {
                'id': 'neo4j_topic',
                'name': 'Neo4j Topic',
                'activity_level': 0.65,
                'message_count': 20
            }
        ]
        mock.get_relationships_with_stats.return_value = [
            {
                'source': 'neo4j_person_1',
                'target': 'neo4j_person_2',
                'type': 'SENT',
                'strength': 0.8,
                'interaction_count': 3
            }
        ]
        return mock

    @pytest.fixture
    def graph_data_service(self, mock_neo4j_service):
        """Create GraphDataService instance with mocked dependencies."""
        if GraphDataService is None:
            pytest.skip("GraphDataService not implemented yet")
            
        # Create a file service that will fail
        failing_file_service = Mock()
        
        return GraphDataService(
            file_graph_service=failing_file_service,
            neo4j_graph_service=mock_neo4j_service
        )

    @pytest.mark.skipif(GraphDataService is None, reason="GraphDataService not implemented yet")
    def test_get_persons_data_falls_back_to_neo4j_when_file_service_fails(
        self, graph_data_service, mock_neo4j_service
    ):
        """Test fallback to Neo4j when file service raises exception."""
        # Arrange - make file service fail
        graph_data_service.file_graph_service.get_persons_with_stats.side_effect = Exception("File service failed")
        
        # Act
        result = graph_data_service.get_persons_with_stats()
        
        # Assert
        assert result is not None
        assert len(result) == 1
        assert result[0]['name'] == 'Neo4j Person'
        
        # Verify Neo4j service was called as fallback
        mock_neo4j_service.get_persons_with_stats.assert_called_once()

    @pytest.mark.skipif(GraphDataService is None, reason="GraphDataService not implemented yet")
    def test_get_persons_data_falls_back_to_neo4j_when_file_service_returns_empty(
        self, graph_data_service, mock_neo4j_service
    ):
        """Test fallback to Neo4j when file service returns empty list."""
        # Arrange - make file service return empty data
        graph_data_service.file_graph_service.get_persons_with_stats.return_value = []
        
        # Act
        result = graph_data_service.get_persons_with_stats()
        
        # Assert
        assert result is not None
        assert len(result) == 1
        assert result[0]['name'] == 'Neo4j Person'
        
        # Verify Neo4j service was called as fallback
        mock_neo4j_service.get_persons_with_stats.assert_called_once()

    @pytest.mark.skipif(GraphDataService is None, reason="GraphDataService not implemented yet")
    def test_get_topics_data_falls_back_to_neo4j_when_file_service_fails(
        self, graph_data_service, mock_neo4j_service
    ):
        """Test topics fallback to Neo4j when file service fails."""
        # Arrange
        graph_data_service.file_graph_service.get_topics_with_stats.side_effect = Exception("File service failed")
        
        # Act
        result = graph_data_service.get_topics_with_stats()
        
        # Assert
        assert result is not None
        assert len(result) == 1
        assert result[0]['name'] == 'Neo4j Topic'
        
        # Verify Neo4j service was called
        mock_neo4j_service.get_topics_with_stats.assert_called_once()

    @pytest.mark.skipif(GraphDataService is None, reason="GraphDataService not implemented yet")
    def test_get_relationships_data_falls_back_to_neo4j_when_file_service_fails(
        self, graph_data_service, mock_neo4j_service
    ):
        """Test relationships fallback to Neo4j when file service fails."""
        # Arrange
        graph_data_service.file_graph_service.get_relationships_with_stats.side_effect = Exception("File service failed")
        
        # Act
        result = graph_data_service.get_relationships_with_stats()
        
        # Assert
        assert result is not None
        assert len(result) == 1
        assert result[0]['source'] == 'neo4j_person_1'
        assert result[0]['strength'] == 0.8
        
        # Verify Neo4j service was called
        mock_neo4j_service.get_relationships_with_stats.assert_called_once()

    @pytest.mark.skipif(GraphDataService is None, reason="GraphDataService not implemented yet")
    def test_fallback_passes_parameters_correctly_to_neo4j_service(
        self, graph_data_service, mock_neo4j_service
    ):
        """Test that parameters are correctly passed to Neo4j service during fallback."""
        # Arrange - make file service fail
        graph_data_service.file_graph_service.get_persons_with_stats.side_effect = Exception("File service failed")
        
        # Act
        graph_data_service.get_persons_with_stats(
            limit=15,
            min_message_count=3,
            expertise_threshold=0.6
        )
        
        # Assert - verify parameters were passed to Neo4j service
        mock_neo4j_service.get_persons_with_stats.assert_called_once_with(
            limit=15,
            min_message_count=3,
            expertise_threshold=0.6
        )

    @pytest.mark.skipif(GraphDataService is None, reason="GraphDataService not implemented yet")
    def test_fallback_handles_none_returns_from_file_service(
        self, graph_data_service, mock_neo4j_service
    ):
        """Test fallback behavior when file service returns None."""
        # Arrange
        graph_data_service.file_graph_service.get_persons_with_stats.return_value = None
        
        # Act
        result = graph_data_service.get_persons_with_stats()
        
        # Assert
        assert result is not None
        assert len(result) == 1
        assert result[0]['name'] == 'Neo4j Person'
        
        # Verify Neo4j service was called as fallback
        mock_neo4j_service.get_persons_with_stats.assert_called_once()

    @pytest.mark.skipif(GraphDataService is None, reason="GraphDataService not implemented yet")
    def test_fallback_occurs_independently_for_each_method(self, graph_data_service, mock_neo4j_service):
        """Test that fallback works independently for each data type."""
        # Arrange - make different services fail at different times
        graph_data_service.file_graph_service.get_persons_with_stats.side_effect = Exception("Persons failed")
        graph_data_service.file_graph_service.get_topics_with_stats.return_value = []  # Empty
        graph_data_service.file_graph_service.get_relationships_with_stats.return_value = None  # None
        
        # Act
        persons = graph_data_service.get_persons_with_stats()
        topics = graph_data_service.get_topics_with_stats()
        relationships = graph_data_service.get_relationships_with_stats()
        
        # Assert - all should fallback to Neo4j
        assert len(persons) == 1
        assert len(topics) == 1
        assert len(relationships) == 1
        
        # Verify all Neo4j methods were called
        mock_neo4j_service.get_persons_with_stats.assert_called_once()
        mock_neo4j_service.get_topics_with_stats.assert_called_once()
        mock_neo4j_service.get_relationships_with_stats.assert_called_once()