"""
Test module for search mock data generation.
Tests the mock data generation functions for search results.
"""

import pytest
from unittest.mock import patch
from datetime import datetime

from src.presentation.web.graph.mock.search_data_generator import (
    generate_mock_search_results,
    generate_person_nodes,
    generate_topic_nodes,
    generate_mixed_nodes
)


class TestSearchDataGenerator:
    """Test cases for search mock data generation functions."""
    
    def test_generate_mock_search_results_person_type(self):
        """Test mock search results generation for person type."""
        # This test will fail until we implement the module
        query = "test person"
        search_type = "person"
        limit = 5
        
        result = generate_mock_search_results(query, search_type, limit)
        
        assert isinstance(result, dict)
        assert 'nodes' in result
        assert 'links' in result
        assert 'query' in result
        assert 'type' in result
        assert 'total' in result
        assert 'timestamp' in result
        
        assert result['query'] == query
        assert result['type'] == search_type
        assert len(result['nodes']) <= limit
        assert result['total'] == len(result['nodes'])
        
        # Verify all nodes are person type
        for node in result['nodes']:
            assert node['type'] == 'person'
            assert 'id' in node
            assert 'name' in node
            assert 'message_count' in node
            assert 'relevance_score' in node
    
    def test_generate_mock_search_results_topic_type(self):
        """Test mock search results generation for topic type."""
        query = "test topic"
        search_type = "topic"
        limit = 7
        
        result = generate_mock_search_results(query, search_type, limit)
        
        assert isinstance(result, dict)
        assert len(result['nodes']) <= limit
        
        # Verify all nodes are topic type
        for node in result['nodes']:
            assert node['type'] == 'topic'
            assert 'id' in node
            assert 'name' in node
            assert 'message_count' in node
            assert 'relevance_score' in node
    
    def test_generate_mock_search_results_text_type(self):
        """Test mock search results generation for text/message type."""
        query = "test search"
        search_type = "text"
        limit = 10
        
        result = generate_mock_search_results(query, search_type, limit)
        
        assert isinstance(result, dict)
        assert len(result['nodes']) <= limit
        
        # Verify mixed node types (person and topic)
        node_types = [node['type'] for node in result['nodes']]
        assert 'person' in node_types or 'topic' in node_types
    
    def test_generate_mock_search_results_with_links(self):
        """Test that mock search results include connecting links."""
        query = "test"
        search_type = "person"
        limit = 5
        
        result = generate_mock_search_results(query, search_type, limit)
        
        assert 'links' in result
        assert isinstance(result['links'], list)
        
        # Verify link structure
        for link in result['links']:
            assert 'source' in link
            assert 'target' in link
            assert 'weight' in link
            assert 'relationship_type' in link
            
            # Verify link references existing nodes
            node_ids = [node['id'] for node in result['nodes']]
            assert link['source'] in node_ids
            assert link['target'] in node_ids
    
    def test_generate_person_nodes_creates_valid_nodes(self):
        """Test person node generation creates valid node structure."""
        query = "test person"
        count = 3
        
        nodes = generate_person_nodes(query, count)
        
        assert len(nodes) == count
        
        for i, node in enumerate(nodes):
            assert node['id'] == f"person_{i+1}"
            assert query in node['name']
            assert node['type'] == 'person'
            assert isinstance(node['message_count'], int)
            assert node['message_count'] >= 5
            assert isinstance(node['relevance_score'], float)
            assert 0.6 <= node['relevance_score'] <= 1.0
    
    def test_generate_topic_nodes_creates_valid_nodes(self):
        """Test topic node generation creates valid node structure."""
        query = "test topic"
        count = 4
        
        nodes = generate_topic_nodes(query, count)
        
        assert len(nodes) == count
        
        for i, node in enumerate(nodes):
            assert node['id'] == f"topic_{i+1}"
            assert query in node['name']
            assert node['type'] == 'topic'
            assert isinstance(node['message_count'], int)
            assert node['message_count'] >= 3
            assert isinstance(node['relevance_score'], float)
            assert 0.7 <= node['relevance_score'] <= 1.0
    
    def test_generate_mixed_nodes_creates_both_types(self):
        """Test mixed node generation creates both person and topic nodes."""
        query = "test mixed"
        limit = 8
        
        nodes = generate_mixed_nodes(query, limit)
        
        assert len(nodes) <= limit
        
        node_types = [node['type'] for node in nodes]
        assert 'person' in node_types
        assert 'topic' in node_types
    
    def test_generate_mock_search_results_respects_limit(self):
        """Test that mock search results respect the limit parameter."""
        query = "test"
        search_type = "person"
        limit = 3
        
        result = generate_mock_search_results(query, search_type, limit)
        
        assert len(result['nodes']) <= limit
        assert result['total'] <= limit
    
    def test_generate_mock_search_results_includes_timestamp(self):
        """Test that mock search results include a valid timestamp."""
        query = "test"
        search_type = "person"
        limit = 5
        
        with patch('src.presentation.web.graph.mock.search_data_generator.datetime') as mock_datetime:
            mock_now = datetime(2023, 1, 1, 12, 0, 0)
            mock_datetime.now.return_value = mock_now
            mock_datetime.isoformat = mock_now.isoformat
            
            result = generate_mock_search_results(query, search_type, limit)
            
            assert 'timestamp' in result
            mock_datetime.now.assert_called_once()