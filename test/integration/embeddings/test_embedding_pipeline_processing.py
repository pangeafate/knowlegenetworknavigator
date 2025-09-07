"""
Integration tests for embedding pipeline data processing.

Tests message embedding generation and person profile building functionality
of the SP_003 embedding pipeline. Split from the original monolithic test file
to comply with GL-RDD 150-line limit.
"""

import pytest
import logging
import time

# Fixtures are imported from conftest.py automatically

logger = logging.getLogger(__name__)


class TestEmbeddingPipelineProcessing:
    """Test embedding pipeline data processing functionality."""

    @pytest.mark.parametrize("test_type,message_count,expected_checks", [
        (
            "message_generation",
            10,
            {
                "check_embeddings": True,
                "check_performance": True,
                "vector_dim": 768
            }
        ),
        (
            "profile_building",
            20,
            {
                "check_profiles": True,
                "check_aggregation": True,
                "vector_dim": 768
            }
        )
    ])
    def test_message_processing_and_profile_building(self, test_type, message_count, expected_checks, embedding_pipeline_components, parsed_sample_data):
        """Test message embedding generation and person profile building."""
        components = embedding_pipeline_components
        data = parsed_sample_data
        
        test_messages = data['messages'][:message_count]
        start_time = time.time()
        
        if test_type == "message_generation":
            message_embeddings = components['message_embedder'].embed_batch(test_messages)
            generation_time = time.time() - start_time
            
            assert len(message_embeddings) == len(test_messages)
            
            if expected_checks["check_embeddings"]:
                for embedding in message_embeddings:
                    assert len(embedding.vector) == expected_checks["vector_dim"]
                    assert embedding.message_id is not None
                    assert embedding.preprocessed_text is not None
                    assert embedding.original_text is not None
            
            if expected_checks["check_performance"]:
                messages_per_second = len(test_messages) / generation_time
                logger.info(f"Generated {len(message_embeddings)} embeddings in {generation_time:.2f}s")
                logger.info(f"Processing speed: {messages_per_second:.1f} messages/second")
        
        elif test_type == "profile_building":
            # Generate message embeddings first
            message_embeddings = components['message_embedder'].embed_batch(test_messages)
            
            # Build person profiles
            person_profiles = components['embedding_service'].process_person_profiles(
                data['persons'], message_embeddings
            )
            profile_time = time.time() - start_time
            
            assert len(person_profiles) > 0, "Should generate at least one profile"
            
            if expected_checks["check_profiles"]:
                for profile in person_profiles:
                    assert hasattr(profile, 'person_id')
                    assert hasattr(profile, 'aggregated_embedding')
                    assert len(profile.aggregated_embedding) == expected_checks["vector_dim"]
                    assert hasattr(profile, 'embedding_count')
                    assert profile.embedding_count > 0
            
            if expected_checks["check_aggregation"]:
                logger.info(f"Built {len(person_profiles)} profiles in {profile_time:.2f}s")
                logger.info(f"Average embeddings per profile: {sum(p.embedding_count for p in person_profiles) / len(person_profiles):.1f}")

    def test_processing_optimization_and_consistency(self, embedding_pipeline_components, parsed_sample_data):
        """Test batch processing efficiency and embedding consistency."""
        components = embedding_pipeline_components
        data = parsed_sample_data
        
        # Test batch processing efficiency
        test_messages_batch = data['messages'][:15]
        
        # Time batch processing
        start_time = time.time()
        batch_embeddings = components['message_embedder'].embed_batch(test_messages_batch)
        batch_time = time.time() - start_time
        
        # Time individual processing
        start_time = time.time()
        individual_embeddings = []
        for msg in test_messages_batch:
            embeddings = components['message_embedder'].embed_batch([msg])
            individual_embeddings.extend(embeddings)
        individual_time = time.time() - start_time
        
        # Batch should be faster than individual
        assert batch_time < individual_time, f"Batch processing ({batch_time:.2f}s) should be faster than individual ({individual_time:.2f}s)"
        
        # Results should be equivalent
        assert len(batch_embeddings) == len(individual_embeddings)
        
        # Validate embeddings match
        batch_ids = {emb.message_id for emb in batch_embeddings}
        individual_ids = {emb.message_id for emb in individual_embeddings}
        assert batch_ids == individual_ids, "Batch and individual processing should produce same message IDs"
        
        efficiency_factor = individual_time / batch_time
        logger.info(f"Batch processing efficiency: {efficiency_factor:.1f}x faster")
        
        # Test embedding consistency
        test_messages_consistency = data['messages'][:5]
        
        # Generate embeddings multiple times
        runs = []
        for i in range(3):
            embeddings = components['message_embedder'].embed_batch(test_messages_consistency)
            runs.append(embeddings)
        
        # All runs should produce same number of embeddings
        assert len(runs[0]) == len(runs[1]) == len(runs[2])
        
        # Check that embeddings for same messages are identical across runs
        for i in range(len(runs[0])):
            emb1, emb2, emb3 = runs[0][i], runs[1][i], runs[2][i]
            
            # Same message ID and preprocessing
            assert emb1.message_id == emb2.message_id == emb3.message_id
            assert emb1.preprocessed_text == emb2.preprocessed_text == emb3.preprocessed_text
            
            # Vectors should be identical (LaBSE is deterministic)
            import numpy as np
            vec1, vec2, vec3 = np.array(emb1.vector), np.array(emb2.vector), np.array(emb3.vector)
            
            assert np.allclose(vec1, vec2, rtol=1e-10), f"Vectors not consistent for {emb1.message_id}"
            assert np.allclose(vec2, vec3, rtol=1e-10), f"Vectors not consistent for {emb1.message_id}"
        
        logger.info(f"Embedding consistency verified across 3 runs with {len(test_messages_consistency)} messages")


if __name__ == "__main__":
    """Run processing tests manually."""
    logging.basicConfig(level=logging.INFO)
    pytest.main([__file__, "-v", "-s"])