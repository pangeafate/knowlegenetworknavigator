"""
Embedding generation and Qdrant storage integration tests for real data pipeline.

Tests the generation of semantic embeddings and vector storage in Qdrant,
validating embedding quality, search functionality, and performance.
Focuses on the text-to-vector transformation and retrieval layer.

GL-RDD Compliance: < 200 lines, single responsibility (embedding operations).
"""
import time

import pytest
from qdrant_client.models import Distance, VectorParams

# # from test.utils.containers import ContainerManager  # Docker removed  # Docker removed
from src.application.services.telegram_parsing_service import TelegramParsingService
from .html_fixtures import TelegramHTMLFixtures
from .semantic_utils import SemanticAnalysisUtils


@pytest.mark.integration
class TestRealDataEmbedding(TelegramHTMLFixtures):
    """Test real embedding generation and Qdrant vector storage."""
    
    def test_real_embedding_generation_and_qdrant_storage(self, container_manager: ContainerManager, sample_telegram_html):
        """Test real embedding generation and Qdrant vector storage."""
        # Arrange
        qdrant_client = container_manager.get_qdrant_client()
        parsing_service = TelegramParsingService()
        collection_name = "test_pipeline_embeddings"
        
        # Create collection
        qdrant_client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=384, distance=Distance.COSINE)  # LaBSE-like
        )
        
        # Parse HTML to get messages
        parsing_result = parsing_service.parse_html_file(sample_telegram_html)
        
        # Act - Generate embeddings for messages (simulate LaBSE)
        start_time = time.time()
        
        message_vectors = []
        for message in parsing_result.messages:
            # Simulate realistic embedding generation
            # In real implementation, this would use LaBSEEncoder
            embedding = SemanticAnalysisUtils.generate_semantic_embedding(message.content)
            
            message_vectors.append({
                "id": message.id,
                "vector": embedding,
                "payload": {
                    "content": message.content[:500],  # First 500 chars
                    "author": message.author,
                    "timestamp": int(message.timestamp.timestamp()),
                    "content_type": "message",
                    "word_count": len(message.content.split()),
                    "has_technical_terms": SemanticAnalysisUtils.has_technical_terms(message.content)
                }
            })
        
        embedding_time = time.time() - start_time
        
        # Store vectors in Qdrant
        storage_start = time.time()
        
        qdrant_client.upsert(
            collection_name=collection_name,
            points=message_vectors
        )
        
        storage_time = time.time() - storage_start
        time.sleep(1)  # Wait for indexing
        
        # Assert - Test vector operations
        
        # Verify all vectors were stored
        collection_info = qdrant_client.get_collection(collection_name)
        assert collection_info.vectors_count == 6
        
        # Test semantic search - find ML-related content
        ml_query_embedding = SemanticAnalysisUtils.generate_semantic_embedding("machine learning classification algorithms")
        
        search_results = qdrant_client.search(
            collection_name=collection_name,
            query_vector=ml_query_embedding,
            limit=3
        )
        
        # Should find ML-related messages with high similarity
        assert len(search_results) >= 1
        
        # Verify that ML-related messages rank high
        top_result = search_results[0]
        assert any(term in top_result.payload["content"].lower() 
                  for term in ["machine learning", "scikit-learn", "classification", "randomforest"])
        
        # Test expertise-based search
        expertise_results = qdrant_client.search(
            collection_name=collection_name,
            query_vector=SemanticAnalysisUtils.generate_semantic_embedding("python programming expertise"),
            query_filter={
                "must": [
                    {"key": "has_technical_terms", "match": {"value": True}}
                ]
            },
            limit=5
        )
        
        # Should find messages with technical content
        assert len(expertise_results) >= 2
        
        # Test performance characteristics
        assert embedding_time < 2.0  # Should generate 6 embeddings in under 2 seconds
        assert storage_time < 1.0    # Should store 6 vectors in under 1 second
        
        # Clean up
        sample_telegram_html.unlink()

    def test_embedding_quality_validation(self, container_manager: ContainerManager, sample_telegram_html):
        """Test the quality and consistency of generated embeddings."""
        # Arrange
        qdrant_client = container_manager.get_qdrant_client()
        parsing_service = TelegramParsingService()
        collection_name = "test_embedding_quality"
        
        qdrant_client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=384, distance=Distance.COSINE)
        )
        
        parsing_result = parsing_service.parse_html_file(sample_telegram_html)
        
        # Act - Generate multiple embeddings for same content
        test_message = parsing_result.messages[0]
        embeddings = []
        
        for _ in range(3):
            embedding = SemanticAnalysisUtils.generate_semantic_embedding(test_message.content)
            embeddings.append(embedding)
        
        # Assert - Embeddings should be consistent
        assert len(embeddings[0]) == 384  # Correct dimensionality
        assert all(len(emb) == 384 for emb in embeddings)  # All same size
        
        # Embeddings should be deterministic (same input -> same output)
        for i in range(1, len(embeddings)):
            assert embeddings[0] == embeddings[i], "Embeddings should be deterministic"
        
        # Values should be in reasonable range
        for embedding in embeddings:
            assert all(-1.0 <= val <= 1.0 for val in embedding), "Embedding values should be normalized"
        
        # Clean up
        sample_telegram_html.unlink()

    def test_vector_search_precision(self, container_manager: ContainerManager, sample_telegram_html):
        """Test the precision of vector search operations."""
        # Arrange
        qdrant_client = container_manager.get_qdrant_client()
        parsing_service = TelegramParsingService()
        collection_name = "test_search_precision"
        
        qdrant_client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=384, distance=Distance.COSINE)
        )
        
        parsing_result = parsing_service.parse_html_file(sample_telegram_html)
        
        # Store all message vectors
        message_vectors = []
        for message in parsing_result.messages:
            embedding = SemanticAnalysisUtils.generate_semantic_embedding(message.content)
            message_vectors.append({
                "id": message.id,
                "vector": embedding,
                "payload": {"content": message.content, "author": message.author}
            })
        
        qdrant_client.upsert(collection_name=collection_name, points=message_vectors)
        time.sleep(1)
        
        # Act - Test different search queries
        
        # Search for technical content
        technical_query = SemanticAnalysisUtils.generate_semantic_embedding("RandomForestClassifier XGBoost algorithms")
        technical_results = qdrant_client.search(
            collection_name=collection_name,
            query_vector=technical_query,
            limit=2
        )
        
        # Search for beginner questions
        question_query = SemanticAnalysisUtils.generate_semantic_embedding("help experience with scikit-learn")
        question_results = qdrant_client.search(
            collection_name=collection_name,
            query_vector=question_query,
            limit=2
        )
        
        # Assert - Search should return relevant results
        assert len(technical_results) >= 1
        assert len(question_results) >= 1
        
        # Technical search should find expert responses
        technical_content = [r.payload["content"].lower() for r in technical_results]
        assert any("randomforestclassifier" in content or "xgboost" in content 
                  for content in technical_content)
        
        # Question search should find question messages
        question_content = [r.payload["content"].lower() for r in question_results]
        assert any("?" in r.payload["content"] for r in question_results)
        
        # Clean up
        sample_telegram_html.unlink()