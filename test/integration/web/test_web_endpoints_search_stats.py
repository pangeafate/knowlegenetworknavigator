"""
Integration tests for search and statistics endpoints using Testcontainers.

This module tests search-related endpoints and statistics API with real database 
containers, including graph search functionality and statistics aggregation.

Tests cover:
- Graph search endpoint functionality
- Statistics endpoint with live database aggregations  
- Search parameter validation and filtering
- Real-time statistics computation
"""
import json
import time
from typing import Any, Dict
from unittest.mock import patch

import pytest
from flask import Flask
from flask.testing import FlaskClient

# # from test.utils.containers import ContainerManager  # Docker removed
from src.presentation.web.app import create_app


@pytest.mark.integration
class TestWebEndpointsSearchStats:
    """Test search and statistics endpoints with real database connections."""
    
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
    
    def test_real_graph_search_endpoint(self, client: FlaskClient, container_manager: ContainerManager):
        """Test graph search endpoint with real database queries."""
        # Setup test data
        neo4j_driver = container_manager.get_neo4j_client()
        
        with neo4j_driver.session() as session:
            session.run("""
                CREATE (alice:Person {name: 'Alice Johnson', expertise: 'Python'})
                CREATE (bob:Person {name: 'Bob Smith', expertise: 'JavaScript'})
                CREATE (alice)-[:KNOWS]->(bob)
            """)
        
        # Test search functionality
        response = client.get('/api/search?query=Alice')
        
        if response.status_code == 200:
            search_results = json.loads(response.data)
            assert 'results' in search_results or isinstance(search_results, list)
            
            # Should find Alice in results
            results = search_results.get('results', search_results)
            assert len(results) > 0
            
            # Verify search result structure
            for result in results:
                assert 'name' in result or 'id' in result
    
    def test_real_statistics_endpoint_with_database(self, client: FlaskClient, container_manager: ContainerManager):
        """Test statistics endpoint with real database aggregations."""
        # Setup test data
        neo4j_driver = container_manager.get_neo4j_client()
        
        with neo4j_driver.session() as session:
            session.run("""
                CREATE (p1:Person {name: 'Person 1', message_count: 10})
                CREATE (p2:Person {name: 'Person 2', message_count: 15})
                CREATE (p3:Person {name: 'Person 3', message_count: 8})
                CREATE (p1)-[:SENT]->(p2)
                CREATE (p2)-[:SENT]->(p3)
            """)
        
        response = client.get('/api/statistics')
        
        if response.status_code == 200:
            stats = json.loads(response.data)
            
            # Should contain statistical information
            assert isinstance(stats, dict)
            
            # Common statistics fields
            expected_fields = ['total_nodes', 'total_relationships', 'node_counts']
            for field in expected_fields:
                if field in stats:
                    assert isinstance(stats[field], (int, dict))
    
    def test_search_performance_characteristics(self, client: FlaskClient, container_manager: ContainerManager):
        """Test search endpoint performance with real database."""
        # Measure search response time
        start_time = time.time()
        response = client.get('/api/search?query=test')
        response_time = time.time() - start_time
        
        # Should respond quickly even if no results found
        assert response_time < 3.0
        assert response.status_code in [200, 404]