"""
Test suite for GraphDataService primary data source functionality - TDD Implementation.

This test file focuses on testing the primary data source behavior when the
file service is available and working correctly.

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


class TestGraphDataServicePrimarySource:
    """Test suite for GraphDataService primary source functionality."""

    @pytest.fixture
    def mock_file_service(self):
        """Create mock FileGraphService for testing."""
        mock = Mock()
        mock.get_persons_with_stats.return_value = [
            {
                'id': 'person_1',
                'name': 'John Doe', 
                'message_count': 25,
                'first_seen': '2024-01-01T00:00:00Z',
                'last_seen': '2024-12-31T23:59:59Z'
            },
            {
                'id': 'person_2',
                'name': 'Jane Smith',
                'message_count': 18,
                'first_seen': '2024-01-15T00:00:00Z', 
                'last_seen': '2024-12-30T23:59:59Z'
            }
        ]
        mock.get_topics_with_stats.return_value = [
            {
                'id': 'tech_discussions',
                'name': 'Technology Discussions',
                'activity_level': 0.85,
                'message_count': 45
            }
        ]
        mock.get_relationships_with_stats.return_value = [
            {
                'source': 'person_1',
                'target': 'person_2', 
                'type': 'SENT',
                'strength': 1.0,
                'interaction_count': 5
            }
        ]
        return mock

    @pytest.fixture
    def mock_neo4j_service(self):
        """Create mock Neo4jGraphService for testing."""
        mock = Mock()
        mock.get_persons_with_stats.return_value = []  # Should not be called when file service works
        mock.get_topics_with_stats.return_value = []
        mock.get_relationships_with_stats.return_value = []
        return mock

    @pytest.fixture
    def graph_data_service(self, mock_file_service, mock_neo4j_service):
        """Create GraphDataService instance with mocked dependencies."""
        if GraphDataService is None:
            pytest.skip("GraphDataService not implemented yet")
        return GraphDataService(
            file_graph_service=mock_file_service,
            neo4j_graph_service=mock_neo4j_service
        )

    @pytest.mark.skipif(GraphDataService is None, reason="GraphDataService not implemented yet")
    def test_get_persons_data_returns_file_service_data_when_available(self, graph_data_service, mock_file_service):
        """Test that get_persons_with_stats returns file service data when available."""
        # Act
        result = graph_data_service.get_persons_with_stats()
        
        # Assert
        assert result is not None
        assert len(result) == 2
        assert result[0]['name'] == 'John Doe'
        assert result[1]['name'] == 'Jane Smith'
        
        # Verify file service was called
        mock_file_service.get_persons_with_stats.assert_called_once()

    @pytest.mark.skipif(GraphDataService is None, reason="GraphDataService not implemented yet")
    def test_get_persons_data_passes_parameters_to_file_service(self, graph_data_service, mock_file_service):
        """Test that parameters are correctly passed to file service."""
        # Act
        graph_data_service.get_persons_with_stats(
            limit=10,
            min_message_count=5,
            expertise_threshold=0.7
        )
        
        # Assert - verify parameters were passed through
        mock_file_service.get_persons_with_stats.assert_called_once_with(
            limit=10,
            min_message_count=5,
            expertise_threshold=0.7
        )

    @pytest.mark.skipif(GraphDataService is None, reason="GraphDataService not implemented yet")
    def test_get_topics_data_returns_file_service_data_when_available(self, graph_data_service, mock_file_service):
        """Test that get_topics_with_stats returns file service data when available."""
        # Act
        result = graph_data_service.get_topics_with_stats()
        
        # Assert
        assert result is not None
        assert len(result) == 1
        assert result[0]['name'] == 'Technology Discussions'
        assert result[0]['activity_level'] == 0.85
        
        # Verify file service was called
        mock_file_service.get_topics_with_stats.assert_called_once()

    @pytest.mark.skipif(GraphDataService is None, reason="GraphDataService not implemented yet")
    def test_get_topics_data_passes_limit_parameter_to_file_service(self, graph_data_service, mock_file_service):
        """Test that limit parameter is passed to topics file service call."""
        # Act
        graph_data_service.get_topics_with_stats(limit=5)
        
        # Assert
        mock_file_service.get_topics_with_stats.assert_called_once_with(limit=5)

    @pytest.mark.skipif(GraphDataService is None, reason="GraphDataService not implemented yet")
    def test_get_relationships_data_returns_file_service_data_when_available(self, graph_data_service, mock_file_service):
        """Test that get_relationships_with_stats returns file service data when available."""
        # Act
        result = graph_data_service.get_relationships_with_stats()
        
        # Assert
        assert result is not None
        assert len(result) == 1
        assert result[0]['source'] == 'person_1'
        assert result[0]['target'] == 'person_2'
        assert result[0]['strength'] == 1.0
        
        # Verify file service was called
        mock_file_service.get_relationships_with_stats.assert_called_once()

    @pytest.mark.skipif(GraphDataService is None, reason="GraphDataService not implemented yet")
    def test_get_relationships_data_passes_limit_parameter_to_file_service(self, graph_data_service, mock_file_service):
        """Test that limit parameter is passed to relationships file service call."""
        # Act
        graph_data_service.get_relationships_with_stats(limit=20)
        
        # Assert
        mock_file_service.get_relationships_with_stats.assert_called_once_with(limit=20)

    @pytest.mark.skipif(GraphDataService is None, reason="GraphDataService not implemented yet")
    def test_neo4j_service_not_called_when_file_service_succeeds(self, graph_data_service, mock_neo4j_service):
        """Test that Neo4j service is not called when file service provides data."""
        # Act
        graph_data_service.get_persons_with_stats()
        graph_data_service.get_topics_with_stats()
        graph_data_service.get_relationships_with_stats()
        
        # Assert - Neo4j service should not be called
        mock_neo4j_service.get_persons_with_stats.assert_not_called()
        mock_neo4j_service.get_topics_with_stats.assert_not_called()
        mock_neo4j_service.get_relationships_with_stats.assert_not_called()