"""
Test module for EmbeddingFactory following TDD principles.

This test module verifies that EmbeddingFactory can create realistic embedding
data with proper dimensions, relationships, and vector properties.
"""
import pytest
import numpy as np
from datetime import datetime, timezone
from typing import List

from test.factories.embedding_factory import EmbeddingFactory
from src.infrastructure.databases.qdrant.vector_models import (
    MessageVector, PersonVector, ThreadVector, VectorRecord, VectorPayload
)
from src.infrastructure.embeddings.storage.search_models import SearchResult


class TestEmbeddingFactory:
    """Test cases for EmbeddingFactory vector data generation."""
    
    def test_create_message_vector(self):
        """Test creating a single message vector with proper dimensions."""
        vector = EmbeddingFactory.create_message_vector()
        
        assert isinstance(vector, MessageVector)
        assert len(vector.message_id) > 0
        assert len(vector.author) > 0
        assert len(vector.content) > 0
        assert isinstance(vector.timestamp, datetime)
        assert len(vector.thread_id) > 0
        assert len(vector.vector_embedding) == 768  # LaBSE dimensions
        assert all(isinstance(x, (int, float)) for x in vector.vector_embedding)
        
        # Vector should be normalized or at least reasonable values
        vector_array = np.array(vector.vector_embedding)
        assert not np.isnan(vector_array).any()
        assert not np.isinf(vector_array).any()
    
    def test_create_person_vector(self):
        """Test creating a single person vector with proper attributes."""
        vector = EmbeddingFactory.create_person_vector()
        
        assert isinstance(vector, PersonVector)
        assert len(vector.person_id) > 0
        assert len(vector.name) > 0
        assert vector.message_count >= 0
        assert len(vector.expertise_areas) >= 0
        assert len(vector.vector_embedding) == 768
        assert all(isinstance(x, (int, float)) for x in vector.vector_embedding)
    
    def test_create_thread_vector(self):
        """Test creating a single thread vector with proper attributes."""
        vector = EmbeddingFactory.create_thread_vector()
        
        assert isinstance(vector, ThreadVector)
        assert len(vector.thread_id) > 0
        assert len(vector.participants) > 0
        assert vector.message_count > 0
        assert len(vector.topic_summary) > 0
        assert len(vector.vector_embedding) == 768
        assert all(isinstance(x, (int, float)) for x in vector.vector_embedding)
    
    def test_create_search_result(self):
        """Test creating search results with realistic scores."""
        result = EmbeddingFactory.create_search_result()
        
        assert isinstance(result, SearchResult)
        assert len(result.id) > 0
        assert 0.0 <= result.score <= 1.0
        assert isinstance(result.payload, dict)
        assert len(result.payload) > 0
    
    def test_create_normalized_vector(self):
        """Test creating normalized vectors."""
        vector = EmbeddingFactory.create_normalized_vector(dimensions=768)
        
        assert len(vector) == 768
        assert all(isinstance(x, (int, float)) for x in vector)
        
        # Check if vector is normalized (magnitude ~= 1.0)
        magnitude = np.linalg.norm(vector)
        assert 0.95 <= magnitude <= 1.05  # Allow small tolerance
    
    def test_create_similar_vectors(self):
        """Test creating vectors with controlled similarity."""
        base_vector = EmbeddingFactory.create_normalized_vector(768)
        similar_vectors = EmbeddingFactory.create_similar_vectors(
            base_vector=base_vector,
            count=3,
            similarity_range=(0.8, 0.95)
        )
        
        assert len(similar_vectors) == 3
        for vector in similar_vectors:
            assert len(vector) == 768
            # Calculate cosine similarity with base vector
            similarity = np.dot(base_vector, vector)
            assert 0.8 <= similarity <= 0.95
    
    def test_create_batch_message_vectors(self):
        """Test creating multiple message vectors with variety."""
        batch = EmbeddingFactory.create_batch_message_vectors(count=10)
        
        assert len(batch) == 10
        assert all(isinstance(v, MessageVector) for v in batch)
        
        # Check uniqueness
        message_ids = [v.message_id for v in batch]
        assert len(set(message_ids)) == 10
        
        # Check variety in authors
        authors = [v.author for v in batch]
        assert len(set(authors)) >= 3  # Should have at least 3 different authors
    
    def test_create_conversation_embeddings(self):
        """Test creating embeddings for a conversation thread."""
        conversation = EmbeddingFactory.create_conversation_embeddings(
            thread_id="test_thread_123",
            message_count=15
        )
        
        assert len(conversation) == 15
        assert all(v.thread_id == "test_thread_123" for v in conversation)
        
        # Messages should have increasing timestamps
        timestamps = [v.timestamp for v in conversation]
        assert timestamps == sorted(timestamps)
        
        # Should have semantic coherence (similar vectors)
        vectors = [v.vector_embedding for v in conversation]
        # Calculate average pairwise similarity
        similarities = []
        for i in range(len(vectors)):
            for j in range(i+1, len(vectors)):
                sim = np.dot(vectors[i], vectors[j])
                similarities.append(sim)
        
        avg_similarity = np.mean(similarities)
        assert avg_similarity > 0.3  # Conversation should have some coherence
    
    def test_create_expertise_embeddings(self):
        """Test creating person vectors with expertise-based embeddings."""
        experts = EmbeddingFactory.create_expertise_embeddings(
            expertise_area="machine_learning",
            count=5
        )
        
        assert len(experts) == 5
        assert all(isinstance(v, PersonVector) for v in experts)
        
        # Check that expertise areas are related
        for expert in experts:
            expertise_text = " ".join(expert.expertise_areas).lower()
            ml_terms = ["machine", "learning", "ml", "ai", "data", "neural", "model"]
            assert any(term in expertise_text for term in ml_terms)
    
    def test_create_search_results_ranking(self):
        """Test creating ranked search results."""
        results = EmbeddingFactory.create_search_results_ranking(
            query_embedding=[0.1] * 768,
            count=10
        )
        
        assert len(results) == 10
        assert all(isinstance(r, SearchResult) for r in results)
        
        # Results should be ranked by score (descending)
        scores = [r.score for r in results]
        assert scores == sorted(scores, reverse=True)
        
        # Scores should be realistic
        assert all(0.0 <= score <= 1.0 for score in scores)
        assert scores[0] > 0.7  # Best result should be quite good
    
    def test_create_embeddings_with_noise(self):
        """Test creating embeddings with controlled noise levels."""
        clean_vector = EmbeddingFactory.create_normalized_vector(768)
        noisy_vectors = EmbeddingFactory.create_embeddings_with_noise(
            base_vector=clean_vector,
            count=5,
            noise_level=0.1
        )
        
        assert len(noisy_vectors) == 5
        for noisy_vector in noisy_vectors:
            assert len(noisy_vector) == 768
            # Should be similar to original but with some differences
            similarity = np.dot(clean_vector, noisy_vector)
            assert 0.8 <= similarity <= 0.99  # Similar but not identical


class TestEmbeddingFactoryVectorOperations:
    """Test vector operations and mathematical properties."""
    
    def test_create_clustered_vectors(self):
        """Test creating vectors that form clusters."""
        clusters = EmbeddingFactory.create_vector_clusters(
            cluster_count=3,
            vectors_per_cluster=5,
            dimensions=768
        )
        
        assert len(clusters) == 3
        assert all(len(cluster) == 5 for cluster in clusters)
        
        # Within cluster similarity should be higher than between cluster
        for cluster in clusters:
            vectors = [v for v in cluster]
            # Calculate intra-cluster similarity
            intra_similarities = []
            for i in range(len(vectors)):
                for j in range(i+1, len(vectors)):
                    sim = np.dot(vectors[i], vectors[j])
                    intra_similarities.append(sim)
            
            avg_intra_similarity = np.mean(intra_similarities)
            assert avg_intra_similarity > 0.6  # High intra-cluster similarity
    
    def test_create_semantic_progression(self):
        """Test creating vectors that show semantic progression."""
        progression = EmbeddingFactory.create_semantic_progression(
            start_concept="beginner",
            end_concept="expert", 
            steps=10
        )
        
        assert len(progression) == 10
        assert all(len(v) == 768 for v in progression)
        
        # Adjacent vectors should be more similar than distant ones
        adjacent_similarities = []
        distant_similarities = []
        
        for i in range(len(progression) - 1):
            # Adjacent similarity
            adj_sim = np.dot(progression[i], progression[i+1])
            adjacent_similarities.append(adj_sim)
            
            # Distant similarity (if possible)
            if i + 5 < len(progression):
                dist_sim = np.dot(progression[i], progression[i+5])
                distant_similarities.append(dist_sim)
        
        avg_adjacent = np.mean(adjacent_similarities)
        if distant_similarities:  # Only compare if we have distant similarities
            avg_distant = np.mean(distant_similarities)
            assert avg_adjacent > avg_distant
    
    def test_create_multilingual_embeddings(self):
        """Test creating embeddings for multilingual content."""
        multilingual = EmbeddingFactory.create_multilingual_embeddings(
            languages=["en", "es", "fr"],
            concepts=["greeting", "question", "thanks"],
            vectors_per_combination=2
        )
        
        # Should have 3 languages * 3 concepts * 2 vectors = 18 total
        assert len(multilingual) == 18
        assert all(isinstance(v, MessageVector) for v in multilingual)
        
        # Group by concept and check cross-language similarity
        greeting_vectors = [v for v in multilingual if "hello" in v.content.lower() or "hola" in v.content.lower() or "bonjour" in v.content.lower()]
        
        if len(greeting_vectors) >= 2:
            # Cross-language greeting vectors should be similar
            similarities = []
            for i in range(len(greeting_vectors)):
                for j in range(i+1, len(greeting_vectors)):
                    sim = np.dot(greeting_vectors[i].vector_embedding, greeting_vectors[j].vector_embedding)
                    similarities.append(sim)
            
            avg_greeting_similarity = np.mean(similarities)
            assert avg_greeting_similarity > 0.4  # Cross-language concepts should be similar


class TestEmbeddingFactoryRealistic:
    """Test realistic embedding patterns and distributions."""
    
    def test_create_realistic_distribution(self):
        """Test that embeddings follow realistic distributions."""
        vectors = EmbeddingFactory.create_realistic_embedding_batch(count=100)
        
        assert len(vectors) == 100
        assert all(len(v) == 768 for v in vectors)
        
        # Check distribution properties
        all_values = [val for vector in vectors for val in vector]
        mean_val = np.mean(all_values)
        std_val = np.std(all_values)
        
        # Should be roughly centered around 0 with reasonable variance
        assert -0.2 <= mean_val <= 0.2
        assert 0.1 <= std_val <= 1.0
    
    def test_create_domain_specific_embeddings(self):
        """Test creating embeddings for specific domains."""
        tech_vectors = EmbeddingFactory.create_domain_embeddings(
            domain="technology",
            count=20
        )
        
        bio_vectors = EmbeddingFactory.create_domain_embeddings(
            domain="biology",
            count=20
        )
        
        # Calculate intra-domain vs inter-domain similarities
        tech_similarities = []
        bio_similarities = []
        cross_similarities = []
        
        # Intra-domain similarities
        for i in range(len(tech_vectors)):
            for j in range(i+1, min(i+5, len(tech_vectors))):  # Sample to avoid too many comparisons
                sim = np.dot(tech_vectors[i], tech_vectors[j])
                tech_similarities.append(sim)
        
        # Cross-domain similarities
        for i in range(0, min(10, len(tech_vectors))):  # Sample
            for j in range(0, min(10, len(bio_vectors))):
                sim = np.dot(tech_vectors[i], bio_vectors[j])
                cross_similarities.append(sim)
        
        avg_tech_intra = np.mean(tech_similarities)
        avg_cross = np.mean(cross_similarities)
        
        # Intra-domain should be more similar than cross-domain
        assert avg_tech_intra > avg_cross
    
    def test_create_temporal_embeddings(self):
        """Test creating embeddings that reflect temporal patterns."""
        temporal_vectors = EmbeddingFactory.create_temporal_embeddings(
            time_span_days=30,
            vectors_per_day=10
        )
        
        assert len(temporal_vectors) == 300  # 30 days * 10 vectors per day
        
        # Group by day and check that same-day vectors are more similar
        day_groups = {}
        for vector in temporal_vectors:
            day = vector.timestamp.date()
            if day not in day_groups:
                day_groups[day] = []
            day_groups[day].append(vector.vector_embedding)
        
        # Check a few days have multiple vectors
        days_with_multiple = [day for day, vectors in day_groups.items() if len(vectors) > 1]
        assert len(days_with_multiple) > 20
        
        # Same day vectors should be more similar
        same_day_similarities = []
        for day, vectors in day_groups.items():
            if len(vectors) >= 2:
                for i in range(min(3, len(vectors))):
                    for j in range(i+1, min(i+4, len(vectors))):
                        sim = np.dot(vectors[i], vectors[j])
                        same_day_similarities.append(sim)
        
        avg_same_day_similarity = np.mean(same_day_similarities)
        assert avg_same_day_similarity > 0.3