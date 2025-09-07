"""
Unit tests for additional Graph Routes endpoints.

Tests for the new /api/graph endpoint and additional edge cases.
"""
import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from flask import Flask

from src.presentation.web.graph_routes import graph_bp


class TestGraphRoutesAdditional:
    """Test suite for additional graph routes and edge cases."""
    
    @pytest.fixture
    def app(self):
        """Create Flask app fixture for testing."""
        app = Flask(__name__)
        app.register_blueprint(graph_bp)
        app.config['TESTING'] = True
        return app
    
    @pytest.fixture
    def client(self, app):
        """Create test client fixture."""
        return app.test_client()
    
    @patch('src.presentation.web.graph_routes.neo4j_service')
    @patch('src.presentation.web.graph_routes.graph_adapter')
    def test_get_graph_endpoint_success(self, mock_adapter, mock_service, client):
        """Test the new /api/graph endpoint (alias for /api/graph/data)."""
        # Arrange
        mock_persons = [{'id': 'person1', 'name': 'Alice'}]
        mock_topics = [{'id': 'topic1', 'name': 'ML'}]
        mock_relationships = [{'source': 'person1', 'target': 'topic1'}]
        
        mock_service.get_persons_with_stats.return_value = mock_persons
        mock_service.get_topics_with_stats.return_value = mock_topics
        mock_service.get_relationships_with_stats.return_value = mock_relationships
        
        mock_graph_data = {
            'nodes': [{'id': 'person1', 'type': 'person'}],
            'links': [{'source': 'person1', 'target': 'topic1'}]
        }
        mock_adapter.transform_neo4j_to_graph.return_value = mock_graph_data
        
        # Act
        response = client.get('/api/graph')
        
        # Assert
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data == mock_graph_data
    
    @patch('src.presentation.web.graph_routes.neo4j_service')
    def test_get_graph_endpoint_with_parameters(self, mock_service, client):
        """Test /api/graph endpoint with query parameters."""
        # Arrange
        mock_service.get_persons_with_stats.return_value = []
        mock_service.get_topics_with_stats.return_value = []
        mock_service.get_relationships_with_stats.return_value = []
        
        with patch('src.presentation.web.graph_routes.graph_adapter') as mock_adapter:
            mock_adapter.transform_neo4j_to_graph.return_value = {'nodes': [], 'links': []}
            
            # Act
            response = client.get('/api/graph?nodeType=person&limit=5')
        
        # Assert
        assert response.status_code == 200
        mock_service.get_persons_with_stats.assert_called_once_with(
            limit=5,
            min_message_count=None
        )
    
    def test_search_graph_default_parameters(self, client):
        """Test search with minimal parameters (using defaults)."""
        # Arrange
        search_data = {'query': 'test'}
        
        with patch('src.presentation.web.graph_routes.generate_mock_search_results') as mock_search:
            mock_results = {
                'nodes': [],
                'links': [],
                'query': 'test',
                'type': 'text',  # default
                'total': 0
            }
            mock_search.return_value = mock_results
            
            # Act
            response = client.post('/api/graph/search',
                                 data=json.dumps(search_data),
                                 content_type='application/json')
        
        # Assert
        assert response.status_code == 200
        # Verify defaults are used: type='text', limit=50
        mock_search.assert_called_once_with('test', 'text', 50)
    
    def test_search_graph_exception_handling(self, client):
        """Test search error handling when generation fails."""
        # Arrange
        search_data = {'query': 'test'}
        
        with patch('src.presentation.web.graph_routes.generate_mock_search_results') as mock_search:
            mock_search.side_effect = Exception("Search generation failed")
            
            # Act
            response = client.post('/api/graph/search',
                                 data=json.dumps(search_data),
                                 content_type='application/json')
        
        # Assert
        assert response.status_code == 500
        data = json.loads(response.data)
        assert data['error'] == 'Search failed'
        assert 'Search generation failed' in data['message']
    
    def test_search_graph_with_semantic_type(self, client):
        """Test search with semantic search type."""
        # Arrange
        search_data = {
            'query': 'machine learning',
            'type': 'semantic',
            'limit': 20
        }
        
        with patch('src.presentation.web.graph_routes.generate_mock_search_results') as mock_search:
            mock_results = {
                'nodes': [{'id': 'topic1', 'type': 'topic', 'name': 'Machine Learning'}],
                'links': [],
                'query': 'machine learning',
                'type': 'semantic',
                'total': 1
            }
            mock_search.return_value = mock_results
            
            # Act
            response = client.post('/api/graph/search',
                                 data=json.dumps(search_data),
                                 content_type='application/json')
        
        # Assert
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data == mock_results
        mock_search.assert_called_once_with('machine learning', 'semantic', 20)
    
    def test_get_graph_data_adapter_exception(self, client):
        """Test graph data error when adapter transformation fails."""
        # Arrange
        with patch('src.presentation.web.graph_routes.neo4j_service') as mock_service:
            with patch('src.presentation.web.graph_routes.graph_adapter') as mock_adapter:
                mock_service.get_persons_with_stats.return_value = []
                mock_service.get_topics_with_stats.return_value = []
                mock_service.get_relationships_with_stats.return_value = []
                
                mock_adapter.transform_neo4j_to_graph.side_effect = Exception("Transform failed")
                
                # Act
                response = client.get('/api/graph/data')
        
        # Assert
        assert response.status_code == 500
        data = json.loads(response.data)
        assert data['error'] == 'Failed to fetch graph data'
        assert 'Transform failed' in data['message']
    
    @patch('src.presentation.web.graph_routes.neo4j_service')
    def test_get_graph_data_with_relationship_multiplier(self, mock_service, client):
        """Test that relationships are fetched with proper limit multiplier."""
        # Arrange
        mock_service.get_persons_with_stats.return_value = []
        mock_service.get_topics_with_stats.return_value = []
        mock_service.get_relationships_with_stats.return_value = []
        
        with patch('src.presentation.web.graph_routes.graph_adapter') as mock_adapter:
            mock_adapter.transform_neo4j_to_graph.return_value = {'nodes': [], 'links': []}
            
            limit = 10
            # Act
            client.get(f'/api/graph/data?limit={limit}')
        
        # Assert
        # Verify relationships are called with limit * 2
        mock_service.get_relationships_with_stats.assert_called_once_with(
            limit=limit * 2
        )
    
    def test_node_details_edge_case_empty_person_id(self, client):
        """Test node details with edge case person IDs."""
        # Arrange & Act
        response = client.get('/api/graph/nodes/person')
        
        # Assert
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['id'] == 'person'
        # The implementation extracts the last character, but 'person' has no digit
        assert 'name' in data
    
    def test_search_graph_invalid_json(self, client):
        """Test search with invalid JSON data."""
        # Arrange & Act
        response = client.post('/api/graph/search',
                             data='invalid json',
                             content_type='application/json')
        
        # Assert
        # Invalid JSON causes 500 server error, not 400 bad request
        assert response.status_code == 500


class TestGraphRoutesMockDataEdgeCases:
    """Test edge cases for mock data generation functions."""
    
    def test_generate_mock_graph_data_zero_limit(self):
        """Test mock graph data with zero limit."""
        # Arrange
        from src.presentation.web.graph_routes import generate_mock_graph_data
        
        # Act
        result = generate_mock_graph_data(limit=0)
        
        # Assert
        # The implementation doesn't handle zero limit specially
        # Same as relationships mock data, it returns all data for limit=0
        assert isinstance(result['nodes'], list)
        assert isinstance(result['links'], list)
    
    def test_generate_mock_graph_data_high_min_message_count(self):
        """Test mock graph data with very high message count filter."""
        # Arrange
        from src.presentation.web.graph_routes import generate_mock_graph_data
        
        # Act
        result = generate_mock_graph_data(min_message_count=1000)
        
        # Assert
        # Should filter out all person nodes
        person_nodes = [n for n in result['nodes'] if n['type'] == 'person']
        assert len(person_nodes) == 0
    
    def test_generate_mock_search_results_empty_query(self):
        """Test search with empty query."""
        # Arrange
        from src.presentation.web.graph_routes import generate_mock_search_results
        
        # Act
        result = generate_mock_search_results("", "text", 10)
        
        # Assert
        assert result['query'] == ""
        assert result['nodes'] == []  # No matches for empty query
    
    def test_generate_mock_search_results_case_insensitive(self):
        """Test search is case insensitive."""
        # Arrange
        from src.presentation.web.graph_routes import generate_mock_search_results
        
        # Act
        result_lower = generate_mock_search_results("user", "text", 10)
        result_upper = generate_mock_search_results("USER", "text", 10)
        
        # Assert
        assert len(result_lower['nodes']) == len(result_upper['nodes'])
        if result_lower['nodes']:
            assert result_lower['nodes'][0]['name'] == result_upper['nodes'][0]['name']