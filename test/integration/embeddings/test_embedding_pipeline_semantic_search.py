"""
Semantic search quality tests for the embedding pipeline.

Tests semantic search quality with known similar/dissimilar content
for the SP_003 embedding pipeline. Split from storage tests to comply 
with GL-RDD 150-line limit.
"""

import pytest
import logging

# Fixtures are imported from conftest.py automatically

logger = logging.getLogger(__name__)


class TestEmbeddingPipelineSemanticSearch:
    """Test embedding pipeline semantic search quality."""

    def test_semantic_search_quality(self, embedding_pipeline_components):
        """Test semantic search quality with known similar/dissimilar content."""
        components = embedding_pipeline_components
        test_collection = "test_semantic_quality"
        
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
            from src.infrastructure.databases.qdrant.vector_models import VectorRecord, VectorPayload
            
            # Create test content with known semantic relationships
            test_content = [
                "I love programming in Python",
                "Python is my favorite programming language", 
                "Coding with Python is enjoyable",
                "The weather is nice today",
                "It's a beautiful sunny day",
                "Machine learning is fascinating",
                "AI and ML are exciting fields",
                "Cats are wonderful pets",
                "Dogs make great companions"
            ]
            
            # Generate embeddings for test content
            test_vectors = []
            for i, content in enumerate(test_content):
                vector = components['encoder'].encode(content)
                payload = VectorPayload(
                    content_type="test_content",
                    source_id=f"content_{i}",
                    metadata={"text": content}
                )
                
                test_vectors.append(VectorRecord(
                    id=f"test_{i}",
                    vector=vector.tolist(),
                    payload=payload
                ))
            
            # Store vectors
            components['vector_repository'].upsert_batch_vectors(test_collection, test_vectors)
            
            # Test semantic similarity queries
            queries_and_expected = [
                ("Python programming language", ["test_0", "test_1", "test_2"]),
                ("sunny weather today", ["test_3", "test_4"]),
                ("artificial intelligence", ["test_5", "test_6"]),
                ("pet animals", ["test_7", "test_8"])
            ]
            
            for query, expected_similar in queries_and_expected:
                query_vector = components['encoder'].encode(query)
                results = components['vector_repository'].search_vectors(
                    collection_name=test_collection,
                    query_vector=query_vector.tolist(),
                    top_k=3
                )
                
                assert len(results) >= 2, f"Should find at least 2 results for '{query}'"
                
                # Check that top results are from expected similar content
                top_result_ids = [result.id for result in results[:2]]
                found_expected = any(expected_id in top_result_ids for expected_id in expected_similar)
                
                assert found_expected, f"Query '{query}' should find semantically similar content"
                
                logger.info(f"Query: '{query}' -> Top results: {top_result_ids}")
                for result in results[:2]:
                    logger.info(f"  Score: {result.score:.3f}, Text: {result.payload.get('text', '')}")
            
            logger.info("Semantic search quality test passed - found expected relationships")
            
        finally:
            # Cleanup  
            components['collection_manager'].delete_collection(test_collection)


if __name__ == "__main__":
    """Run semantic search tests manually."""
    logging.basicConfig(level=logging.INFO)
    pytest.main([__file__, "-v", "-s"])