"""
Integration tests for web endpoint performance and concurrent operations.

This module tests performance characteristics, concurrent request handling,
and load testing scenarios for web endpoints with real database containers.

Tests cover:
- Concurrent API request handling
- Performance characteristics under realistic load
- Cross-database endpoint integration
- Resource management and cleanup
"""
import json
import time
import threading
import concurrent.futures
from typing import Any, Dict
from unittest.mock import patch

import pytest
from flask import Flask
from flask.testing import FlaskClient

# # from test.utils.containers import ContainerManager  # Docker removed
from src.presentation.web.app import create_app


@pytest.mark.integration
class TestWebEndpointsPerformance:
    """Test web endpoint performance and concurrent operations."""
    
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
    
    def test_real_concurrent_api_requests(self, client: FlaskClient, container_manager: ContainerManager):
        """Test handling of concurrent API requests."""
        # Setup test data
        neo4j_driver = container_manager.get_neo4j_client()
        
        with neo4j_driver.session() as session:
            session.run("""
                CREATE (p1:Person {name: 'Concurrent User 1'})
                CREATE (p2:Person {name: 'Concurrent User 2'})
                CREATE (p1)-[:KNOWS]->(p2)
            """)
        
        results = []
        errors = []
        
        def make_api_request(endpoint: str):
            try:
                start_time = time.time()
                response = client.get(endpoint)
                request_time = time.time() - start_time
                
                results.append({
                    'endpoint': endpoint,
                    'status_code': response.status_code,
                    'response_time': request_time,
                    'success': response.status_code == 200
                })
            except Exception as e:
                errors.append(str(e))
        
        # Test concurrent requests to different endpoints
        endpoints = ['/api/graph', '/api/statistics', '/graph']
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
            futures = []
            
            # Submit multiple requests to each endpoint
            for endpoint in endpoints:
                for _ in range(2):  # 2 requests per endpoint
                    futures.append(executor.submit(make_api_request, endpoint))
            
            # Wait for completion
            for future in concurrent.futures.as_completed(futures):
                future.result()
        
        # Verify results
        assert len(errors) == 0, f"Concurrent requests failed: {errors}"
        assert len(results) == 6  # 3 endpoints × 2 requests each
        
        # Performance assertions
        for result in results:
            assert result['response_time'] < 10.0  # Each request under 10 seconds
            assert result['status_code'] in [200, 302, 404]  # Valid HTTP responses
    
    def test_real_api_performance_characteristics(self, client: FlaskClient, container_manager: ContainerManager):
        """Test API performance under various load conditions."""
        # Setup substantial test data
        neo4j_driver = container_manager.get_neo4j_client()
        
        with neo4j_driver.session() as session:
            # Create a larger dataset for performance testing
            session.run("""
                UNWIND range(1, 20) as i
                CREATE (p:Person {
                    name: 'Person ' + toString(i),
                    message_count: i * 5,
                    id: 'person_' + toString(i)
                })
            """)
            
            # Create relationships
            session.run("""
                MATCH (p1:Person), (p2:Person)
                WHERE p1.name < p2.name AND rand() < 0.3
                CREATE (p1)-[:KNOWS {strength: rand()}]->(p2)
            """)
        
        # Test different API endpoints under load
        performance_results = {}
        
        endpoints_to_test = ['/api/graph', '/api/statistics']
        
        for endpoint in endpoints_to_test:
            endpoint_times = []
            
            # Make multiple requests to each endpoint
            for _ in range(5):
                start_time = time.time()
                response = client.get(endpoint)
                request_time = time.time() - start_time
                
                if response.status_code == 200:
                    endpoint_times.append(request_time)
            
            if endpoint_times:
                performance_results[endpoint] = {
                    'min_time': min(endpoint_times),
                    'max_time': max(endpoint_times),
                    'avg_time': sum(endpoint_times) / len(endpoint_times),
                    'requests': len(endpoint_times)
                }
        
        # Performance assertions
        for endpoint, metrics in performance_results.items():
            assert metrics['avg_time'] < 5.0, f"{endpoint} average response time too high"
            assert metrics['max_time'] < 15.0, f"{endpoint} max response time too high"
    
    def test_real_cross_database_endpoint_integration(self, client: FlaskClient, container_manager: ContainerManager):
        """Test endpoints that coordinate across multiple databases."""
        # Setup data in both databases
        neo4j_driver = container_manager.get_neo4j_client()
        qdrant_client = container_manager.get_qdrant_client()
        
        # Setup Neo4j data
        with neo4j_driver.session() as session:
            session.run("""
                CREATE (p:Person {name: 'Cross DB User', id: 'cross_db_1'})
            """)
        
        # Setup Qdrant collection (if supported by endpoint)
        try:
            from qdrant_client.models import VectorParams, Distance
            qdrant_client.create_collection(
                collection_name="test_cross_db",
                vectors_config=VectorParams(size=128, distance=Distance.COSINE)
            )
        except Exception:
            pass  # Qdrant setup is optional for this test
        
        # Test endpoints that might use both databases
        cross_db_endpoints = ['/api/graph', '/api/statistics']
        
        for endpoint in cross_db_endpoints:
            start_time = time.time()
            response = client.get(endpoint)
            response_time = time.time() - start_time
            
            # Should handle cross-database queries gracefully
            assert response.status_code in [200, 404]
            assert response_time < 10.0  # Reasonable time for cross-DB queries
            
            if response.status_code == 200:
                data = json.loads(response.data)
                assert isinstance(data, (dict, list))
        
        # Cleanup Qdrant collection
        try:
            qdrant_client.delete_collection("test_cross_db")
        except Exception:
            pass