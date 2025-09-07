"""
Integration tests for Qdrant batch operations and performance using Testcontainers.

This module tests high-volume vector operations, performance characteristics,
and batch processing capabilities with real Qdrant containers.

Tests cover:
- Batch insertion performance with large datasets
- Bulk retrieval operations and timing
- Performance benchmarks for various operation sizes
- Memory and resource usage during bulk operations
"""
import time
from datetime import datetime
import numpy as np
import pytest
from qdrant_client.models import Distance, VectorParams

# # from test.utils.containers import ContainerManager  # Docker removed


@pytest.mark.integration
class TestQdrantBatchPerformance:
    """Test real Qdrant batch operations and performance characteristics."""
    
    def test_real_batch_operations_performance(self, container_manager: ContainerManager):
        """Test batch operations performance with various dataset sizes."""
        client = container_manager.get_qdrant_client()
        collection_name = "test_batch_performance"
        
        try:
            client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=384, distance=Distance.COSINE)
            )
            
            batch_sizes = [10, 50, 100, 500]
            performance_results = {}
            
            for batch_size in batch_sizes:
                # Generate batch of vectors
                test_vectors = []
                for i in range(batch_size):
                    vector = np.random.normal(0, 1, 384).tolist()
                    norm = np.linalg.norm(vector)
                    vector = (np.array(vector) / norm).tolist()
                    
                    test_vectors.append({
                        "id": f"batch_{batch_size}_{i}",
                        "vector": vector,
                        "payload": {
                            "batch_size": batch_size,
                            "batch_index": i,
                            "content_type": "performance_test",
                            "timestamp": int(datetime.now().timestamp())
                        }
                    })
                
                # Measure insertion performance
                start_time = time.time()
                client.upsert(collection_name=collection_name, points=test_vectors)
                insertion_time = time.time() - start_time
                
                # Wait for indexing
                time.sleep(0.1)
                
                # Measure retrieval performance
                start_time = time.time()
                retrieved_points = client.retrieve(
                    collection_name=collection_name,
                    ids=[f"batch_{batch_size}_{i}" for i in range(batch_size)]
                )
                retrieval_time = time.time() - start_time
                
                performance_results[batch_size] = {
                    "insertion_time": insertion_time,
                    "retrieval_time": retrieval_time,
                    "insertion_rate": batch_size / insertion_time,
                    "retrieval_rate": batch_size / retrieval_time
                }
                
                # Verify data integrity
                assert len(retrieved_points) == batch_size
                for point in retrieved_points:
                    assert point.payload["batch_size"] == batch_size
                    assert len(point.vector) == 384
            
            # Performance assertions
            for batch_size, results in performance_results.items():
                # Insertion should be reasonable (adjust thresholds as needed)
                assert results["insertion_time"] < batch_size * 0.1  # 100ms per vector max
                assert results["retrieval_time"] < batch_size * 0.05  # 50ms per vector max
                
                # Rate should improve with larger batches (batching efficiency)
                if batch_size > 10:
                    assert results["insertion_rate"] > 5  # At least 5 vectors/second
                    assert results["retrieval_rate"] > 20  # At least 20 vectors/second
        
        finally:
            try:
                client.delete_collection(collection_name)
            except Exception:
                pass
    
    def test_large_dataset_insertion_performance(self, container_manager: ContainerManager):
        """Test performance with a large dataset to identify potential bottlenecks."""
        client = container_manager.get_qdrant_client()
        collection_name = "test_large_dataset"
        
        try:
            client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=512, distance=Distance.COSINE)
            )
            
            # Create a large dataset (1000 vectors)
            large_dataset_size = 1000
            chunk_size = 100  # Insert in chunks to avoid memory issues
            
            total_insertion_time = 0
            
            for chunk_start in range(0, large_dataset_size, chunk_size):
                chunk_end = min(chunk_start + chunk_size, large_dataset_size)
                chunk_vectors = []
                
                for i in range(chunk_start, chunk_end):
                    vector = np.random.normal(0, 1, 512).tolist()
                    norm = np.linalg.norm(vector)
                    vector = (np.array(vector) / norm).tolist()
                    
                    chunk_vectors.append({
                        "id": f"large_{i}",
                        "vector": vector,
                        "payload": {
                            "chunk": chunk_start // chunk_size,
                            "global_index": i,
                            "content_type": "large_dataset_test"
                        }
                    })
                
                # Insert chunk
                start_time = time.time()
                client.upsert(collection_name=collection_name, points=chunk_vectors)
                chunk_insertion_time = time.time() - start_time
                total_insertion_time += chunk_insertion_time
                
                # Brief pause to allow indexing
                time.sleep(0.05)
            
            # Verify collection size
            collection_info = client.get_collection(collection_name)
            assert collection_info.vectors_count == large_dataset_size
            
            # Performance assertions for large dataset
            average_insertion_rate = large_dataset_size / total_insertion_time
            assert average_insertion_rate > 50  # At least 50 vectors/second for large batches
            assert total_insertion_time < 60  # Complete insertion within 1 minute
            
        finally:
            try:
                client.delete_collection(collection_name)
            except Exception:
                pass
    
    def test_batch_retrieval_with_pagination(self, container_manager: ContainerManager):
        """Test retrieving large numbers of vectors with pagination-like access."""
        client = container_manager.get_qdrant_client()
        collection_name = "test_batch_retrieval"
        
        try:
            client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=256, distance=Distance.COSINE)
            )
            
            # Insert a moderate dataset
            dataset_size = 200
            test_vectors = []
            
            for i in range(dataset_size):
                vector = np.random.normal(0, 1, 256).tolist()
                norm = np.linalg.norm(vector)
                vector = (np.array(vector) / norm).tolist()
                
                test_vectors.append({
                    "id": f"paginated_{i}",
                    "vector": vector,
                    "payload": {
                        "page_group": i // 20,  # 20 items per "page"
                        "item_index": i
                    }
                })
            
            # Insert all vectors
            client.upsert(collection_name=collection_name, points=test_vectors)
            time.sleep(0.5)  # Wait for indexing
            
            # Test paginated retrieval
            page_size = 25
            pages_retrieved = 0
            total_retrieval_time = 0
            
            for page_start in range(0, dataset_size, page_size):
                page_end = min(page_start + page_size, dataset_size)
                page_ids = [f"paginated_{i}" for i in range(page_start, page_end)]
                
                start_time = time.time()
                page_results = client.retrieve(
                    collection_name=collection_name,
                    ids=page_ids
                )
                page_retrieval_time = time.time() - start_time
                total_retrieval_time += page_retrieval_time
                
                assert len(page_results) == len(page_ids)
                pages_retrieved += 1
            
            # Performance assertions
            average_page_time = total_retrieval_time / pages_retrieved
            assert average_page_time < 0.5  # Each page should retrieve in under 500ms
            assert total_retrieval_time < 5.0  # Total retrieval under 5 seconds
            
        finally:
            try:
                client.delete_collection(collection_name)
            except Exception:
                pass