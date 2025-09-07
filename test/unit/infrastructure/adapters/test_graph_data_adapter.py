"""
Unit tests for graph data adapter.

Tests the transformation of Neo4j query results into 3d-force-graph
compatible format for visualization.
"""
import pytest
from unittest.mock import Mock, patch
from typing import List, Dict, Any

# Import will fail until we create the adapter
try:
    from src.infrastructure.adapters.graph_data_adapter import GraphDataAdapter, GraphData
except ImportError:
    pytest.skip("GraphDataAdapter not implemented yet", allow_module_level=True)


class TestGraphDataAdapter:
    """Test graph data adapter functionality."""

    @pytest.fixture
    def adapter(self):
        """Create adapter instance for testing."""
        return GraphDataAdapter()

    @pytest.fixture 
    def sample_neo4j_persons(self):
        """Sample Neo4j person query results."""
        return [
            {
                'id': 'person1',
                'name': 'Alice',
                'message_count': 45,
                'first_seen': '2024-01-15T10:00:00Z',
                'last_seen': '2024-12-20T15:30:00Z'
            },
            {
                'id': 'person2', 
                'name': 'Bob',
                'message_count': 38,
                'first_seen': '2024-02-01T09:15:00Z',
                'last_seen': '2024-12-19T18:45:00Z'
            }
        ]

    @pytest.fixture
    def sample_neo4j_topics(self):
        """Sample Neo4j topic query results."""
        return [
            {
                'id': 'topic1',
                'name': 'Machine Learning', 
                'activity_level': 0.8,
                'message_count': 128
            },
            {
                'id': 'topic2',
                'name': 'Python Programming',
                'activity_level': 0.6, 
                'message_count': 95
            }
        ]

    @pytest.fixture
    def sample_neo4j_relationships(self):
        """Sample Neo4j relationship query results."""
        return [
            {
                'source': 'person1',
                'target': 'person2',
                'type': 'REPLIED_TO',
                'strength': 0.7,
                'interaction_count': 23
            },
            {
                'source': 'person1',
                'target': 'topic1',
                'type': 'INTERESTED_IN',
                'strength': 0.8,
                'interaction_count': 15
            }
        ]

    def test_transform_persons_to_nodes(self, adapter, sample_neo4j_persons):
        """Test transformation of person data to graph nodes."""
        nodes = adapter.transform_persons_to_nodes(sample_neo4j_persons)
        
        assert len(nodes) == 2
        
        # Check first person node
        assert nodes[0]['id'] == 'person1'
        assert nodes[0]['type'] == 'person'
        assert nodes[0]['name'] == 'Alice' 
        assert nodes[0]['messageCount'] == 45
        assert 'firstSeen' in nodes[0]
        assert 'lastSeen' in nodes[0]

    def test_transform_topics_to_nodes(self, adapter, sample_neo4j_topics):
        """Test transformation of topic data to graph nodes."""
        nodes = adapter.transform_topics_to_nodes(sample_neo4j_topics)
        
        assert len(nodes) == 2
        
        # Check first topic node
        assert nodes[0]['id'] == 'topic1'
        assert nodes[0]['type'] == 'topic'
        assert nodes[0]['label'] == 'Machine Learning'
        assert nodes[0]['activityLevel'] == 0.8
        assert nodes[0]['messageCount'] == 128

    def test_transform_relationships_to_links(self, adapter, sample_neo4j_relationships):
        """Test transformation of relationship data to graph links."""
        links = adapter.transform_relationships_to_links(sample_neo4j_relationships)
        
        assert len(links) == 2
        
        # Check first relationship
        assert links[0]['source'] == 'person1'
        assert links[0]['target'] == 'person2' 
        assert links[0]['relationship'] == 'REPLIED_TO'
        assert links[0]['strength'] == 0.7
        assert links[0]['interactionCount'] == 23

    def test_combine_graph_data(self, adapter):
        """Test combining nodes and links into final graph structure."""
        nodes = [
            {'id': 'person1', 'type': 'person', 'name': 'Alice'},
            {'id': 'topic1', 'type': 'topic', 'label': 'ML'}
        ]
        links = [
            {'source': 'person1', 'target': 'topic1', 'strength': 0.8}
        ]
        
        graph_data = adapter.combine_graph_data(nodes, links)
        
        assert 'nodes' in graph_data
        assert 'links' in graph_data
        assert len(graph_data['nodes']) == 2
        assert len(graph_data['links']) == 1

    def test_adapter_handles_empty_data(self, adapter):
        """Test adapter gracefully handles empty inputs."""
        # Empty persons
        nodes = adapter.transform_persons_to_nodes([])
        assert nodes == []
        
        # Empty topics  
        nodes = adapter.transform_topics_to_nodes([])
        assert nodes == []
        
        # Empty relationships
        links = adapter.transform_relationships_to_links([])
        assert links == []

    def test_adapter_validates_required_fields(self, adapter):
        """Test adapter validates required fields in data."""
        # Missing required person fields
        invalid_person = [{'id': 'person1'}]  # Missing name, message_count
        
        with pytest.raises(ValueError, match="Missing required field"):
            adapter.transform_persons_to_nodes(invalid_person)

    def test_full_transformation_pipeline(self, adapter, sample_neo4j_persons, 
                                        sample_neo4j_topics, sample_neo4j_relationships):
        """Test complete transformation from Neo4j to 3D graph format."""
        graph_data = adapter.transform_neo4j_to_graph(
            persons=sample_neo4j_persons,
            topics=sample_neo4j_topics,
            relationships=sample_neo4j_relationships
        )
        
        # Validate structure
        assert 'nodes' in graph_data
        assert 'links' in graph_data
        
        # Validate content
        assert len(graph_data['nodes']) == 4  # 2 persons + 2 topics
        assert len(graph_data['links']) == 2
        
        # Check node types
        node_types = [node['type'] for node in graph_data['nodes']]
        assert 'person' in node_types
        assert 'topic' in node_types


class TestGraphDataModel:
    """Test GraphData dataclass model."""
    
    def test_graph_data_creation(self):
        """Test GraphData model creation and validation."""
        nodes = [{'id': 'test', 'type': 'person'}]
        links = [{'source': 'test', 'target': 'test2'}]
        
        graph_data = GraphData(nodes=nodes, links=links)
        
        assert graph_data.nodes == nodes
        assert graph_data.links == links
        
    def test_graph_data_to_dict(self):
        """Test GraphData conversion to dictionary."""
        nodes = [{'id': 'test', 'type': 'person'}]
        links = [{'source': 'test', 'target': 'test2'}]
        
        graph_data = GraphData(nodes=nodes, links=links)
        result = graph_data.to_dict()
        
        assert result['nodes'] == nodes
        assert result['links'] == links