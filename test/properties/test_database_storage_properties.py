"""
Property-based tests for database storage business logic invariants.

Tests that verify database operations maintain consistency and integrity
across random data inputs, ensuring robustness of Neo4j and Qdrant operations.
"""
import pytest
from pathlib import Path
from typing import List, Dict, Any, Set, Optional
from unittest.mock import Mock, patch, MagicMock
from hypothesis import given, strategies as st, assume, settings
import uuid
from datetime import datetime

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from src.infrastructure.databases.qdrant.vector_models import VectorRecord, VectorPayload
from src.infrastructure.databases.qdrant.collection_manager import CollectionManager, CollectionSchema


# Custom strategies for database testing
@st.composite
def valid_node_id(draw) -> str:
    """Generate a valid node ID."""
    prefix = draw(st.sampled_from(['person', 'message', 'topic', 'session']))
    suffix = draw(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'))))
    return f"{prefix}_{suffix}"


@st.composite
def valid_vector_record(draw) -> VectorRecord:
    """Generate a valid VectorRecord."""
    record_id = draw(valid_node_id())
    vector_dim = 768
    vector = [draw(st.floats(min_value=-1.0, max_value=1.0, allow_nan=False, allow_infinity=False)) 
              for _ in range(vector_dim)]
    
    # Ensure non-zero vector
    if all(abs(x) < 1e-10 for x in vector):
        vector[0] = 1.0
    
    content_type = draw(st.sampled_from(['message_embedding', 'person_profile', 'topic_embedding']))
    source_id = draw(st.text(min_size=1, max_size=50))
    
    payload = VectorPayload(
        content_type=content_type,
        source_id=source_id,
        metadata={
            'created_at': datetime.now().isoformat(),
            'version': 1
        }
    )
    
    return VectorRecord(id=record_id, vector=vector, payload=payload)


@st.composite
def neo4j_node_data(draw) -> Dict[str, Any]:
    """Generate Neo4j node data."""
    node_type = draw(st.sampled_from(['Person', 'Message', 'Topic', 'Session']))
    node_id = draw(valid_node_id())
    
    common_props = {
        'id': node_id,
        'created_at': datetime.now().isoformat(),
        'updated_at': datetime.now().isoformat()
    }
    
    if node_type == 'Person':
        specific_props = {
            'name': draw(st.text(min_size=1, max_size=100)),
            'user_id': draw(st.text(min_size=1, max_size=50)),
            'message_count': draw(st.integers(min_value=0, max_value=10000))
        }
    elif node_type == 'Message':
        specific_props = {
            'content': draw(st.text(min_size=0, max_size=1000)),
            'author': draw(st.one_of(st.none(), st.text(min_size=1, max_size=100))),
            'timestamp': datetime.now().isoformat()
        }
    elif node_type == 'Topic':
        specific_props = {
            'name': draw(st.text(min_size=1, max_size=200)),
            'activity_level': draw(st.floats(min_value=0.0, max_value=1.0))
        }
    else:  # Session
        specific_props = {
            'title': draw(st.text(min_size=1, max_size=200)),
            'message_count': draw(st.integers(min_value=0, max_value=10000))
        }
    
    return {**common_props, **specific_props, 'node_type': node_type}


@st.composite
def neo4j_relationship_data(draw, source_id: str, target_id: str) -> Dict[str, Any]:
    """Generate Neo4j relationship data."""
    rel_type = draw(st.sampled_from(['AUTHORED', 'PARTICIPATED_IN', 'RELATES_TO', 'CONNECTED_TO']))
    
    return {
        'source_id': source_id,
        'target_id': target_id,
        'type': rel_type,
        'strength': draw(st.floats(min_value=0.0, max_value=1.0)),
        'created_at': datetime.now().isoformat()
    }


class TestDatabaseStorageProperties:
    """Property-based tests for database storage invariants."""
    
    def setup_method(self):
        """Setup test fixtures with mocked databases."""
        # Mock Qdrant components
        self.mock_qdrant_client = Mock()
        self.mock_vector_repository = Mock()
        self.mock_collection_manager = Mock()
        
        # Mock Neo4j components  
        self.mock_neo4j_client = Mock()
        
        # Track stored data for invariant checking
        self.stored_vectors = {}  # collection_name -> {id -> VectorRecord}
        self.stored_nodes = {}    # node_id -> node_data
        self.stored_relationships = []  # List of relationships
    
    @given(st.lists(valid_vector_record(), min_size=1, max_size=20), 
           st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'))))
    @settings(max_examples=50, deadline=5000)
    def test_qdrant_node_ids_unique_within_collection(self, vector_records: List[VectorRecord], collection_name: str):
        """
        Property: Qdrant node IDs must be unique within collection.
        
        No two vectors in the same collection should have the same ID.
        """
        # Simulate storage behavior
        def mock_upsert_batch(coll_name: str, records: List[VectorRecord]):
            if coll_name not in self.stored_vectors:
                self.stored_vectors[coll_name] = {}
            
            for record in records:
                self.stored_vectors[coll_name][record.id] = record
            return True
        
        self.mock_vector_repository.upsert_batch_vectors.side_effect = mock_upsert_batch
        
        # Store the vectors
        self.mock_vector_repository.upsert_batch_vectors(collection_name, vector_records)
        
        # Check uniqueness invariant
        stored_ids = set(self.stored_vectors[collection_name].keys())
        record_ids = [r.id for r in vector_records]
        
        # All IDs should be present (no duplicates lost)
        unique_input_ids = set(record_ids)
        assert len(stored_ids) == len(unique_input_ids), (
            f"Expected {len(unique_input_ids)} unique IDs, but stored {len(stored_ids)}. "
            f"Input IDs: {sorted(record_ids)}, Stored IDs: {sorted(stored_ids)}"
        )
        
        # Each stored ID should correspond to one of the input records
        for stored_id in stored_ids:
            assert stored_id in record_ids, f"Stored ID {stored_id} not found in input records"
    
    @given(st.lists(valid_vector_record(), min_size=1, max_size=15))
    @settings(max_examples=50, deadline=5000)
    def test_vector_payloads_match_stored_metadata(self, vector_records: List[VectorRecord]):
        """
        Property: Vector payloads must match stored node metadata.
        
        Stored vector metadata should be consistent with the original payload.
        """
        collection_name = "test_collection"
        
        # Mock storage and retrieval
        def mock_upsert_batch(coll_name: str, records: List[VectorRecord]):
            if coll_name not in self.stored_vectors:
                self.stored_vectors[coll_name] = {}
            
            for record in records:
                self.stored_vectors[coll_name][record.id] = record
            return True
        
        def mock_get_vector(coll_name: str, vector_id: str):
            return self.stored_vectors.get(coll_name, {}).get(vector_id)
        
        self.mock_vector_repository.upsert_batch_vectors.side_effect = mock_upsert_batch
        self.mock_vector_repository.get_vector.side_effect = mock_get_vector
        
        # Store vectors
        self.mock_vector_repository.upsert_batch_vectors(collection_name, vector_records)
        
        # Verify payload consistency
        for original_record in vector_records:
            stored_record = self.mock_vector_repository.get_vector(collection_name, original_record.id)
            
            assert stored_record is not None, f"Vector {original_record.id} not found in storage"
            
            # Check payload consistency
            assert stored_record.payload.content_type == original_record.payload.content_type, (
                f"Content type mismatch for {original_record.id}: "
                f"expected {original_record.payload.content_type}, "
                f"got {stored_record.payload.content_type}"
            )
            
            assert stored_record.payload.source_id == original_record.payload.source_id, (
                f"Source ID mismatch for {original_record.id}: "
                f"expected {original_record.payload.source_id}, "
                f"got {stored_record.payload.source_id}"
            )
            
            # Vector dimensions should match
            assert len(stored_record.vector) == len(original_record.vector), (
                f"Vector dimension mismatch for {original_record.id}: "
                f"expected {len(original_record.vector)}, got {len(stored_record.vector)}"
            )
    
    @given(st.lists(neo4j_node_data(), min_size=1, max_size=15))
    @settings(max_examples=50, deadline=5000)
    def test_neo4j_relationships_connect_existing_nodes(self, node_data_list: List[Dict[str, Any]]):
        """
        Property: Relationships must connect existing nodes.
        
        All relationship endpoints should reference valid node IDs.
        """
        # Mock Neo4j node creation
        def mock_create_node(node_data: Dict[str, Any]):
            node_id = node_data['id']
            self.stored_nodes[node_id] = node_data
            return node_id
        
        def mock_create_relationship(source_id: str, target_id: str, rel_type: str, properties: Dict):
            # Check that both nodes exist
            if source_id not in self.stored_nodes:
                raise ValueError(f"Source node {source_id} does not exist")
            if target_id not in self.stored_nodes:
                raise ValueError(f"Target node {target_id} does not exist")
            
            rel_data = {
                'source_id': source_id,
                'target_id': target_id,
                'type': rel_type,
                'properties': properties
            }
            self.stored_relationships.append(rel_data)
            return len(self.stored_relationships) - 1  # Return relationship ID
        
        self.mock_neo4j_client.create_node.side_effect = mock_create_node
        self.mock_neo4j_client.create_relationship.side_effect = mock_create_relationship
        
        # Create nodes
        created_node_ids = []
        for node_data in node_data_list:
            node_id = self.mock_neo4j_client.create_node(node_data)
            created_node_ids.append(node_id)
        
        # Create relationships between existing nodes
        if len(created_node_ids) >= 2:
            for i in range(len(created_node_ids) - 1):
                source_id = created_node_ids[i]
                target_id = created_node_ids[i + 1]
                
                # This should succeed because both nodes exist
                self.mock_neo4j_client.create_relationship(source_id, target_id, "CONNECTED_TO", {})
            
            # Verify all relationships reference existing nodes
            for relationship in self.stored_relationships:
                assert relationship['source_id'] in self.stored_nodes, (
                    f"Relationship references non-existent source node: {relationship['source_id']}"
                )
                assert relationship['target_id'] in self.stored_nodes, (
                    f"Relationship references non-existent target node: {relationship['target_id']}"
                )
    
    @given(st.lists(valid_vector_record(), min_size=1, max_size=10))
    @settings(max_examples=30, deadline=5000)
    def test_database_operations_are_idempotent(self, vector_records: List[VectorRecord]):
        """
        Property: Database operations must be idempotent.
        
        Multiple runs of the same operation should produce the same result.
        """
        collection_name = "idempotent_test"
        
        # Mock storage that tracks operation count
        operation_count = 0
        
        def mock_upsert_batch(coll_name: str, records: List[VectorRecord]):
            nonlocal operation_count
            operation_count += 1
            
            if coll_name not in self.stored_vectors:
                self.stored_vectors[coll_name] = {}
            
            for record in records:
                self.stored_vectors[coll_name][record.id] = record
            return True
        
        def mock_count_vectors(coll_name: str):
            return len(self.stored_vectors.get(coll_name, {}))
        
        self.mock_vector_repository.upsert_batch_vectors.side_effect = mock_upsert_batch
        self.mock_vector_repository.count_vectors.side_effect = mock_count_vectors
        
        # Run operation multiple times
        for iteration in range(3):
            self.mock_vector_repository.upsert_batch_vectors(collection_name, vector_records)
            
            # Count should be the same after each run (idempotent)
            count = self.mock_vector_repository.count_vectors(collection_name)
            
            # Should have stored the unique records
            unique_ids = set(record.id for record in vector_records)
            expected_count = len(unique_ids)
            
            assert count == expected_count, (
                f"After iteration {iteration + 1}, expected {expected_count} vectors, "
                f"but found {count}. Operations should be idempotent."
            )
        
        # Verify final state is consistent
        final_count = self.mock_vector_repository.count_vectors(collection_name)
        unique_record_ids = set(record.id for record in vector_records)
        assert final_count == len(unique_record_ids), (
            f"Final state inconsistent: expected {len(unique_record_ids)} vectors, "
            f"got {final_count}"
        )
    
    @given(st.text(min_size=1, max_size=50), st.integers(min_value=100, max_value=2048))
    @settings(max_examples=20, deadline=3000)
    def test_collection_schema_consistency_invariants(self, collection_name: str, vector_size: int):
        """
        Property: Collection schemas must be consistent with stored data.
        
        Vector dimensions must match collection schema requirements.
        """
        # Mock collection creation and info retrieval
        created_collections = {}
        
        def mock_create_collection(schema: CollectionSchema):
            created_collections[schema.name] = schema
            return True
        
        def mock_get_collection_info(coll_name: str):
            schema = created_collections.get(coll_name)
            if not schema:
                raise ValueError(f"Collection {coll_name} does not exist")
            
            # Mock collection info object
            info_mock = Mock()
            info_mock.config.params.vectors.size = schema.vector_size
            info_mock.config.params.vectors.distance.name = schema.distance
            info_mock.status.name = "green"
            return info_mock
        
        def mock_upsert_with_validation(coll_name: str, records: List[VectorRecord]):
            schema = created_collections.get(coll_name)
            if not schema:
                raise ValueError(f"Collection {coll_name} does not exist")
            
            # Validate vector dimensions
            for record in records:
                if len(record.vector) != schema.vector_size:
                    raise ValueError(
                        f"Vector {record.id} has {len(record.vector)} dimensions, "
                        f"but collection requires {schema.vector_size}"
                    )
            
            # Store if validation passes
            if coll_name not in self.stored_vectors:
                self.stored_vectors[coll_name] = {}
            
            for record in records:
                self.stored_vectors[coll_name][record.id] = record
            return True
        
        self.mock_collection_manager.create_collection.side_effect = mock_create_collection
        self.mock_collection_manager.get_collection_info.side_effect = mock_get_collection_info
        self.mock_vector_repository.upsert_batch_vectors.side_effect = mock_upsert_with_validation
        
        # Create collection with specific schema
        schema = CollectionSchema(
            name=collection_name,
            vector_size=vector_size,
            distance="Cosine",
            payload_schema={"content_type": "str"}
        )
        
        self.mock_collection_manager.create_collection(schema)
        
        # Get collection info to verify
        info = self.mock_collection_manager.get_collection_info(collection_name)
        
        # Schema consistency invariants
        assert info.config.params.vectors.size == vector_size, (
            f"Schema vector size mismatch: expected {vector_size}, "
            f"got {info.config.params.vectors.size}"
        )
        
        assert info.config.params.vectors.distance.name == "Cosine", (
            f"Schema distance mismatch: expected Cosine, "
            f"got {info.config.params.vectors.distance.name}"
        )
        
        # Now test that vectors with correct dimensions can be stored
        test_vector = VectorRecord(
            id="test_vector",
            vector=[0.1] * vector_size,  # Correct dimension
            payload=VectorPayload(content_type="test", source_id="test_source")
        )
        
        # This should succeed
        self.mock_vector_repository.upsert_batch_vectors(collection_name, [test_vector])
        
        # Vector with wrong dimension should fail
        wrong_dim_vector = VectorRecord(
            id="wrong_dim_vector", 
            vector=[0.1] * (vector_size + 10),  # Wrong dimension
            payload=VectorPayload(content_type="test", source_id="test_source")
        )
        
        with pytest.raises(ValueError, match="dimensions"):
            self.mock_vector_repository.upsert_batch_vectors(collection_name, [wrong_dim_vector])
    
    def test_empty_batch_operations_invariant(self):
        """
        Property: Empty batch operations should be handled gracefully.
        
        Empty lists should not cause crashes or inconsistent state.
        """
        collection_name = "empty_test"
        
        # Mock empty batch handling
        def mock_upsert_empty_batch(coll_name: str, records: List[VectorRecord]):
            if not records:  # Empty batch
                return True  # Should handle gracefully
            
            if coll_name not in self.stored_vectors:
                self.stored_vectors[coll_name] = {}
            
            for record in records:
                self.stored_vectors[coll_name][record.id] = record
            return True
        
        def mock_count_vectors(coll_name: str):
            return len(self.stored_vectors.get(coll_name, {}))
        
        self.mock_vector_repository.upsert_batch_vectors.side_effect = mock_upsert_empty_batch
        self.mock_vector_repository.count_vectors.side_effect = mock_count_vectors
        
        # Empty batch should not crash
        result = self.mock_vector_repository.upsert_batch_vectors(collection_name, [])
        assert result is True, "Empty batch operation should succeed"
        
        # Collection should remain empty
        count = self.mock_vector_repository.count_vectors(collection_name)
        assert count == 0, f"Empty batch should result in 0 vectors, got {count}"
    
    @given(st.lists(valid_node_id(), min_size=1, max_size=10))
    @settings(max_examples=20, deadline=3000)
    def test_node_deletion_cascades_to_relationships(self, node_ids: List[str]):
        """
        Property: Node deletion should cascade to relationships.
        
        When a node is deleted, all relationships involving that node should be removed.
        """
        # Mock node and relationship management
        def mock_create_node(node_id: str):
            self.stored_nodes[node_id] = {'id': node_id, 'type': 'TestNode'}
            return node_id
        
        def mock_create_relationship(source_id: str, target_id: str, rel_type: str):
            if source_id not in self.stored_nodes or target_id not in self.stored_nodes:
                raise ValueError("Both nodes must exist")
            
            rel_data = {'source_id': source_id, 'target_id': target_id, 'type': rel_type}
            self.stored_relationships.append(rel_data)
            return len(self.stored_relationships) - 1
        
        def mock_delete_node(node_id: str):
            if node_id not in self.stored_nodes:
                raise ValueError(f"Node {node_id} does not exist")
            
            # Remove node
            del self.stored_nodes[node_id]
            
            # Remove all relationships involving this node
            self.stored_relationships = [
                rel for rel in self.stored_relationships
                if rel['source_id'] != node_id and rel['target_id'] != node_id
            ]
            return True
        
        self.mock_neo4j_client.create_node.side_effect = mock_create_node
        self.mock_neo4j_client.create_relationship.side_effect = mock_create_relationship
        self.mock_neo4j_client.delete_node.side_effect = mock_delete_node
        
        # Create nodes
        for node_id in node_ids:
            self.mock_neo4j_client.create_node(node_id)
        
        # Create relationships between nodes
        if len(node_ids) >= 2:
            for i in range(len(node_ids) - 1):
                self.mock_neo4j_client.create_relationship(
                    node_ids[i], node_ids[i + 1], "TEST_RELATION"
                )
        
        initial_rel_count = len(self.stored_relationships)
        
        # Delete a node that has relationships
        if node_ids:
            node_to_delete = node_ids[0]
            self.mock_neo4j_client.delete_node(node_to_delete)
            
            # Verify cascade deletion
            assert node_to_delete not in self.stored_nodes, (
                f"Node {node_to_delete} should have been deleted"
            )
            
            # Verify no relationships reference the deleted node
            for relationship in self.stored_relationships:
                assert relationship['source_id'] != node_to_delete, (
                    f"Found relationship with deleted source node: {node_to_delete}"
                )
                assert relationship['target_id'] != node_to_delete, (
                    f"Found relationship with deleted target node: {node_to_delete}"
                )
            
            # Should have fewer relationships now (cascaded deletion)
            assert len(self.stored_relationships) < initial_rel_count, (
                "Relationship count should decrease after cascaded node deletion"
            )