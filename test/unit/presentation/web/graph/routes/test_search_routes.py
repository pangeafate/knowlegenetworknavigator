"""
Test module for graph search routes.
Tests the search endpoint handlers.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from flask import Flask
import json

from src.presentation.web.graph.routes.search_routes import (
    search_graph,
    _validate_search_request,
    _format_search_response
)


class TestSearchRoutes:
    """Test cases for graph search route handlers."""
    
    def test_search_graph_with_valid_json_payload(self):
        """Test search_graph with valid JSON payload."""
        # This test will fail until we implement the module
        mock_payload = {
            'query': 'test search',
            'type': 'person',
            'limit': 10
        }
        
        with patch('src.presentation.web.graph.routes.search_routes.request') as mock_request:
            with patch('src.presentation.web.graph.routes.search_routes._validate_search_request') as mock_validate:
                with patch('src.presentation.web.graph.routes.search_routes._format_search_response') as mock_format:
                    mock_request.is_json = True
                    mock_request.get_json.return_value = mock_payload
                    mock_validate.return_value = ('test search', 'person', 10)
                    mock_format.return_value = {'nodes': [], 'links': []}
                    
                    result = search_graph()
                    
                    assert result is not None
                    mock_validate.assert_called_once_with(mock_payload)
                    mock_format.assert_called_once()
    
    def test_search_graph_with_non_json_request(self):
        """Test search_graph rejects non-JSON requests."""
        with patch('src.presentation.web.graph.routes.search_routes.request') as mock_request:
            mock_request.is_json = False
            
            result = search_graph()
            
            # Should return error response
            assert result is not None
            # Result should be a tuple (response, status_code)
            assert len(result) == 2
            assert result[1] == 400
    
    def test_validate_search_request_valid_payload(self):
        """Test search request validation with valid payload."""
        payload = {
            'query': 'test search query',
            'type': 'topic',
            'limit': 15
        }
        
        query, search_type, limit = _validate_search_request(payload)
        
        assert query == 'test search query'
        assert search_type == 'topic'
        assert limit == 15
    
    def test_validate_search_request_missing_query(self):
        """Test search request validation with missing query."""
        payload = {
            'type': 'person',
            'limit': 10
        }
        
        with pytest.raises(ValueError, match="Query parameter is required"):
            _validate_search_request(payload)
    
    def test_validate_search_request_empty_query(self):
        """Test search request validation with empty query."""
        payload = {
            'query': '   ',
            'type': 'person',
            'limit': 10
        }
        
        with pytest.raises(ValueError, match="Query parameter cannot be empty"):
            _validate_search_request(payload)
    
    def test_validate_search_request_invalid_type(self):
        """Test search request validation with invalid search type."""
        payload = {
            'query': 'test',
            'type': 'invalid_type',
            'limit': 10
        }
        
        with pytest.raises(ValueError, match="Search type must be one of"):
            _validate_search_request(payload)
    
    def test_validate_search_request_invalid_limit(self):
        """Test search request validation with invalid limit."""
        payload = {
            'query': 'test',
            'type': 'person',
            'limit': 'invalid'
        }
        
        with pytest.raises(ValueError, match="Limit must be a positive integer"):
            _validate_search_request(payload)
    
    def test_validate_search_request_limit_too_large(self):
        """Test search request validation with limit exceeding maximum."""
        payload = {
            'query': 'test',
            'type': 'person',
            'limit': 150
        }
        
        with pytest.raises(ValueError, match="Limit cannot exceed 100"):
            _validate_search_request(payload)
    
    def test_format_search_response_adds_metadata(self):
        """Test that search response formatting adds required metadata."""
        mock_results = {
            'nodes': [{'id': '1', 'name': 'Test Person'}],
            'links': [],
            'total': 1
        }
        
        result = _format_search_response(mock_results, 'test query', 'person', 10)
        
        assert 'metadata' in result
        assert 'timestamp' in result['metadata']
        assert 'search_parameters' in result['metadata']
        assert result['metadata']['search_parameters']['query'] == 'test query'
        assert result['metadata']['search_parameters']['type'] == 'person'
        assert result['metadata']['search_parameters']['limit'] == 10