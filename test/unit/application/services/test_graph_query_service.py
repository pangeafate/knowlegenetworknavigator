"""
Tests for GraphQueryService.

Tests the application service layer's graph query orchestration with proper
fallback strategy and dependency injection following TDD principles.
"""
import pytest
from unittest.mock import Mock, MagicMock
import time

from src.application.services.graph_query_service import GraphQueryService
from src.application.utils import DataSource


class TestGraphQueryService:
    """Test suite for GraphQueryService following TDD principles."""
    
    @pytest.fixture
    def mock_services(self):
        """Create mock services for dependency injection."""
        neo4j_service = Mock()
        file_service = Mock() 
        data_adapter = Mock()
        return neo4j_service, file_service, data_adapter
    
    @pytest.fixture
    def service(self, mock_services):
        """Create GraphQueryService with injected mocks."""
        neo4j_service, file_service, data_adapter = mock_services
        return GraphQueryService(neo4j_service, file_service, data_adapter)
    
    def test_get_graph_data_uses_file_service_first(self, service, mock_services):
        """Test that file service is tried first as it has complete dataset."""
        neo4j_service, file_service, data_adapter = mock_services
        
        # Setup file service to return data
        file_service.get_persons_with_stats.return_value = [{'id': 'person1', 'name': 'Alice'}]
        file_service.get_topics_with_stats.return_value = [{'id': 'topic1', 'name': 'ML'}]
        file_service.get_relationships_with_stats.return_value = []
        
        # Setup data adapter
        data_adapter.transform_neo4j_to_graph.return_value = {
            'nodes': [{'id': 'person1'}],
            'links': []
        }
        
        result = service.get_graph_data()
        
        # Verify file service was called first
        file_service.get_persons_with_stats.assert_called_once()
        file_service.get_topics_with_stats.assert_called_once()
        file_service.get_relationships_with_stats.assert_called_once()
        
        # Verify Neo4j service was NOT called (file service succeeded)
        neo4j_service.get_persons_with_stats.assert_not_called()
        
        assert result['success'] is True
        assert 'file_persons_real' in result['metadata']['sources_used']
    
    def test_get_graph_data_falls_back_to_neo4j_when_file_fails(self, service, mock_services):
        """Test fallback to Neo4j service when file service fails."""
        neo4j_service, file_service, data_adapter = mock_services
        
        # Setup file service to fail
        file_service.get_persons_with_stats.side_effect = Exception("File service unavailable")
        
        # Setup Neo4j service to succeed
        neo4j_service.get_persons_with_stats.return_value = [{'id': 'person1', 'name': 'Bob'}]
        neo4j_service.get_topics_with_stats.return_value = []
        neo4j_service.get_relationships_with_stats.return_value = []
        
        data_adapter.transform_neo4j_to_graph.return_value = {
            'nodes': [{'id': 'person1'}],
            'links': []
        }
        
        result = service.get_graph_data()
        
        # Verify Neo4j service was called as fallback
        neo4j_service.get_persons_with_stats.assert_called_once()
        
        assert result['success'] is True
        assert 'neo4j_persons_real' in result['metadata']['sources_used']
    
    def test_get_graph_data_returns_empty_when_both_services_fail(self, service, mock_services):
        """Test empty response when both services fail."""
        neo4j_service, file_service, data_adapter = mock_services
        
        # Setup both services to fail
        file_service.get_persons_with_stats.side_effect = Exception("File service failed")
        neo4j_service.get_persons_with_stats.side_effect = Exception("Neo4j service failed")
        
        result = service.get_graph_data()
        
        assert result['success'] is False
        assert result['data']['nodes'] == []
        assert result['data']['links'] == []
        assert result['metadata']['error'] == 'No data sources available'
        assert 'fallback_empty' in result['metadata']['sources_used']
    
    def test_get_graph_data_with_node_type_filter(self, service, mock_services):
        """Test node type filtering functionality."""
        neo4j_service, file_service, data_adapter = mock_services
        
        # Setup file service
        file_service.get_persons_with_stats.return_value = [{'id': 'person1'}]
        file_service.get_topics_with_stats.return_value = []
        file_service.get_relationships_with_stats.return_value = []
        
        # Test person filter
        service.get_graph_data(node_type='person')
        
        # Verify only persons were requested
        file_service.get_persons_with_stats.assert_called_once()
        file_service.get_topics_with_stats.assert_not_called()
    
    def test_get_graph_data_tracks_performance_metrics(self, service, mock_services):
        """Test that performance metrics are tracked and returned."""
        neo4j_service, file_service, data_adapter = mock_services
        
        # Setup services
        file_service.get_persons_with_stats.return_value = [{'id': 'person1'}]
        file_service.get_topics_with_stats.return_value = []
        file_service.get_relationships_with_stats.return_value = []
        
        result = service.get_graph_data()
        
        assert 'performance' in result['metadata']
        assert 'total_duration_ms' in result['metadata']['performance']
        assert result['metadata']['performance']['total_duration_ms'] > 0
    
    def test_get_graph_statistics_delegates_to_services(self, service, mock_services):
        """Test that statistics requests are properly delegated."""
        neo4j_service, file_service, data_adapter = mock_services
        
        result = service.get_graph_statistics()
        
        assert result['success'] is True
        assert 'data' in result
        assert 'metadata' in result
    
    def test_search_graph_returns_placeholder_response(self, service):
        """Test that search returns placeholder until SP_008 implementation.""" 
        result = service.search_graph("test query", "person", 5)
        
        assert result['success'] is True
        assert result['data']['query'] == "test query"
        assert result['data']['search_type'] == "person"
        assert result['data']['total_results'] == 0
        assert result['metadata']['data_source'] == 'search_not_implemented'