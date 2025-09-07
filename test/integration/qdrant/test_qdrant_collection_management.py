"""
Integration tests for Qdrant collection management using Testcontainers.

This module tests collection lifecycle operations including creation,
configuration, schema management, and deletion with real Qdrant containers.

Tests cover:
- Collection creation with various vector configurations
- Collection metadata and schema operations
- Payload index management
- Collection deletion and cleanup
"""
import pytest
from qdrant_client.models import Distance, VectorParams

# # from test.utils.containers import ContainerManager  # Docker removed


@pytest.mark.integration
class TestQdrantCollectionManagement:
    """Test real Qdrant collection management operations."""
    
    def test_real_collection_management(self, container_manager: ContainerManager):
        """Test collection creation, deletion, and management operations."""
        # Arrange
        client = container_manager.get_qdrant_client()
        test_collection = "test_collection_management"
        
        # Act - Create collection
        client.create_collection(
            collection_name=test_collection,
            vectors_config=VectorParams(
                size=768,  # LaBSE dimension
                distance=Distance.COSINE
            )
        )
        
        # Verify collection exists
        collections = client.get_collections()
        collection_names = [c.name for c in collections.collections]
        assert test_collection in collection_names
        
        # Get collection info
        collection_info = client.get_collection(test_collection)
        assert collection_info.config.params.vectors.size == 768
        assert collection_info.config.params.vectors.distance == Distance.COSINE
        
        # Update collection (add payload schema)
        client.create_payload_index(
            collection_name=test_collection,
            field_name="content_type",
            field_type="keyword"
        )
        
        # Verify payload index
        collection_info_updated = client.get_collection(test_collection)
        assert "content_type" in collection_info_updated.payload_schema
        
        # Delete collection
        client.delete_collection(test_collection)
        
        # Verify deletion
        collections_after = client.get_collections()
        collection_names_after = [c.name for c in collections_after.collections]
        assert test_collection not in collection_names_after
    
    def test_collection_creation_with_different_distances(self, container_manager: ContainerManager):
        """Test creating collections with different distance metrics."""
        client = container_manager.get_qdrant_client()
        
        test_cases = [
            ("test_cosine", Distance.COSINE),
            ("test_euclidean", Distance.EUCLID),
            ("test_dot", Distance.DOT)
        ]
        
        created_collections = []
        
        try:
            for collection_name, distance_metric in test_cases:
                # Create collection with specific distance metric
                client.create_collection(
                    collection_name=collection_name,
                    vectors_config=VectorParams(size=384, distance=distance_metric)
                )
                created_collections.append(collection_name)
                
                # Verify collection configuration
                collection_info = client.get_collection(collection_name)
                assert collection_info.config.params.vectors.distance == distance_metric
                assert collection_info.config.params.vectors.size == 384
        
        finally:
            # Cleanup - delete all created collections
            for collection_name in created_collections:
                try:
                    client.delete_collection(collection_name)
                except Exception:
                    pass  # Ignore cleanup errors
    
    def test_collection_with_multiple_payload_indices(self, container_manager: ContainerManager):
        """Test creating and managing multiple payload indices on a collection."""
        client = container_manager.get_qdrant_client()
        collection_name = "test_multiple_indices"
        
        try:
            # Create collection
            client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=512, distance=Distance.COSINE)
            )
            
            # Add multiple payload indices
            indices_to_create = [
                ("message_type", "keyword"),
                ("timestamp", "integer"),
                ("user_id", "keyword"),
                ("content_length", "integer")
            ]
            
            for field_name, field_type in indices_to_create:
                client.create_payload_index(
                    collection_name=collection_name,
                    field_name=field_name,
                    field_type=field_type
                )
            
            # Verify all indices were created
            collection_info = client.get_collection(collection_name)
            payload_schema = collection_info.payload_schema
            
            for field_name, expected_type in indices_to_create:
                assert field_name in payload_schema
                # Additional type verification can be added based on Qdrant API
        
        finally:
            # Cleanup
            try:
                client.delete_collection(collection_name)
            except Exception:
                pass
    
    def test_collection_info_retrieval(self, container_manager: ContainerManager):
        """Test retrieving detailed collection information."""
        client = container_manager.get_qdrant_client()
        collection_name = "test_collection_info"
        
        try:
            # Create collection with specific configuration
            client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=256, distance=Distance.EUCLID)
            )
            
            # Retrieve and verify collection information
            collection_info = client.get_collection(collection_name)
            
            # Assert collection properties
            assert collection_info.status == "green"  # or appropriate status
            assert collection_info.vectors_count == 0  # Empty collection
            assert collection_info.config.params.vectors.size == 256
            assert collection_info.config.params.vectors.distance == Distance.EUCLID
        
        finally:
            # Cleanup
            try:
                client.delete_collection(collection_name)
            except Exception:
                pass
    
    def test_collection_recreation_after_deletion(self, container_manager: ContainerManager):
        """Test creating a collection with the same name after deletion."""
        client = container_manager.get_qdrant_client()
        collection_name = "test_recreation"
        
        # First creation
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=128, distance=Distance.COSINE)
        )
        
        # Verify creation
        collections = client.get_collections()
        collection_names = [c.name for c in collections.collections]
        assert collection_name in collection_names
        
        # Delete collection
        client.delete_collection(collection_name)
        
        # Verify deletion
        collections_after_delete = client.get_collections()
        collection_names_after = [c.name for c in collections_after_delete.collections]
        assert collection_name not in collection_names_after
        
        # Recreate with different configuration
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=512, distance=Distance.DOT)
        )
        
        # Verify recreation with new configuration
        collection_info = client.get_collection(collection_name)
        assert collection_info.config.params.vectors.size == 512
        assert collection_info.config.params.vectors.distance == Distance.DOT
        
        # Cleanup
        try:
            client.delete_collection(collection_name)
        except Exception:
            pass