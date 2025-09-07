"""
Test module for graph data routes.
Tests the graph data endpoint handlers.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from flask import Flask
import json

from src.presentation.web.graph.routes.data_routes import (
    get_graph, 
    get_graph_data,
    _validate_graph_parameters,
    _format_graph_response
)


class TestDataRoutes:
    """Test cases for graph data route handlers."""
    
    def test_get_graph_returns_graph_data(self):
        """Test that get_graph returns graph data."""
        # This test will fail until we implement the module
        with patch('src.presentation.web.graph.routes.data_routes.get_graph_data') as mock_get_data:
            mock_get_data.return_value = {'nodes': [], 'links': []}
            
            result = get_graph()
            
            assert result is not None
            mock_get_data.assert_called_once()
    
    def test_get_graph_data_with_valid_parameters(self):
        """Test get_graph_data with valid query parameters."""
        mock_request_args = {
            'nodeType': 'person',
            'limit': '50',
            'minMessageCount': '5'
        }
        
        with patch('src.presentation.web.graph.routes.data_routes.request') as mock_request:
            with patch('src.presentation.web.graph.routes.data_routes._validate_graph_parameters') as mock_validate:
                with patch('src.presentation.web.graph.routes.data_routes._format_graph_response') as mock_format:
                    mock_request.args = mock_request_args
                    mock_validate.return_value = ('person', 50, 5)
                    mock_format.return_value = {'nodes': [], 'links': []}
                    
                    result = get_graph_data()
                    
                    assert result is not None
                    mock_validate.assert_called_once_with(mock_request_args)
                    mock_format.assert_called_once()
    
    def test_validate_graph_parameters_valid_input(self):
        """Test parameter validation with valid input."""
        args = {
            'nodeType': 'person',
            'limit': '100',
            'minMessageCount': '10'
        }
        
        node_type, limit, min_message_count = _validate_graph_parameters(args)
        
        assert node_type == 'person'
        assert limit == 100
        assert min_message_count == 10
    
    def test_validate_graph_parameters_invalid_limit(self):
        """Test parameter validation with invalid limit."""
        args = {
            'limit': 'invalid'
        }
        
        with pytest.raises(ValueError):
            _validate_graph_parameters(args)
    
    def test_validate_graph_parameters_limit_too_large(self):
        """Test parameter validation with limit exceeding maximum."""
        args = {
            'limit': '2000'
        }
        
        with pytest.raises(ValueError):
            _validate_graph_parameters(args)
    
    def test_format_graph_response_adds_metadata(self):
        """Test that response formatting adds required metadata."""
        mock_data = {
            'nodes': [{'id': '1', 'name': 'Test'}],
            'links': []
        }
        
        result = _format_graph_response(mock_data, 'person', 50, 5)
        
        assert 'metadata' in result
        assert 'timestamp' in result['metadata']
        assert 'query_parameters' in result['metadata']
        assert result['metadata']['query_parameters']['nodeType'] == 'person'
        assert result['metadata']['query_parameters']['limit'] == 50
        assert result['metadata']['query_parameters']['minMessageCount'] == 5