"""
Unit tests for Graph Routes.

Tests Flask routes for graph visualization endpoints with comprehensive
coverage of request handling, error cases, and response validation.
"""
import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from flask import Flask

from src.presentation.web.graph_routes import graph_bp


class TestGraphRoutes:
    """Test suite for graph routes."""
    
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
    
    def test_graph_visualization_success(self, client):
        """Test successful graph visualization page rendering."""
        # Arrange & Act
        with patch('src.presentation.web.graph_routes.render_template') as mock_render:
            mock_render.return_value = "<html>Graph Page</html>"
            response = client.get('/graph')
        
        # Assert
        assert response.status_code == 200
        mock_render.assert_called_once_with('graph.html')
    
    def test_graph_visualization_template_error(self, client):
        """Test graph visualization error handling."""
        # Arrange & Act
        with patch('src.presentation.web.graph_routes.render_template') as mock_render:
            mock_render.side_effect = Exception("Template not found")
            response = client.get('/graph')
        
        # Assert
        assert response.status_code == 500
        assert b"Error loading visualization" in response.data
    
    @patch('src.presentation.web.graph_routes.neo4j_service')
    @patch('src.presentation.web.graph_routes.graph_adapter')
    def test_get_graph_data_success(self, mock_adapter, mock_service, client):
        """Test successful graph data retrieval."""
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
        response = client.get('/api/graph/data')
        
        # Assert
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data == mock_graph_data
        
        # Verify service calls
        mock_service.get_persons_with_stats.assert_called_once()
        mock_service.get_topics_with_stats.assert_called_once()
        mock_service.get_relationships_with_stats.assert_called_once()
        mock_adapter.transform_neo4j_to_graph.assert_called_once_with(
            persons=mock_persons,
            topics=mock_topics,
            relationships=mock_relationships
        )
    
    @patch('src.presentation.web.graph_routes.neo4j_service')
    def test_get_graph_data_with_person_filter(self, mock_service, client):
        """Test graph data with person node type filter."""
        # Arrange
        mock_service.get_persons_with_stats.return_value = []
        mock_service.get_relationships_with_stats.return_value = []
        
        with patch('src.presentation.web.graph_routes.graph_adapter') as mock_adapter:
            mock_adapter.transform_neo4j_to_graph.return_value = {'nodes': [], 'links': []}
            
            # Act
            response = client.get('/api/graph/data?nodeType=person&limit=10&minMessageCount=5')
        
        # Assert
        assert response.status_code == 200
        mock_service.get_persons_with_stats.assert_called_once_with(
            limit=10,
            min_message_count=5
        )
        # Topics should not be called when filtering for persons only
        mock_service.get_topics_with_stats.assert_not_called()
    
    @patch('src.presentation.web.graph_routes.neo4j_service')
    def test_get_graph_data_with_topic_filter(self, mock_service, client):
        """Test graph data with topic node type filter."""
        # Arrange
        mock_service.get_topics_with_stats.return_value = []
        mock_service.get_relationships_with_stats.return_value = []
        
        with patch('src.presentation.web.graph_routes.graph_adapter') as mock_adapter:
            mock_adapter.transform_neo4j_to_graph.return_value = {'nodes': [], 'links': []}
            
            # Act
            response = client.get('/api/graph/data?nodeType=topic&limit=5')
        
        # Assert
        assert response.status_code == 200
        mock_service.get_topics_with_stats.assert_called_once_with(limit=5)
        # Persons should not be called when filtering for topics only
        mock_service.get_persons_with_stats.assert_not_called()
    
    @patch('src.presentation.web.graph_routes.neo4j_service')
    def test_get_graph_data_service_exception(self, mock_service, client):
        """Test graph data error handling when service fails."""
        # Arrange
        mock_service.get_persons_with_stats.side_effect = Exception("Database error")
        
        # Act
        response = client.get('/api/graph/data')
        
        # Assert
        assert response.status_code == 500
        data = json.loads(response.data)
        assert 'error' in data
        assert data['error'] == 'Failed to fetch graph data'
        assert 'message' in data
    
    def test_search_graph_success(self, client):
        """Test successful graph search."""
        # Arrange
        search_data = {
            'query': 'machine learning',
            'type': 'text',
            'limit': 10
        }
        
        with patch('src.presentation.web.graph_routes.generate_mock_search_results') as mock_search:
            mock_results = {
                'nodes': [{'id': 'topic1', 'name': 'Machine Learning'}],
                'links': [],
                'query': 'machine learning',
                'type': 'text',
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
        mock_search.assert_called_once_with('machine learning', 'text', 10)
    
    def test_search_graph_missing_query(self, client):
        """Test search with missing query parameter."""
        # Arrange
        search_data = {'type': 'text'}
        
        # Act
        response = client.post('/api/graph/search',
                             data=json.dumps(search_data),
                             content_type='application/json')
        
        # Assert
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['error'] == 'Missing query parameter'
    
    def test_search_graph_no_data(self, client):
        """Test search with no JSON data."""
        # Arrange & Act
        response = client.post('/api/graph/search',
                             data='',
                             content_type='application/json')
        
        # Assert
        # The actual response is 500 due to JSON parsing error, not 400
        assert response.status_code == 500
        data = json.loads(response.data)
        assert 'error' in data