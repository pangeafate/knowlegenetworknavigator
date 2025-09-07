"""
Integration tests for Qdrant storage pipeline.

Tests the Qdrant vector database storage component of the data pipeline, focusing on:
- Text embeddings generation and Qdrant storage
- Vector similarity search operations
- Collection management and indexing
- Qdrant-specific performance characteristics

This module tests the Qdrant vector storage stage in isolation.
"""
import time
from typing import List

import pytest
from qdrant_client.models import Distance, VectorParams

from src.application.services.telegram_parsing_service import TelegramParsingService
from test.fixtures.pipeline_fixtures import sample_telegram_html, pipeline_test_data, container_manager
from test.utils.pipeline_helpers import PipelineTestHelpers


@pytest.mark.integration  
class TestQdrantStoragePipeline:
    """Test Qdrant vector database storage stage of the data pipeline."""
    
    def test_real_embedding_generation_and_qdrant_storage(self, container_manager, sample_telegram_html):
        """Test real embedding generation and Qdrant vector storage."""
        # Arrange
        qdrant_client = container_manager.get_qdrant_client()
        parsing_service = TelegramParsingService()
        helpers = PipelineTestHelpers()
        collection_name = "test_pipeline_embeddings"
        
        # Create collection
        qdrant_client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=768, distance=Distance.COSINE)
        )
        
        # Parse HTML to get messages
        parsing_result = parsing_service.parse_html_file(sample_telegram_html)
        
        # Act - Generate embeddings for messages (simulate LaBSE)
        start_time = time.time()
        
        message_vectors = []
        for message in parsing_result.messages:
            # Generate semantic embedding using helpers
            embedding = helpers.generate_semantic_embedding(message.content)
            
            message_vectors.append({
                "id": message.id,
                "vector": embedding,
                "payload": {
                    "content": message.content[:500],  # First 500 chars
                    "author": message.author,
                    "timestamp": int(message.timestamp.timestamp()),
                    "content_type": "message",
                    "word_count": len(message.content.split()),
                    "has_technical_terms": helpers.has_technical_terms(message.content)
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
        ml_query_embedding = helpers.generate_semantic_embedding("machine learning classification algorithms")
        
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
            query_vector=helpers.generate_semantic_embedding("python programming expertise"),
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
    
    def test_qdrant_similarity_search_quality(self, container_manager, sample_telegram_html):
        """Test the quality and relevance of Qdrant similarity search."""
        # Arrange
        qdrant_client = container_manager.get_qdrant_client()
        parsing_service = TelegramParsingService()
        helpers = PipelineTestHelpers()
        collection_name = "test_similarity_search"
        
        # Create collection
        qdrant_client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=768, distance=Distance.COSINE)
        )
        
        parsing_result = parsing_service.parse_html_file(sample_telegram_html)
        
        # Store message vectors with enhanced metadata
        message_vectors = []
        for message in parsing_result.messages:
            embedding = helpers.generate_semantic_embedding(message.content)
            keywords = helpers.extract_keywords(message.content)
            technical_score = helpers.calculate_technical_score(message.content)
            
            message_vectors.append({
                "id": message.id,
                "vector": embedding,
                "payload": {
                    "content": message.content[:300],
                    "author": message.author,
                    "timestamp": int(message.timestamp.timestamp()),
                    "keywords": keywords,
                    "technical_score": technical_score,
                    "expertise_level": "expert" if technical_score > 0.5 else "beginner"
                }
            })
        
        qdrant_client.upsert(collection_name=collection_name, points=message_vectors)
        time.sleep(1)  # Wait for indexing
        
        # Act & Assert - Test various search scenarios
        
        # Search for specific technical concepts
        ml_search = qdrant_client.search(
            collection_name=collection_name,
            query_vector=helpers.generate_semantic_embedding("machine learning scikit-learn algorithms"),
            limit=5
        )
        
        # Verify ML search results
        assert len(ml_search) >= 3
        ml_content = " ".join([result.payload["content"] for result in ml_search])
        assert "machine learning" in ml_content.lower() or "scikit-learn" in ml_content.lower()
        
        # Search for expert-level content
        expert_search = qdrant_client.search(
            collection_name=collection_name,
            query_vector=helpers.generate_semantic_embedding("advanced algorithms technical implementation"),
            query_filter={
                "must": [
                    {"key": "expertise_level", "match": {"value": "expert"}}
                ]
            },
            limit=3
        )
        
        # Verify expert search results
        assert len(expert_search) >= 1
        for result in expert_search:
            assert result.payload["technical_score"] > 0.5
            assert result.payload["expertise_level"] == "expert"
        
        # Search with keyword filtering
        python_search = qdrant_client.search(
            collection_name=collection_name,
            query_vector=helpers.generate_semantic_embedding("python programming"),
            query_filter={
                "should": [
                    {"key": "keywords", "match": {"any": ["python", "scikit-learn", "algorithm"]}}
                ]
            },
            limit=5
        )
        
        # Verify Python-related results
        assert len(python_search) >= 2
        
        # Test temporal filtering
        recent_search = qdrant_client.search(
            collection_name=collection_name,
            query_vector=helpers.generate_semantic_embedding("data science discussion"),
            query_filter={
                "must": [
                    {"key": "timestamp", "range": {"gte": 1701410000}}  # Dec 1, 2023 onwards
                ]
            },
            limit=10
        )
        
        # All messages should match temporal filter
        assert len(recent_search) == 6  # All messages are from Dec 1, 2023
        
        # Clean up
        sample_telegram_html.unlink()
    
    def test_qdrant_collection_management(self, container_manager):
        """Test Qdrant collection creation and management operations."""
        # Arrange
        qdrant_client = container_manager.get_qdrant_client()
        helpers = PipelineTestHelpers()
        collection_name = "test_collection_mgmt"
        
        # Act - Create collection with specific configuration
        qdrant_client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=768, distance=Distance.COSINE)
        )
        
        # Verify collection exists
        collection_info = qdrant_client.get_collection(collection_name)
        assert collection_info is not None
        assert collection_info.vectors_count == 0
        
        # Add test vectors
        test_vectors = []
        test_texts = [
            "Machine learning is transforming technology",
            "Python is great for data science", 
            "Neural networks require lots of data",
            "Random forests are ensemble methods"
        ]
        
        for i, text in enumerate(test_texts):
            embedding = helpers.generate_semantic_embedding(text)
            test_vectors.append({
                "id": f"test_{i}",
                "vector": embedding,
                "payload": {
                    "text": text,
                    "category": "technical" if helpers.has_technical_terms(text) else "general"
                }
            })
        
        # Act - Upsert vectors
        qdrant_client.upsert(collection_name=collection_name, points=test_vectors)
        time.sleep(1)  # Wait for indexing
        
        # Assert - Verify collection state
        updated_info = qdrant_client.get_collection(collection_name)
        assert updated_info.vectors_count == 4
        
        # Test search functionality
        search_results = qdrant_client.search(
            collection_name=collection_name,
            query_vector=helpers.generate_semantic_embedding("machine learning algorithms"),
            limit=2
        )
        
        assert len(search_results) == 2
        
        # Verify search relevance
        top_result = search_results[0]
        assert "machine learning" in top_result.payload["text"].lower() or \
               "random forest" in top_result.payload["text"].lower()
        
        # Test filtered search
        technical_results = qdrant_client.search(
            collection_name=collection_name,
            query_vector=helpers.generate_semantic_embedding("technical content"),
            query_filter={
                "must": [
                    {"key": "category", "match": {"value": "technical"}}
                ]
            },
            limit=5
        )
        
        assert len(technical_results) >= 2
        for result in technical_results:
            assert result.payload["category"] == "technical"