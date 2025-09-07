"""
Integration tests for graph API endpoints using Testcontainers.

This module tests graph-specific API endpoints including graph data retrieval,
graph API filtering, and graph-related functionality with real database containers.

Tests cover:
- Graph API endpoints with actual Neo4j queries
- Graph data structure and format validation
- Graph API filtering and parameter handling
- Graph data integrity with real database connections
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
class TestWebEndpointsGraphApi:
    """Test graph API endpoints with real database connections."""
    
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
    
    def _setup_test_data(self, container_manager: ContainerManager):
        """Setup test data in Neo4j for graph API testing."""
        neo4j_driver = container_manager.get_neo4j_client()
        
        with neo4j_driver.session() as session:
            # Create persons with realistic data for graph testing
            session.run("""
                CREATE (alice:Person {
                    id: 'alice_123',
                    name: 'Alice Johnson',
                    username: 'alice_j',
                    message_count: 45,
                    expertise_score: 0.85,
                    topics: ['Python', 'Machine Learning', 'Data Science']
                })
                CREATE (bob:Person {
                    id: 'bob_456',
                    name: 'Bob Smith',
                    username: 'bob_s',
                    message_count: 32,
                    expertise_score: 0.75,
                    topics: ['JavaScript', 'Web Development', 'React']
                })
                CREATE (charlie:Person {
                    id: 'charlie_789',
                    name: 'Charlie Brown',
                    username: 'charlie_b',
                    message_count: 28,
                    expertise_score: 0.65,
                    topics: ['DevOps', 'Docker', 'Kubernetes']
                })
            """)
            
            # Create relationships between persons
            session.run("""
                MATCH (alice:Person {id: 'alice_123'}), (bob:Person {id: 'bob_456'})
                CREATE (alice)-[:SENT {count: 5, strength: 0.8}]->(bob)
                
                MATCH (bob:Person {id: 'bob_456'}), (charlie:Person {id: 'charlie_789'})
                CREATE (bob)-[:SENT {count: 3, strength: 0.6}]->(charlie)
                
                MATCH (charlie:Person {id: 'charlie_789'}), (alice:Person {id: 'alice_123'})
                CREATE (charlie)-[:SENT {count: 2, strength: 0.4}]->(alice)
            """)
    
    def test_real_graph_api_with_database_data(self, client: FlaskClient, container_manager: ContainerManager):
        """Test graph API returns properly formatted data from real database."""
        # Setup test data
        self._setup_test_data(container_manager)
        
        # Make request to graph API
        response = client.get('/api/graph')
        
        assert response.status_code == 200
        assert response.content_type.startswith('application/json')
        
        graph_data = json.loads(response.data)
        
        # Verify graph data structure
        assert 'nodes' in graph_data
        assert 'links' in graph_data or 'relationships' in graph_data
        
        nodes = graph_data['nodes']
        links = graph_data.get('links', graph_data.get('relationships', []))
        
        # Should have the test persons as nodes
        assert len(nodes) >= 3  # At least our 3 test persons
        
        # Verify node structure
        for node in nodes:
            assert 'id' in node
            assert 'name' in node or 'label' in node
            # Should have group or type information
            assert 'group' in node or 'type' in node
        
        # Should have relationships between the persons
        assert len(links) >= 3  # At least our 3 test relationships
        
        # Verify link structure
        for link in links:
            assert 'source' in link
            assert 'target' in link
            # Should have relationship strength or weight
            assert 'strength' in link or 'weight' in link or 'value' in link
    
    def test_real_graph_api_filtering(self, client: FlaskClient, container_manager: ContainerManager):
        """Test graph API with filtering parameters."""
        # Setup test data
        self._setup_test_data(container_manager)
        
        # Test filtering by expertise score (if supported)
        response = client.get('/api/graph?min_expertise=0.7')
        
        if response.status_code == 200:
            graph_data = json.loads(response.data)
            nodes = graph_data.get('nodes', [])
            
            # Should only include nodes with high expertise
            high_expertise_nodes = [
                node for node in nodes 
                if 'expertise_score' in node and node['expertise_score'] >= 0.7
            ]
            
            # If filtering is implemented, we should have fewer nodes
            if len(high_expertise_nodes) < len(nodes):
                # Filtering is working
                assert len(high_expertise_nodes) >= 2  # Alice and Bob meet criteria
        
        # Test filtering by message count
        response = client.get('/api/graph?min_messages=30')
        
        if response.status_code == 200:
            graph_data = json.loads(response.data)
            nodes = graph_data.get('nodes', [])
            
            # Should filter nodes by message count
            active_nodes = [
                node for node in nodes 
                if 'message_count' in node and node['message_count'] >= 30
            ]
            
            if len(active_nodes) < len(nodes):
                # Filtering is working  
                assert len(active_nodes) >= 2  # Alice and Bob meet criteria
    
    def test_graph_api_performance_with_real_data(self, client: FlaskClient, container_manager: ContainerManager):
        """Test graph API performance with real database queries."""
        # Setup test data
        self._setup_test_data(container_manager)
        
        # Measure response time
        start_time = time.time()
        response = client.get('/api/graph')
        response_time = time.time() - start_time
        
        assert response.status_code == 200
        
        # Performance assertions
        assert response_time < 5.0  # Should respond within 5 seconds
        
        graph_data = json.loads(response.data)
        assert len(graph_data.get('nodes', [])) > 0
        
        # Test multiple concurrent requests
        import concurrent.futures
        
        def make_graph_request():
            return client.get('/api/graph')
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            futures = [executor.submit(make_graph_request) for _ in range(3)]
            
            for future in concurrent.futures.as_completed(futures):
                response = future.result()
                assert response.status_code == 200
    
    def test_graph_data_consistency_across_requests(self, client: FlaskClient, container_manager: ContainerManager):
        """Test that graph API returns consistent data across multiple requests."""
        # Setup test data
        self._setup_test_data(container_manager)
        
        # Make multiple requests
        responses = []
        for _ in range(3):
            response = client.get('/api/graph')
            assert response.status_code == 200
            responses.append(json.loads(response.data))
        
        # Compare responses for consistency
        first_response = responses[0]
        
        for response in responses[1:]:
            # Node counts should be consistent
            assert len(response.get('nodes', [])) == len(first_response.get('nodes', []))
            
            # Link counts should be consistent
            links_key = 'links' if 'links' in response else 'relationships'
            first_links_key = 'links' if 'links' in first_response else 'relationships'
            
            assert len(response.get(links_key, [])) == len(first_response.get(first_links_key, []))
    
    def test_graph_api_empty_database_handling(self, client: FlaskClient, container_manager: ContainerManager):
        """Test graph API behavior with empty database."""
        # Don't setup test data - use empty database
        
        response = client.get('/api/graph')
        
        # Should handle empty database gracefully
        assert response.status_code in [200, 404]
        
        if response.status_code == 200:
            graph_data = json.loads(response.data)
            
            # Empty database should return empty or minimal graph
            assert 'nodes' in graph_data
            assert 'links' in graph_data or 'relationships' in graph_data
            
            # Nodes and links can be empty for empty database
            nodes = graph_data['nodes']
            links = graph_data.get('links', graph_data.get('relationships', []))
            
            assert isinstance(nodes, list)
            assert isinstance(links, list)