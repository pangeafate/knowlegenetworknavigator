"""
Integration tests for Qdrant vector CRUD operations using Testcontainers.

This module tests vector lifecycle operations including insertion, retrieval,
updates, similarity search, and deletion with real Qdrant containers.

Tests cover:
- Vector insertion with various payload types
- Vector retrieval and data integrity verification
- Vector updates and modifications
- Basic similarity search functionality
- Vector deletion operations
"""
import time
from datetime import datetime
import numpy as np
import pytest
from qdrant_client.models import Distance, VectorParams, Filter, FieldCondition

# # from test.utils.containers import ContainerManager  # Docker removed


@pytest.mark.integration
class TestQdrantVectorOperations:
    """Test real Qdrant vector CRUD operations."""
    
    def test_real_vector_crud_operations(self, container_manager: ContainerManager):
        """Test real vector CRUD operations with performance tracking."""
        # Arrange
        client = container_manager.get_qdrant_client()
        collection_name = "test_vector_crud"
        
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=768, distance=Distance.COSINE)
        )
        
        # Generate test vectors (realistic embeddings)
        test_vectors = []
        for i in range(20):
            # Create realistic-looking embeddings (normalized random vectors)
            vector = np.random.normal(0, 1, 768).tolist()
            # Normalize to unit vector (common for embeddings)
            norm = np.linalg.norm(vector)
            vector = (np.array(vector) / norm).tolist()
            
            test_vectors.append({
                "id": f"vector_{i}",
                "vector": vector,
                "payload": {
                    "content_type": "message",
                    "source_id": f"msg_{i}",
                    "timestamp": int(datetime.now().timestamp()),
                    "content": f"Test message content {i}"
                }
            })
        
        # Act - Insert vectors (batch operation)
        start_time = time.time()
        
        client.upsert(
            collection_name=collection_name,
            points=test_vectors
        )
        
        insert_time = time.time() - start_time
        
        # Wait for indexing
        time.sleep(0.5)
        
        # Read vectors back
        read_start = time.time()
        
        # Get specific vectors
        retrieved_points = client.retrieve(
            collection_name=collection_name,
            ids=[f"vector_{i}" for i in range(10)]  # First 10
        )
        
        read_time = time.time() - read_start
        
        # Update vectors
        update_start = time.time()
        
        updated_vectors = []
        for i in range(5):  # Update first 5
            updated_vectors.append({
                "id": f"vector_{i}",
                "vector": test_vectors[i]["vector"],  # Same vector
                "payload": {
                    **test_vectors[i]["payload"],
                    "updated": True,
                    "update_timestamp": int(datetime.now().timestamp())
                }
            })
        
        client.upsert(
            collection_name=collection_name,
            points=updated_vectors
        )
        
        update_time = time.time() - update_start
        
        # Verify updates
        updated_points = client.retrieve(
            collection_name=collection_name,
            ids=[f"vector_{i}" for i in range(5)]
        )
        
        # Assert
        assert len(retrieved_points) == 10
        assert len(updated_points) == 5
        
        # Performance assertions (reasonable times for 20 vectors)
        assert insert_time < 2.0  # Should insert 20 vectors in under 2 seconds
        assert read_time < 1.0   # Should retrieve 10 vectors in under 1 second  
        assert update_time < 1.0  # Should update 5 vectors in under 1 second
        
        # Verify data integrity
        for point in updated_points:
            assert point.payload["updated"] is True
            assert "update_timestamp" in point.payload
            
        # Verify vector dimensions are preserved
        for point in retrieved_points:
            assert len(point.vector) == 768
        
        # Cleanup
        try:
            client.delete_collection(collection_name)
        except Exception:
            pass
    
    def test_vector_insertion_with_complex_payloads(self, container_manager: ContainerManager):
        """Test vector insertion with various payload data types."""
        client = container_manager.get_qdrant_client()
        collection_name = "test_complex_payloads"
        
        try:
            client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=256, distance=Distance.COSINE)
            )
            
            # Create vectors with complex payloads
            complex_vectors = []
            for i in range(5):
                vector = np.random.normal(0, 1, 256).tolist()
                norm = np.linalg.norm(vector)
                vector = (np.array(vector) / norm).tolist()
                
                complex_vectors.append({
                    "id": f"complex_{i}",
                    "vector": vector,
                    "payload": {
                        "string_field": f"text_{i}",
                        "integer_field": i * 100,
                        "float_field": i * 3.14,
                        "boolean_field": i % 2 == 0,
                        "array_field": [f"item_{j}" for j in range(i + 1)],
                        "nested_object": {
                            "sub_field": f"nested_{i}",
                            "sub_number": i ** 2
                        },
                        "timestamp": int(datetime.now().timestamp())
                    }
                })
            
            # Insert vectors
            client.upsert(collection_name=collection_name, points=complex_vectors)
            
            # Wait for indexing
            time.sleep(0.5)
            
            # Retrieve and verify
            retrieved_points = client.retrieve(
                collection_name=collection_name,
                ids=[f"complex_{i}" for i in range(5)]
            )
            
            assert len(retrieved_points) == 5
            
            for point in retrieved_points:
                payload = point.payload
                assert "string_field" in payload
                assert "integer_field" in payload
                assert "float_field" in payload
                assert "boolean_field" in payload
                assert "array_field" in payload
                assert "nested_object" in payload
                
        finally:
            try:
                client.delete_collection(collection_name)
            except Exception:
                pass
    
    def test_basic_similarity_search(self, container_manager: ContainerManager):
        """Test basic vector similarity search operations."""
        client = container_manager.get_qdrant_client()
        collection_name = "test_similarity_search"
        
        try:
            client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=128, distance=Distance.COSINE)
            )
            
            # Create test vectors with known relationships
            reference_vector = np.random.normal(0, 1, 128)
            reference_vector = reference_vector / np.linalg.norm(reference_vector)
            
            test_vectors = []
            for i in range(10):
                if i < 3:
                    # Create similar vectors (add small noise)
                    vector = reference_vector + np.random.normal(0, 0.1, 128)
                else:
                    # Create dissimilar vectors
                    vector = np.random.normal(0, 1, 128)
                
                vector = vector / np.linalg.norm(vector)
                
                test_vectors.append({
                    "id": f"search_{i}",
                    "vector": vector.tolist(),
                    "payload": {
                        "category": "similar" if i < 3 else "dissimilar",
                        "index": i
                    }
                })
            
            # Insert vectors
            client.upsert(collection_name=collection_name, points=test_vectors)
            time.sleep(0.5)
            
            # Perform search
            search_results = client.search(
                collection_name=collection_name,
                query_vector=reference_vector.tolist(),
                limit=5
            )
            
            # Assert search results
            assert len(search_results) == 5
            
            # First few results should be the similar vectors
            for i, result in enumerate(search_results[:3]):
                assert result.payload["category"] == "similar"
                assert result.score > 0.8  # High similarity score
            
        finally:
            try:
                client.delete_collection(collection_name)
            except Exception:
                pass