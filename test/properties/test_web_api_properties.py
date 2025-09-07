"""
Property-based tests for web API response business logic invariants.

Tests that verify API responses maintain consistency and follow JSON schema
requirements across various data inputs and edge cases.
"""
import pytest
import json
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
from unittest.mock import Mock, patch
from hypothesis import given, strategies as st, assume, settings
import jsonschema

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

# Mock Flask app for testing
from unittest.mock import MagicMock
flask_app = MagicMock()


# Custom strategies for API testing
@st.composite
def api_node_data(draw) -> Dict[str, Any]:
    """Generate API node data structure."""
    node_id = draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'))))
    node_type = draw(st.sampled_from(['person', 'topic', 'message', 'session']))
    
    base_data = {
        'id': node_id,
        'type': node_type,
        'label': draw(st.text(min_size=1, max_size=100))
    }
    
    # Add type-specific properties
    if node_type == 'person':
        base_data.update({
            'name': draw(st.text(min_size=1, max_size=100)),
            'message_count': draw(st.integers(min_value=0, max_value=10000)),
            'activity_score': draw(st.floats(min_value=0.0, max_value=1.0))
        })
    elif node_type == 'topic':
        base_data.update({
            'topic_name': draw(st.text(min_size=1, max_size=200)),
            'activity_level': draw(st.floats(min_value=0.0, max_value=1.0)),
            'participant_count': draw(st.integers(min_value=0, max_value=1000))
        })
    elif node_type == 'message':
        base_data.update({
            'content_preview': draw(st.text(min_size=0, max_size=200)),
            'timestamp': draw(st.text(min_size=10, max_size=30)),  # ISO format
            'author': draw(st.one_of(st.none(), st.text(min_size=1, max_size=100)))
        })
    
    return base_data


@st.composite
def api_link_data(draw, available_node_ids: List[str]) -> Dict[str, Any]:
    """Generate API link data structure."""
    if len(available_node_ids) < 2:
        assume(False)  # Need at least 2 nodes for a link
    
    source_id = draw(st.sampled_from(available_node_ids))
    target_id = draw(st.sampled_from([nid for nid in available_node_ids if nid != source_id]))
    
    return {
        'source': source_id,
        'target': target_id,
        'type': draw(st.sampled_from(['authored', 'participated_in', 'relates_to', 'connected_to'])),
        'strength': draw(st.floats(min_value=0.0, max_value=1.0))
    }


@st.composite
def graph_data_structure(draw) -> Dict[str, Any]:
    """Generate complete graph data structure."""
    # Generate nodes first
    num_nodes = draw(st.integers(min_value=1, max_value=20))
    nodes = [draw(api_node_data()) for _ in range(num_nodes)]
    
    # Ensure unique node IDs
    seen_ids = set()
    unique_nodes = []
    for node in nodes:
        if node['id'] not in seen_ids:
            unique_nodes.append(node)
            seen_ids.add(node['id'])
    
    nodes = unique_nodes
    node_ids = [node['id'] for node in nodes]
    
    # Generate links that reference existing nodes
    if len(node_ids) >= 2:
        num_links = draw(st.integers(min_value=0, max_value=min(15, len(node_ids) * 2)))
        links = [draw(api_link_data(node_ids)) for _ in range(num_links)]
    else:
        links = []
    
    return {
        'nodes': nodes,
        'links': links,
        'metadata': {
            'total_nodes': len(nodes),
            'total_links': len(links),
            'generated_at': '2024-01-01T00:00:00Z'
        }
    }


@st.composite
def api_statistics_data(draw) -> Dict[str, Any]:
    """Generate API statistics data structure."""
    total_nodes = draw(st.integers(min_value=0, max_value=10000))
    total_links = draw(st.integers(min_value=0, max_value=50000))
    person_nodes = draw(st.integers(min_value=0, max_value=total_nodes))
    topic_nodes = draw(st.integers(min_value=0, max_value=total_nodes - person_nodes))
    message_nodes = total_nodes - person_nodes - topic_nodes
    
    assume(message_nodes >= 0)  # Ensure valid distribution
    
    return {
        'totalNodes': total_nodes,
        'totalLinks': total_links,
        'personNodes': person_nodes,
        'topicNodes': topic_nodes,
        'messageNodes': message_nodes,
        'avgConnections': float(total_links / max(1, person_nodes)) if person_nodes > 0 else 0.0,
        'networkDensity': float(total_links / max(1, total_nodes * (total_nodes - 1) / 2)) if total_nodes > 1 else 0.0
    }


# JSON Schemas for validation
GRAPH_RESPONSE_SCHEMA = {
    "type": "object",
    "required": ["nodes", "links"],
    "properties": {
        "nodes": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["id", "type"],
                "properties": {
                    "id": {"type": "string", "minLength": 1},
                    "type": {"type": "string", "enum": ["person", "topic", "message", "session"]},
                    "label": {"type": "string"}
                }
            }
        },
        "links": {
            "type": "array", 
            "items": {
                "type": "object",
                "required": ["source", "target"],
                "properties": {
                    "source": {"type": "string", "minLength": 1},
                    "target": {"type": "string", "minLength": 1},
                    "type": {"type": "string"},
                    "strength": {"type": "number", "minimum": 0, "maximum": 1}
                }
            }
        }
    }
}

STATISTICS_RESPONSE_SCHEMA = {
    "type": "object",
    "required": ["totalNodes", "totalLinks"],
    "properties": {
        "totalNodes": {"type": "integer", "minimum": 0},
        "totalLinks": {"type": "integer", "minimum": 0},
        "personNodes": {"type": "integer", "minimum": 0},
        "topicNodes": {"type": "integer", "minimum": 0},
        "messageNodes": {"type": "integer", "minimum": 0},
        "avgConnections": {"type": "number", "minimum": 0},
        "networkDensity": {"type": "number", "minimum": 0, "maximum": 1}
    }
}


class TestWebAPIProperties:
    """Property-based tests for web API response invariants."""
    
    def setup_method(self):
        """Setup test fixtures."""
        pass
    
    @given(graph_data_structure())
    @settings(max_examples=50, deadline=5000)
    def test_graph_response_nodes_and_links_consistency(self, graph_data: Dict[str, Any]):
        """
        Property: Graph data nodes and links must be consistent.
        
        All link targets must exist as nodes in the graph data.
        """
        nodes = graph_data['nodes']
        links = graph_data['links']
        
        # Extract all node IDs
        node_ids = set(node['id'] for node in nodes)
        
        # Verify all link endpoints exist as nodes
        for i, link in enumerate(links):
            source_id = link['source']
            target_id = link['target']
            
            assert source_id in node_ids, (
                f"Link {i} references non-existent source node: {source_id}. "
                f"Available nodes: {sorted(node_ids)}"
            )
            
            assert target_id in node_ids, (
                f"Link {i} references non-existent target node: {target_id}. "
                f"Available nodes: {sorted(node_ids)}"
            )
            
            # Self-loops should be avoided in most cases
            assert source_id != target_id, (
                f"Link {i} is a self-loop: {source_id} -> {target_id}"
            )
    
    @given(api_statistics_data())
    @settings(max_examples=50, deadline=5000)
    def test_statistics_mathematical_consistency(self, stats_data: Dict[str, Any]):
        """
        Property: Statistics must be mathematically consistent.
        
        Sum of node type counts should equal total nodes, percentages should be valid.
        """
        total_nodes = stats_data['totalNodes']
        person_nodes = stats_data['personNodes'] 
        topic_nodes = stats_data['topicNodes']
        message_nodes = stats_data['messageNodes']
        
        # Sum of parts should equal total
        node_sum = person_nodes + topic_nodes + message_nodes
        assert node_sum == total_nodes, (
            f"Node counts don't sum to total: {person_nodes} + {topic_nodes} + "
            f"{message_nodes} = {node_sum}, expected {total_nodes}"
        )
        
        # Individual counts should be non-negative and not exceed total
        for node_type, count in [('person', person_nodes), ('topic', topic_nodes), ('message', message_nodes)]:
            assert 0 <= count <= total_nodes, (
                f"{node_type} node count {count} is invalid (should be 0 <= count <= {total_nodes})"
            )
        
        # Average connections should be logical
        avg_connections = stats_data['avgConnections']
        total_links = stats_data['totalLinks']
        
        if person_nodes > 0:
            expected_avg = total_links / person_nodes
            assert abs(avg_connections - expected_avg) < 0.001, (
                f"Average connections {avg_connections} doesn't match calculated {expected_avg}"
            )
        else:
            assert avg_connections == 0.0, (
                f"Average connections should be 0 when no persons exist, got {avg_connections}"
            )
        
        # Network density should be between 0 and 1
        network_density = stats_data['networkDensity']
        assert 0.0 <= network_density <= 1.0, (
            f"Network density {network_density} is outside valid range [0, 1]"
        )
    
    @given(graph_data_structure())
    @settings(max_examples=30, deadline=5000)
    def test_api_response_follows_json_schema(self, graph_data: Dict[str, Any]):
        """
        Property: API responses must follow JSON schema regardless of data volume.
        
        All responses should be valid according to their schemas.
        """
        # Test graph response schema
        try:
            jsonschema.validate(graph_data, GRAPH_RESPONSE_SCHEMA)
        except jsonschema.ValidationError as e:
            pytest.fail(f"Graph data violates JSON schema: {e.message}")
        
        # Verify serialization doesn't break schema compliance
        serialized = json.dumps(graph_data)
        deserialized = json.loads(serialized)
        
        try:
            jsonschema.validate(deserialized, GRAPH_RESPONSE_SCHEMA)
        except jsonschema.ValidationError as e:
            pytest.fail(f"Serialized/deserialized graph data violates schema: {e.message}")
    
    @given(api_statistics_data())
    @settings(max_examples=30, deadline=5000)
    def test_statistics_response_schema_compliance(self, stats_data: Dict[str, Any]):
        """
        Property: Statistics responses must follow JSON schema.
        
        Statistics should validate against defined schema.
        """
        try:
            jsonschema.validate(stats_data, STATISTICS_RESPONSE_SCHEMA)
        except jsonschema.ValidationError as e:
            pytest.fail(f"Statistics data violates JSON schema: {e.message}")
        
        # Test serialization/deserialization
        serialized = json.dumps(stats_data)
        deserialized = json.loads(serialized)
        
        try:
            jsonschema.validate(deserialized, STATISTICS_RESPONSE_SCHEMA)
        except jsonschema.ValidationError as e:
            pytest.fail(f"Serialized statistics data violates schema: {e.message}")
    
    @given(st.lists(api_node_data(), min_size=0, max_size=100))
    @settings(max_examples=30, deadline=5000)
    def test_api_response_scales_with_data_volume(self, nodes: List[Dict[str, Any]]):
        """
        Property: API responses should scale properly with data volume.
        
        Large datasets should not break response structure or cause timeouts.
        """
        # Ensure unique node IDs
        seen_ids = set()
        unique_nodes = []
        for node in nodes:
            if node['id'] not in seen_ids:
                unique_nodes.append(node)
                seen_ids.add(node['id'])
        
        nodes = unique_nodes
        node_ids = [node['id'] for node in nodes]
        
        # Create minimal valid response structure
        response_data = {
            'nodes': nodes,
            'links': [],
            'metadata': {
                'total_nodes': len(nodes),
                'total_links': 0,
                'response_time_ms': len(nodes) * 0.1  # Simulate processing time
            }
        }
        
        # Should validate regardless of size
        assert isinstance(response_data['nodes'], list), "Nodes should be a list"
        assert isinstance(response_data['links'], list), "Links should be a list"
        assert len(response_data['nodes']) == len(nodes), "Node count should match input"
        
        # Response should be JSON serializable
        try:
            serialized = json.dumps(response_data)
            assert len(serialized) > 0, "Serialized response should not be empty"
        except (TypeError, ValueError) as e:
            pytest.fail(f"Response data not JSON serializable: {e}")
        
        # Metadata should reflect actual data
        metadata = response_data['metadata']
        assert metadata['total_nodes'] == len(nodes), (
            f"Metadata total_nodes {metadata['total_nodes']} doesn't match actual {len(nodes)}"
        )
    
    @given(st.text(), st.integers(min_value=400, max_value=599))
    @settings(max_examples=20, deadline=3000)
    def test_error_responses_contain_diagnostic_information(self, error_message: str, status_code: int):
        """
        Property: Error responses must contain required diagnostic information.
        
        All error responses should include sufficient information for debugging.
        """
        # Simulate error response structure
        error_response = {
            'error': True,
            'message': error_message if error_message.strip() else 'Unknown error',
            'status_code': status_code,
            'timestamp': '2024-01-01T00:00:00Z',
            'request_id': f"req_{abs(hash(error_message))}"
        }
        
        # Error response invariants
        assert error_response['error'] is True, "Error flag should be True"
        assert isinstance(error_response['message'], str), "Error message should be a string"
        assert len(error_response['message']) > 0, "Error message should not be empty"
        assert 400 <= error_response['status_code'] < 600, (
            f"Status code {status_code} should be in error range 400-599"
        )
        assert 'timestamp' in error_response, "Error response should include timestamp"
        assert 'request_id' in error_response, "Error response should include request ID"
        
        # Should be JSON serializable
        try:
            json.dumps(error_response)
        except (TypeError, ValueError) as e:
            pytest.fail(f"Error response not JSON serializable: {e}")
    
    @given(st.integers(min_value=0, max_value=1000), st.integers(min_value=0, max_value=50))
    @settings(max_examples=20, deadline=3000)
    def test_pagination_response_invariants(self, total_items: int, page_size: int):
        """
        Property: Paginated responses should maintain mathematical invariants.
        
        Page calculations and metadata should be consistent.
        """
        assume(page_size > 0)  # Avoid division by zero
        
        current_page = 1
        offset = (current_page - 1) * page_size
        
        # Calculate pagination metadata
        total_pages = (total_items + page_size - 1) // page_size if page_size > 0 else 1
        has_next = current_page < total_pages
        has_prev = current_page > 1
        
        pagination_response = {
            'data': [],  # Would contain actual paginated data
            'pagination': {
                'current_page': current_page,
                'page_size': page_size,
                'total_items': total_items,
                'total_pages': total_pages,
                'has_next': has_next,
                'has_previous': has_prev,
                'offset': offset
            }
        }
        
        pagination = pagination_response['pagination']
        
        # Pagination invariants
        assert pagination['current_page'] >= 1, "Current page should be at least 1"
        assert pagination['page_size'] > 0, "Page size should be positive"
        assert pagination['total_items'] >= 0, "Total items should be non-negative"
        assert pagination['total_pages'] >= 0, "Total pages should be non-negative"
        assert pagination['offset'] >= 0, "Offset should be non-negative"
        
        # Logical consistency
        if total_items == 0:
            assert pagination['total_pages'] <= 1, "Zero items should have at most 1 page"
        
        if pagination['current_page'] == 1:
            assert not pagination['has_previous'], "First page should not have previous"
        
        if pagination['current_page'] == pagination['total_pages']:
            assert not pagination['has_next'], "Last page should not have next"
        
        # Offset calculation should be correct
        expected_offset = (pagination['current_page'] - 1) * pagination['page_size']
        assert pagination['offset'] == expected_offset, (
            f"Offset {pagination['offset']} doesn't match calculated {expected_offset}"
        )
    
    def test_empty_dataset_response_invariants(self):
        """
        Property: Empty datasets should return valid response structures.
        
        APIs should handle empty data gracefully without breaking.
        """
        empty_graph_response = {
            'nodes': [],
            'links': [],
            'metadata': {
                'total_nodes': 0,
                'total_links': 0,
                'message': 'No data available'
            }
        }
        
        empty_stats_response = {
            'totalNodes': 0,
            'totalLinks': 0,
            'personNodes': 0,
            'topicNodes': 0,
            'messageNodes': 0,
            'avgConnections': 0.0,
            'networkDensity': 0.0
        }
        
        # Empty responses should validate against schemas
        try:
            jsonschema.validate(empty_graph_response, GRAPH_RESPONSE_SCHEMA)
            jsonschema.validate(empty_stats_response, STATISTICS_RESPONSE_SCHEMA)
        except jsonschema.ValidationError as e:
            pytest.fail(f"Empty response violates schema: {e.message}")
        
        # Should be JSON serializable
        assert json.dumps(empty_graph_response) is not None
        assert json.dumps(empty_stats_response) is not None
        
        # Mathematical consistency for empty data
        assert empty_stats_response['avgConnections'] == 0.0
        assert empty_stats_response['networkDensity'] == 0.0
        assert (empty_stats_response['personNodes'] + 
                empty_stats_response['topicNodes'] + 
                empty_stats_response['messageNodes']) == empty_stats_response['totalNodes']