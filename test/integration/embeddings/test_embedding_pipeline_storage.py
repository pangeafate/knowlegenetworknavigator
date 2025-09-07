"""
Integration tests for embedding pipeline storage and retrieval.

Tests vector storage and retrieval functionality in Qdrant for the SP_003
embedding pipeline. Split from the original monolithic test file to comply 
with GL-RDD 150-line limit.
"""

import pytest
import logging
import time

# Fixtures are imported from conftest.py automatically

logger = logging.getLogger(__name__)


class TestEmbeddingPipelineStorage:
    """Test embedding pipeline storage and retrieval functionality."""

    def test_vector_storage_and_retrieval(self, embedding_pipeline_components, test_vector_records):
        """Test vector storage and retrieval in Qdrant."""
        components = embedding_pipeline_components
        test_collection = "test_vector_storage"
        
        # Setup collection
        if components['collection_manager'].collection_exists(test_collection):
            components['collection_manager'].delete_collection(test_collection)
        
        from src.infrastructure.databases.qdrant.collection_manager import CollectionSchema
        schema = CollectionSchema(
            name=test_collection,
            vector_size=768,
            distance="Cosine",
            payload_schema={"content_type": "str", "source_id": "str"}
        )
        components['collection_manager'].create_collection(schema)
        
        try:
            # Store vectors
            start_time = time.time()
            result = components['vector_repository'].upsert_batch_vectors(
                test_collection, test_vector_records
            )
            storage_time = time.time() - start_time
            
            assert result, "Should store vectors successfully"
            
            # Test retrieval
            retrieved = components['vector_repository'].get_vector_by_id(
                test_collection, "test_vector_0"
            )
            assert retrieved is not None
            assert retrieved.id == "test_vector_0"
            
            # Test search
            query_vector = [0.1] * 768
            search_results = components['vector_repository'].search_vectors(
                collection_name=test_collection,
                query_vector=query_vector,
                top_k=3
            )
            
            assert len(search_results) == 3
            assert all(result.score >= 0 for result in search_results)
            
            # Test count
            count = components['vector_repository'].count_vectors(test_collection)
            assert count == 5
            
            logger.info(f"Stored {len(test_vector_records)} vectors in {storage_time:.3f}s")
            logger.info(f"Search returned {len(search_results)} results")
            
        finally:
            # Cleanup
            components['collection_manager'].delete_collection(test_collection)

    def test_vector_batch_operations(self, embedding_pipeline_components):
        """Test batch vector operations for efficiency."""
        components = embedding_pipeline_components
        test_collection = "test_batch_ops"
        
        if components['collection_manager'].collection_exists(test_collection):
            components['collection_manager'].delete_collection(test_collection)
        
        from src.infrastructure.databases.qdrant.collection_manager import CollectionSchema
        from src.infrastructure.databases.qdrant.vector_models import VectorRecord, VectorPayload
        
        schema = CollectionSchema(
            name=test_collection,
            vector_size=768,
            distance="Cosine",
            payload_schema={"content_type": "str", "source_id": "str"}
        )
        components['collection_manager'].create_collection(schema)
        
        try:
            # Create batch of vectors
            batch_vectors = []
            for i in range(10):
                payload = VectorPayload(
                    content_type="batch_test",
                    source_id=f"batch_msg_{i}",
                    metadata={"batch_index": i}
                )
                
                vector = [0.1 * (i + 1)] * 768
                batch_vectors.append(VectorRecord(
                    id=f"batch_vector_{i}",
                    vector=vector,
                    payload=payload
                ))
            
            # Test batch upsert
            result = components['vector_repository'].upsert_batch_vectors(
                test_collection, batch_vectors
            )
            assert result, "Batch upsert should succeed"
            
            # Verify count
            count = components['vector_repository'].count_vectors(test_collection)
            assert count == 10, f"Expected 10 vectors, found {count}"
            
            logger.info(f"Successfully stored {len(batch_vectors)} vectors in batch")
            
        finally:
            components['collection_manager'].delete_collection(test_collection)


if __name__ == "__main__":
    """Run storage tests manually."""
    logging.basicConfig(level=logging.INFO)
    pytest.main([__file__, "-v", "-s"])