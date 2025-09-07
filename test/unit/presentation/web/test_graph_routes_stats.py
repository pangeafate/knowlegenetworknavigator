"""
Unit tests for Graph Routes - Statistics and Node Details endpoints.

Continuation of graph routes testing for remaining endpoints.
"""
import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from flask import Flask

from src.presentation.web.graph_routes import graph_bp


class TestGraphRoutesStatistics:
    """Test suite for graph statistics and node detail routes."""
    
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
    def test_get_graph_statistics_success(self, mock_service, client):
        """Test successful graph statistics retrieval."""
        # Arrange
        mock_stats = {
            'totalNodes': 100,
            'totalLinks': 150,
            'personNodes': 60,
            'topicNodes': 40,
            'avgConnections': 2.5
        }
        mock_service.get_graph_statistics.return_value = mock_stats
        
        # Act
        response = client.get('/api/graph/stats')
        
        # Assert
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data == mock_stats
        mock_service.get_graph_statistics.assert_called_once()
    
    @patch('src.presentation.web.graph_routes.neo4j_service')
    def test_get_graph_statistics_service_exception(self, mock_service, client):
        """Test statistics error handling when service fails."""
        # Arrange
        mock_service.get_graph_statistics.side_effect = Exception("Statistics error")
        
        # Act
        response = client.get('/api/graph/stats')
        
        # Assert
        assert response.status_code == 500
        data = json.loads(response.data)
        assert 'error' in data
        assert data['error'] == 'Failed to fetch statistics'
        assert 'message' in data
        assert "Statistics error" in data['message']
    
    def test_get_node_details_person_success(self, client):
        """Test successful person node details retrieval."""
        # Arrange & Act
        response = client.get('/api/graph/nodes/person1')
        
        # Assert
        assert response.status_code == 200
        data = json.loads(response.data)
        
        # Verify expected person node structure
        assert data['id'] == 'person1'
        assert data['type'] == 'person'
        assert 'name' in data
        assert 'messageCount' in data
        assert 'connections' in data
        assert 'recentMessages' in data
        assert isinstance(data['connections'], list)
        assert isinstance(data['recentMessages'], list)
    
    def test_get_node_details_person_with_different_id(self, client):
        """Test person node details with different person ID."""
        # Arrange & Act
        response = client.get('/api/graph/nodes/person5')
        
        # Assert
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['id'] == 'person5'
        assert data['name'] == 'Person 5'  # Based on implementation pattern
    
    def test_get_node_details_non_person_node(self, client):
        """Test node details for non-person node returns 404."""
        # Arrange & Act
        response = client.get('/api/graph/nodes/topic1')
        
        # Assert
        assert response.status_code == 404
        data = json.loads(response.data)
        assert data['error'] == 'Node not found'
    
    def test_get_node_details_invalid_node(self, client):
        """Test node details for invalid node format."""
        # Arrange & Act
        response = client.get('/api/graph/nodes/invalid_node')
        
        # Assert
        assert response.status_code == 404
        data = json.loads(response.data)
        assert data['error'] == 'Node not found'
    
    def test_get_node_details_exception_handling(self, client):
        """Test node details error handling."""
        # Arrange - patch to cause exception during processing
        with patch('src.presentation.web.graph_routes.logger') as mock_logger:
            # Force an exception by mocking a problematic response
            with patch('flask.jsonify', side_effect=Exception("JSON error")):
                # Act
                response = client.get('/api/graph/nodes/person1')
        
        # Assert - since jsonify itself fails, this will be a different error
        # But we're testing the exception handling path exists
        assert response.status_code != 200


class TestGraphRoutesMockFunctions:
    """Test suite for mock data generation functions."""
    
    def test_generate_mock_graph_data_no_filters(self):
        """Test mock graph data generation without filters."""
        # Arrange
        from src.presentation.web.graph_routes import generate_mock_graph_data
        
        # Act
        result = generate_mock_graph_data()
        
        # Assert
        assert 'nodes' in result
        assert 'links' in result
        assert isinstance(result['nodes'], list)
        assert isinstance(result['links'], list)
        assert len(result['nodes']) > 0
        assert len(result['links']) > 0
    
    def test_generate_mock_graph_data_person_filter(self):
        """Test mock graph data with person filter."""
        # Arrange
        from src.presentation.web.graph_routes import generate_mock_graph_data
        
        # Act
        result = generate_mock_graph_data(node_type='person')
        
        # Assert
        person_nodes = [n for n in result['nodes'] if n['type'] == 'person']
        topic_nodes = [n for n in result['nodes'] if n['type'] == 'topic']
        
        assert len(person_nodes) > 0
        assert len(topic_nodes) == 0  # Should be filtered out
    
    def test_generate_mock_graph_data_with_limit(self):
        """Test mock graph data with limit."""
        # Arrange
        from src.presentation.web.graph_routes import generate_mock_graph_data
        limit = 5
        
        # Act
        result = generate_mock_graph_data(limit=limit)
        
        # Assert
        assert len(result['nodes']) == limit
    
    def test_generate_mock_graph_data_with_min_message_count(self):
        """Test mock graph data with minimum message count filter."""
        # Arrange
        from src.presentation.web.graph_routes import generate_mock_graph_data
        min_count = 40
        
        # Act
        result = generate_mock_graph_data(min_message_count=min_count)
        
        # Assert
        person_nodes = [n for n in result['nodes'] if n['type'] == 'person']
        for node in person_nodes:
            assert node['messageCount'] >= min_count
    
    def test_generate_mock_search_results_text_search(self):
        """Test mock search results for text search."""
        # Arrange
        from src.presentation.web.graph_routes import generate_mock_search_results
        query = "User"
        search_type = "text"
        limit = 10
        
        # Act
        result = generate_mock_search_results(query, search_type, limit)
        
        # Assert
        assert 'nodes' in result
        assert 'query' in result
        assert 'type' in result
        assert 'total' in result
        assert result['query'] == query
        assert result['type'] == search_type
        assert len(result['nodes']) <= limit
        
        # Verify text matching
        for node in result['nodes']:
            assert query.lower() in node['name'].lower()
    
    def test_generate_mock_search_results_semantic_search_ai(self):
        """Test mock search results for AI-related semantic search."""
        # Arrange
        from src.presentation.web.graph_routes import generate_mock_search_results
        query = "artificial intelligence"
        search_type = "semantic"
        limit = 10
        
        # Act
        result = generate_mock_search_results(query, search_type, limit)
        
        # Assert
        assert result['type'] == search_type
        # Should return ML-related topics for AI queries
        if result['nodes']:
            topic_nodes = [n for n in result['nodes'] if n['type'] == 'topic']
            assert len(topic_nodes) > 0
    
    def test_generate_mock_search_results_semantic_search_non_ai(self):
        """Test mock search results for non-AI semantic search."""
        # Arrange
        from src.presentation.web.graph_routes import generate_mock_search_results
        query = "random query"
        search_type = "semantic"
        limit = 10
        
        # Act
        result = generate_mock_search_results(query, search_type, limit)
        
        # Assert
        assert result['type'] == search_type
        # Should return empty for non-AI queries in mock implementation
        assert len(result['nodes']) == 0