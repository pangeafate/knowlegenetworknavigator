"""
Test for /api/graph endpoint - TDD implementation.

Following TDD principle from CLAUDE.md: 
Write failing test first before implementing missing /api/graph endpoint.

This endpoint should serve the same data as /api/graph/data 
to fix Playwright tests expecting window.graph3d to have data.
"""
import pytest
import json
from flask import Flask
from src.presentation.web.app import create_app


class TestApiGraphEndpoint:
    """Test suite for /api/graph endpoint."""
    
    @pytest.fixture
    def app(self):
        """Create Flask app for testing."""
        return create_app()
    
    @pytest.fixture  
    def client(self, app):
        """Create test client."""
        return app.test_client()
    
    def test_api_graph_endpoint_exists(self, client):
        """Test that /api/graph endpoint exists and returns 200."""
        response = client.get('/api/graph')
        assert response.status_code == 200, "Expected /api/graph to return 200, got 404"
        
    def test_api_graph_returns_json(self, client):
        """Test that /api/graph returns valid JSON."""
        response = client.get('/api/graph')
        assert response.content_type == 'application/json'
        
        # Should be able to parse JSON
        data = json.loads(response.data)
        assert isinstance(data, dict)
        
    def test_api_graph_has_nodes_and_links(self, client):
        """Test that /api/graph returns graph structure with nodes and links."""
        response = client.get('/api/graph')
        data = json.loads(response.data)
        
        # Should have the expected 3d-force-graph structure
        assert 'nodes' in data
        assert 'links' in data
        assert isinstance(data['nodes'], list)
        assert isinstance(data['links'], list)
        
    def test_api_graph_returns_same_data_as_api_graph_data(self, client):
        """Test that /api/graph returns the same graph data as contained in /api/graph/data."""
        graph_response = client.get('/api/graph')
        graph_data_response = client.get('/api/graph/data')
        
        # Both should be successful
        assert graph_response.status_code == 200
        assert graph_data_response.status_code == 200
        
        # /api/graph should return direct graph data
        graph_data = json.loads(graph_response.data)
        # /api/graph/data should return wrapped data with metadata
        graph_data_response_body = json.loads(graph_data_response.data)
        
        # The graph data from /api/graph should match the 'data' field from /api/graph/data
        assert graph_data_response_body.get('success') == True
        assert 'data' in graph_data_response_body
        assert graph_data == graph_data_response_body['data']
        
    def test_api_graph_has_meaningful_data(self, client):
        """Test that /api/graph returns meaningful data (not empty graph)."""
        response = client.get('/api/graph')
        data = json.loads(response.data)
        
        # Should have some nodes and links for the tests to pass
        assert len(data['nodes']) > 0, "Expected non-empty nodes array"
        assert len(data['links']) > 0, "Expected non-empty links array"
        
        # Nodes should have expected structure (person nodes from current implementation)
        for node in data['nodes']:
            assert 'id' in node
            # Current implementation has person nodes with these fields
            assert 'name' in node
            assert 'message_count' in node
            
        # Links should have expected structure  
        for link in data['links']:
            assert 'source' in link
            assert 'target' in link
            assert 'type' in link