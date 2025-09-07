"""
Integration tests for Qdrant advanced operations using Testcontainers.

This module tests advanced Qdrant functionality including concurrent operations,
vector model integration, memory management with large datasets, and complex
search scenarios with real Qdrant containers.

Tests cover:
- Concurrent vector operations and thread safety
- Vector model integration and type validation
- Memory management with large datasets
- Advanced search and filtering capabilities
"""
import time
import threading
from datetime import datetime
import numpy as np
import pytest
from qdrant_client.models import Distance, VectorParams, Filter, FieldCondition, Range

# # from test.utils.containers import ContainerManager  # Docker removed
from src.infrastructure.databases.qdrant.vector_models import (
    VectorRecord, VectorPayload, MessageVector, PersonVector, ThreadVector
)


@pytest.mark.integration
class TestQdrantAdvancedOperations:
    """Test real Qdrant advanced operations and edge cases."""
    
    def test_real_concurrent_vector_operations(self, container_manager: ContainerManager):
        """Test concurrent vector operations to verify thread safety."""
        client = container_manager.get_qdrant_client()
        collection_name = "test_concurrent_ops"
        
        try:
            client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=256, distance=Distance.COSINE)
            )
            
            # Shared state for thread synchronization
            results = []
            errors = []
            thread_count = 5
            vectors_per_thread = 20
            
            def concurrent_insert_task(thread_id: int):
                """Task to be run concurrently by multiple threads."""
                try:
                    thread_vectors = []
                    for i in range(vectors_per_thread):
                        vector = np.random.normal(0, 1, 256).tolist()
                        norm = np.linalg.norm(vector)
                        vector = (np.array(vector) / norm).tolist()
                        
                        thread_vectors.append({
                            "id": f"thread_{thread_id}_vector_{i}",
                            "vector": vector,
                            "payload": {
                                "thread_id": thread_id,
                                "vector_index": i,
                                "timestamp": int(datetime.now().timestamp()),
                                "content_type": "concurrent_test"
                            }
                        })
                    
                    # Insert vectors for this thread
                    start_time = time.time()
                    client.upsert(collection_name=collection_name, points=thread_vectors)
                    insertion_time = time.time() - start_time
                    
                    results.append({
                        "thread_id": thread_id,
                        "vectors_inserted": len(thread_vectors),
                        "insertion_time": insertion_time
                    })
                    
                except Exception as e:
                    errors.append(f"Thread {thread_id}: {str(e)}")
            
            # Launch concurrent threads
            threads = []
            for thread_id in range(thread_count):
                thread = threading.Thread(target=concurrent_insert_task, args=(thread_id,))
                threads.append(thread)
                thread.start()
            
            # Wait for all threads to complete
            for thread in threads:
                thread.join()
            
            # Verify results
            assert len(errors) == 0, f"Concurrent operations failed: {errors}"
            assert len(results) == thread_count
            
            # Wait for indexing
            time.sleep(1.0)
            
            # Verify all vectors were inserted correctly
            total_expected_vectors = thread_count * vectors_per_thread
            collection_info = client.get_collection(collection_name)
            assert collection_info.vectors_count == total_expected_vectors
            
            # Performance verification - concurrent operations should be reasonably fast
            total_insertion_time = sum(result["insertion_time"] for result in results)
            average_insertion_time = total_insertion_time / thread_count
            assert average_insertion_time < 5.0  # Each thread should complete within 5 seconds
            
        finally:
            try:
                client.delete_collection(collection_name)
            except Exception:
                pass
    
    def test_real_vector_models_integration(self, container_manager: ContainerManager):
        """Test integration with custom vector model classes."""
        client = container_manager.get_qdrant_client()
        collection_name = "test_vector_models"
        
        try:
            client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=384, distance=Distance.COSINE)
            )
            
            # Create sample vector records using model classes
            message_vectors = []
            person_vectors = []
            
            # Create MessageVector instances
            for i in range(10):
                vector = np.random.normal(0, 1, 384).tolist()
                norm = np.linalg.norm(vector)
                vector = (np.array(vector) / norm).tolist()
                
                message_vector = MessageVector(
                    id=f"msg_{i}",
                    vector=vector,
                    message_id=f"message_{i}",
                    content=f"Test message content {i}",
                    author_id=f"author_{i % 3}",
                    timestamp=datetime.now(),
                    thread_id=f"thread_{i % 2}"
                )
                message_vectors.append(message_vector)
            
            # Create PersonVector instances
            for i in range(5):
                vector = np.random.normal(0, 1, 384).tolist()
                norm = np.linalg.norm(vector)
                vector = (np.array(vector) / norm).tolist()
                
                person_vector = PersonVector(
                    id=f"person_{i}",
                    vector=vector,
                    person_id=f"person_{i}",
                    name=f"Test Person {i}",
                    message_count=i * 10,
                    expertise_topics=[f"topic_{j}" for j in range(i + 1)]
                )
                person_vectors.append(person_vector)
            
            # Convert to Qdrant format and insert
            all_points = []
            
            for msg_vec in message_vectors:
                all_points.append({
                    "id": msg_vec.id,
                    "vector": msg_vec.vector,
                    "payload": {
                        "type": "message",
                        "message_id": msg_vec.message_id,
                        "content": msg_vec.content,
                        "author_id": msg_vec.author_id,
                        "timestamp": int(msg_vec.timestamp.timestamp()),
                        "thread_id": msg_vec.thread_id
                    }
                })
            
            for person_vec in person_vectors:
                all_points.append({
                    "id": person_vec.id,
                    "vector": person_vec.vector,
                    "payload": {
                        "type": "person",
                        "person_id": person_vec.person_id,
                        "name": person_vec.name,
                        "message_count": person_vec.message_count,
                        "expertise_topics": person_vec.expertise_topics
                    }
                })
            
            # Insert all vectors
            client.upsert(collection_name=collection_name, points=all_points)
            time.sleep(0.5)
            
            # Verify insertion
            collection_info = client.get_collection(collection_name)
            assert collection_info.vectors_count == len(all_points)
            
            # Test filtered search by type
            query_vector = np.random.normal(0, 1, 384)
            query_vector = (query_vector / np.linalg.norm(query_vector)).tolist()
            
            # Search for messages only
            message_results = client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                query_filter=Filter(must=[
                    FieldCondition(key="type", match={"value": "message"})
                ]),
                limit=5
            )
            
            assert len(message_results) <= 5
            for result in message_results:
                assert result.payload["type"] == "message"
                assert "message_id" in result.payload
                assert "content" in result.payload
            
            # Search for persons only
            person_results = client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                query_filter=Filter(must=[
                    FieldCondition(key="type", match={"value": "person"})
                ]),
                limit=3
            )
            
            assert len(person_results) <= 3
            for result in person_results:
                assert result.payload["type"] == "person"
                assert "person_id" in result.payload
                assert "name" in result.payload
            
        finally:
            try:
                client.delete_collection(collection_name)
            except Exception:
                pass
    
    def test_real_memory_management_large_datasets(self, container_manager: ContainerManager):
        """Test memory management and performance with large vector datasets."""
        client = container_manager.get_qdrant_client()
        collection_name = "test_memory_management"
        
        try:
            client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=768, distance=Distance.COSINE)
            )
            
            # Test with progressively larger datasets
            dataset_sizes = [100, 500, 1000]
            memory_performance_results = {}
            
            for dataset_size in dataset_sizes:
                # Generate large vectors
                large_vectors = []
                chunk_size = 50  # Process in smaller chunks
                
                total_insertion_time = 0
                
                for chunk_start in range(0, dataset_size, chunk_size):
                    chunk_end = min(chunk_start + chunk_size, dataset_size)
                    chunk_vectors = []
                    
                    for i in range(chunk_start, chunk_end):
                        # Large vector with substantial payload
                        vector = np.random.normal(0, 1, 768).tolist()
                        norm = np.linalg.norm(vector)
                        vector = (np.array(vector) / norm).tolist()
                        
                        # Create large payload to test memory handling
                        large_text_content = "Large content " * 100  # Substantial text
                        
                        chunk_vectors.append({
                            "id": f"large_{dataset_size}_{i}",
                            "vector": vector,
                            "payload": {
                                "dataset_size": dataset_size,
                                "index": i,
                                "large_content": large_text_content,
                                "metadata": {
                                    "chunk": chunk_start // chunk_size,
                                    "timestamp": int(datetime.now().timestamp()),
                                    "additional_data": [f"item_{j}" for j in range(20)]
                                }
                            }
                        })
                    
                    # Insert chunk and measure time
                    start_time = time.time()
                    client.upsert(collection_name=collection_name, points=chunk_vectors)
                    chunk_time = time.time() - start_time
                    total_insertion_time += chunk_time
                    
                    # Brief pause to prevent overwhelming the system
                    time.sleep(0.1)
                
                # Wait for complete indexing
                time.sleep(1.0)
                
                # Test search performance with large dataset
                query_vector = np.random.normal(0, 1, 768)
                query_vector = (query_vector / np.linalg.norm(query_vector)).tolist()
                
                search_start = time.time()
                search_results = client.search(
                    collection_name=collection_name,
                    query_vector=query_vector,
                    query_filter=Filter(must=[
                        FieldCondition(key="dataset_size", match={"value": dataset_size})
                    ]),
                    limit=10
                )
                search_time = time.time() - search_start
                
                memory_performance_results[dataset_size] = {
                    "insertion_time": total_insertion_time,
                    "search_time": search_time,
                    "insertion_rate": dataset_size / total_insertion_time,
                    "vectors_found": len(search_results)
                }
                
                # Verify collection size
                collection_info = client.get_collection(collection_name)
                expected_total = sum(dataset_sizes[:dataset_sizes.index(dataset_size) + 1])
                assert collection_info.vectors_count >= dataset_size
            
            # Performance assertions for memory management
            for size, results in memory_performance_results.items():
                # Search performance should remain reasonable even with large datasets
                assert results["search_time"] < 2.0, f"Search too slow for dataset size {size}"
                
                # Insertion rate should be reasonable
                assert results["insertion_rate"] > 10, f"Insertion rate too slow for dataset size {size}"
                
                # Should find vectors in search
                assert results["vectors_found"] > 0, f"No vectors found for dataset size {size}"
            
        finally:
            try:
                client.delete_collection(collection_name)
            except Exception:
                pass