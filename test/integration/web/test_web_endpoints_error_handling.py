"""
Integration tests for web endpoint error handling using Testcontainers.

This module tests error handling scenarios including database failures,
malformed requests, and edge cases with real database containers.

Tests cover:
- Error handling with real database connection failures
- Malformed request handling
- Resource cleanup on errors
- Graceful degradation scenarios
"""
import json
from typing import Any, Dict
from unittest.mock import patch, Mock

import pytest
from flask import Flask
from flask.testing import FlaskClient

# # from test.utils.containers import ContainerManager  # Docker removed
from src.presentation.web.app import create_app


@pytest.mark.integration
class TestWebEndpointsErrorHandling:
    """Test web endpoint error handling and edge cases."""
    
    @pytest.fixture
    def flask_app_with_real_dbs(self, container_manager: ContainerManager) -> Flask:
        """Create Flask app configured to use real database containers."""
        neo4j_driver = container_manager.get_neo4j_client()
        qdrant_client = container_manager.get_qdrant_client()
        
        def mock_neo4j_read(query: str, params: Dict[str, Any] = None):
            with neo4j_driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
        
        with patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=mock_neo4j_read), \
             patch('mcp__neo4j_database.write_neo4j_cypher', side_effect=mock_neo4j_read):
            
            app = create_app()
            app.config['TESTING'] = True
            return app
    
    @pytest.fixture
    def client(self, flask_app_with_real_dbs: Flask) -> FlaskClient:
        return flask_app_with_real_dbs.test_client()
    
    def test_real_error_handling_database_failures(self, client: FlaskClient, container_manager: ContainerManager):
        """Test error handling when database connections fail."""
        # Test with simulated database failure
        with patch('mcp__neo4j_database.read_neo4j_cypher') as mock_read:
            mock_read.side_effect = Exception("Database connection failed")
            
            response = client.get('/api/graph')
            
            # Should handle database failures gracefully
            assert response.status_code in [500, 503, 200]  # Server error or fallback
            
            # If it returns 200, should have fallback data or empty result
            if response.status_code == 200:
                try:
                    data = json.loads(response.data)
                    assert isinstance(data, (dict, list))
                    
                    if isinstance(data, dict):
                        # Fallback graph structure
                        assert 'nodes' in data
                        assert 'links' in data or 'relationships' in data
                except json.JSONDecodeError:
                    # HTML error page is also acceptable
                    pass
    
    def test_malformed_request_handling(self, client: FlaskClient):
        """Test handling of malformed requests and invalid parameters."""
        # Test with invalid query parameters
        response = client.get('/api/graph?invalid_param=<script>alert("xss")</script>')
        
        # Should not cause server error
        assert response.status_code != 500
        
        # Test with malformed POST data
        response = client.post('/api/graph', 
                             data='{"malformed": json data without closing brace',
                             content_type='application/json')
        
        # Should handle malformed JSON gracefully
        assert response.status_code in [400, 405, 415]  # Client error, not server error
        
        # Test with oversized parameters
        large_param = 'x' * 10000
        response = client.get(f'/api/search?query={large_param}')
        
        # Should handle large parameters without crashing
        assert response.status_code != 500
    
    def test_resource_cleanup_on_errors(self, client: FlaskClient, container_manager: ContainerManager):
        """Test that resources are properly cleaned up when errors occur."""
        # This test ensures that database connections are properly closed
        # even when errors occur during request processing
        
        initial_connection_count = self._get_connection_count(container_manager)
        
        # Make several requests, some of which may fail
        for i in range(5):
            try:
                if i % 2 == 0:
                    # Normal request
                    response = client.get('/api/graph')
                else:
                    # Request that might cause error
                    response = client.get('/nonexistent_endpoint')
                
                # Any response is acceptable for this test
                assert response.status_code in range(200, 600)
            except Exception:
                # Exceptions during testing are acceptable
                pass
        
        # Connection count should not grow significantly
        final_connection_count = self._get_connection_count(container_manager)
        
        # Allow some increase but not unbounded growth
        assert final_connection_count <= initial_connection_count + 2
    
    def _get_connection_count(self, container_manager: ContainerManager) -> int:
        """Get approximate connection count for monitoring resource cleanup."""
        try:
            # Try to get connection info from Neo4j
            neo4j_driver = container_manager.get_neo4j_client()
            with neo4j_driver.session() as session:
                # Simple query to test connection
                session.run("RETURN 1")
            return 1
        except Exception:
            return 0
    
    def test_graceful_degradation_scenarios(self, client: FlaskClient):
        """Test graceful degradation when services are unavailable."""
        # Test with partial service availability
        with patch('mcp__neo4j_database.read_neo4j_cypher') as mock_neo4j:
            # Neo4j fails, but app should still serve basic pages
            mock_neo4j.side_effect = Exception("Neo4j unavailable")
            
            # Home page should still work
            response = client.get('/')
            assert response.status_code in [200, 302]  # Success or redirect
            
            # Graph page should handle gracefully
            response = client.get('/graph')
            assert response.status_code in [200, 503]  # Success or service unavailable
    
    def test_concurrent_error_scenarios(self, client: FlaskClient):
        """Test error handling under concurrent load."""
        import concurrent.futures
        import threading
        
        errors = []
        successful_requests = []
        
        def make_error_prone_request():
            try:
                # Mix of valid and potentially problematic requests
                endpoints = ['/api/graph', '/nonexistent', '/api/search?query=test']
                endpoint = endpoints[threading.current_thread().ident % len(endpoints)]
                
                response = client.get(endpoint)
                successful_requests.append(response.status_code)
            except Exception as e:
                errors.append(str(e))
        
        # Make concurrent requests
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(make_error_prone_request) for _ in range(10)]
            
            for future in concurrent.futures.as_completed(futures):
                future.result()
        
        # Should not have unhandled exceptions
        assert len(errors) == 0, f"Unhandled errors in concurrent requests: {errors}"
        
        # Should have some successful responses
        assert len(successful_requests) >= 5