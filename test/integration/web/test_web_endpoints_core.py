"""
Integration tests for core web endpoints using Testcontainers.

This module tests basic web endpoint functionality including home page,
graph visualization page, and basic routing with real database containers.

Tests cover:
- Flask app startup and configuration with real databases
- Home page redirect functionality
- Graph visualization page rendering
- Basic endpoint routing and response validation
"""
import json
from typing import Any, Dict
from unittest.mock import patch

import pytest
from flask import Flask
from flask.testing import FlaskClient

# # from test.utils.containers import ContainerManager  # Docker removed
from src.presentation.web.app import create_app


@pytest.mark.integration
class TestWebEndpointsCore:
    """Test core web endpoint functionality with real database connections."""
    
    @pytest.fixture
    def flask_app_with_real_dbs(self, container_manager: ContainerManager) -> Flask:
        """Create Flask app configured to use real database containers."""
        # Setup real database connections
        neo4j_driver = container_manager.get_neo4j_client()
        qdrant_client = container_manager.get_qdrant_client()
        
        # Mock MCP tools to use real containers
        def mock_neo4j_read(query: str, params: Dict[str, Any] = None):
            with neo4j_driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
                
        def mock_neo4j_write(query: str, params: Dict[str, Any] = None):
            with neo4j_driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
        
        # Apply patches for the Flask app
        with patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=mock_neo4j_read), \
             patch('mcp__neo4j_database.write_neo4j_cypher', side_effect=mock_neo4j_write):
            
            app = create_app()
            app.config['TESTING'] = True
            return app
    
    @pytest.fixture
    def client(self, flask_app_with_real_dbs: Flask) -> FlaskClient:
        """Create test client for Flask app."""
        return flask_app_with_real_dbs.test_client()
    
    def test_real_home_redirect(self, client: FlaskClient, container_manager: ContainerManager):
        """Test that home page redirects correctly to graph visualization."""
        response = client.get('/')
        
        assert response.status_code == 302  # Redirect
        assert '/graph' in response.location or 'graph' in response.headers.get('Location', '')
    
    def test_real_graph_visualization_page(self, client: FlaskClient, container_manager: ContainerManager):
        """Test that graph visualization page loads correctly."""
        response = client.get('/graph')
        
        assert response.status_code == 200
        assert b'html' in response.data.lower()
        # Should contain graph-related content
        assert b'graph' in response.data.lower() or b'visualization' in response.data.lower()
    
    def test_flask_app_configuration_with_real_databases(self, flask_app_with_real_dbs: Flask):
        """Test that Flask app is properly configured with real database connections."""
        # Verify app is configured for testing
        assert flask_app_with_real_dbs.config['TESTING'] is True
        
        # Verify app has required routes
        with flask_app_with_real_dbs.test_client() as client:
            # Test that basic routes exist
            routes_to_test = ['/', '/graph']
            
            for route in routes_to_test:
                response = client.get(route)
                # Should not return 404 (route exists)
                assert response.status_code != 404
    
    def test_web_app_error_handling(self, client: FlaskClient):
        """Test that web app handles invalid routes gracefully."""
        # Test non-existent route
        response = client.get('/nonexistent_route_12345')
        assert response.status_code == 404
        
        # Test malformed requests
        response = client.post('/graph', data="invalid_json_data")
        # Should handle gracefully (not 500 error)
        assert response.status_code in [400, 404, 405]  # Client error, not server error
    
    def test_app_startup_with_database_connections(self, container_manager: ContainerManager):
        """Test that app starts successfully with real database connections."""
        # Verify database connections are working
        neo4j_driver = container_manager.get_neo4j_client()
        qdrant_client = container_manager.get_qdrant_client()
        
        # Test Neo4j connection
        with neo4j_driver.session() as session:
            result = session.run("RETURN 1 as test")
            record = result.single()
            assert record["test"] == 1
        
        # Test Qdrant connection
        collections = qdrant_client.get_collections()
        assert collections is not None
        
        # App should start successfully with these connections
        with patch('mcp__neo4j_database.read_neo4j_cypher') as mock_read, \
             patch('mcp__neo4j_database.write_neo4j_cypher') as mock_write:
            
            mock_read.return_value = []
            mock_write.return_value = []
            
            app = create_app()
            assert app is not None
            
            with app.test_client() as client:
                response = client.get('/')
                assert response.status_code in [200, 302]  # Success or redirect
    
    def test_basic_content_type_headers(self, client: FlaskClient):
        """Test that endpoints return appropriate content type headers."""
        # Test HTML page
        response = client.get('/graph')
        assert response.status_code == 200
        content_type = response.headers.get('Content-Type', '')
        assert 'text/html' in content_type.lower()
    
    def test_web_app_security_headers(self, client: FlaskClient):
        """Test that basic security headers are present."""
        response = client.get('/graph')
        
        # Check for basic security considerations
        headers = response.headers
        
        # Should not expose sensitive server information
        server_header = headers.get('Server', '')
        assert 'werkzeug' not in server_header.lower()  # Production-like setup
        
        # Response should be successful
        assert response.status_code == 200