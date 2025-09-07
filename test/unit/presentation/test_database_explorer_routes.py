"""
Test suite for database explorer routes - TDD Red Phase
Tests database content browsing, pagination, and statistics display
"""
import pytest
from unittest.mock import Mock, patch
from flask import json
from src.presentation.web.app import create_app


@pytest.fixture
def app():
    """Create Flask app for testing."""
    mock_parsing_service = Mock()
    app = create_app(mock_parsing_service)
    app.config['TESTING'] = True
    return app


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


class TestDatabaseExplorerRoutes:
    """Test database explorer functionality"""
    
    def test_database_explorer_page_renders(self, client):
        """Test that database explorer page renders correctly"""
        response = client.get('/database')
        
        assert response.status_code == 200
        assert b'Database Explorer' in response.data
        assert b'Neo4j Content Browser' in response.data
        
    def test_get_database_statistics_endpoint(self, client):
        """Test API endpoint returns database statistics"""
        response = client.get('/api/database/stats')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        
        # Should contain main statistics
        assert 'person_count' in data
        assert 'message_count' in data
        assert 'relationship_count' in data
        assert 'total_nodes' in data
        
    def test_get_persons_paginated_endpoint(self, client):
        """Test API endpoint returns paginated person records"""
        response = client.get('/api/database/persons?page=1&limit=10')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        
        # Should contain paginated results
        assert 'records' in data
        assert 'pagination' in data
        assert 'total_count' in data['pagination']
        assert 'page' in data['pagination']
        assert 'limit' in data['pagination']
        
    def test_get_messages_paginated_endpoint(self, client):
        """Test API endpoint returns paginated message records"""
        response = client.get('/api/database/messages?page=1&limit=5')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        
        # Should contain message records with content
        assert 'records' in data
        assert 'pagination' in data
        if data['records']:
            record = data['records'][0]
            assert 'id' in record
            assert 'content' in record
            assert 'author' in record
            assert 'timestamp' in record
            
    def test_search_database_content(self, client):
        """Test search functionality across database content"""
        response = client.get('/api/database/search?q=test&type=all')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        
        assert 'results' in data
        assert 'total_found' in data
        assert 'search_query' in data
        
    def test_get_relationships_paginated(self, client):
        """Test API endpoint returns relationship data"""
        response = client.get('/api/database/relationships?page=1&limit=10')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        
        assert 'records' in data
        assert 'pagination' in data