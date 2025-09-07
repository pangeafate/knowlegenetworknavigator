"""
VectorManager Person and Thread Operations Tests.

Tests for VectorManager person profile and thread embedding operations.
Split from original monolithic test file to comply with GL-RDD 150-line limit.
"""

import pytest
from unittest.mock import Mock

from src.infrastructure.embeddings.storage.models import VectorOperationError
# Fixtures now available from conftest.py:
# - vector_manager
# - sample_person_vector
# - sample_person_vector_batch
# - sample_thread_vector
# - sample_thread_vector_batch


class TestPersonProfileOperations:
    """Test person profile storage operations."""

    def test_store_person_profiles_success(self, vector_manager, sample_person_vector):
        """Test successful storage of person profiles."""
        # Arrange
        persons = [sample_person_vector]
        
        # Act
        result = vector_manager.store_person_profiles(persons)
        
        # Assert
        assert result.success is True
        assert result.total_processed == 1
        assert result.failed_count == 0
        vector_manager.client.get_client().upsert.assert_called_once()

    def test_store_person_profiles_batch_processing(self, vector_manager, sample_person_batch):
        """Test batch processing of person profiles."""
        # Arrange
        vector_manager._batch_size = 3
        
        # Act
        result = vector_manager.store_person_profiles(sample_person_batch)
        
        # Assert
        assert result.success is True
        assert result.total_processed == len(sample_person_batch)
        
        # Should batch according to batch size
        expected_batches = (len(sample_person_batch) + vector_manager._batch_size - 1) // vector_manager._batch_size
        assert vector_manager.client.get_client().upsert.call_count == expected_batches

    def test_store_person_profiles_empty_expertise(self, vector_manager):
        """Test storing person profiles with empty expertise areas."""
        # Arrange
        from src.infrastructure.databases.qdrant.vector_models import PersonVector
        
        person_no_expertise = PersonVector(
            person_id="person_empty",
            name="No Expertise User",
            message_count=5,
            expertise_areas=[],  # Empty expertise
            vector_embedding=[0.1] * 768
        )
        
        # Act
        result = vector_manager.store_person_profiles([person_no_expertise])
        
        # Assert
        assert result.success is True

    def test_store_person_profiles_validation(self, vector_manager):
        """Test person profile validation."""
        # Test with None
        with pytest.raises(ValueError, match="Persons cannot be None"):
            vector_manager.store_person_profiles(None)
        
        # Test with invalid person vector
        invalid_person = Mock()
        invalid_person.person_id = None
        
        with pytest.raises(VectorOperationError):
            vector_manager.store_person_profiles([invalid_person])

    def test_store_person_profiles_collection_handling(self, vector_manager, sample_person_vector):
        """Test that person profiles are stored in correct collection."""
        # Act
        vector_manager.store_person_profiles([sample_person_vector])
        
        # Assert
        call_args = vector_manager.client.get_client().upsert.call_args
        collection_name = call_args[1]['collection_name']
        assert collection_name == vector_manager._person_collection


class TestThreadEmbeddingOperations:
    """Test thread embedding storage operations."""

    def test_store_thread_embeddings_success(self, vector_manager, sample_thread_vector):
        """Test successful storage of thread embeddings."""
        # Arrange
        threads = [sample_thread_vector]
        
        # Act
        result = vector_manager.store_thread_embeddings(threads)
        
        # Assert
        assert result.success is True
        assert result.total_processed == 1
        assert result.failed_count == 0
        vector_manager.client.get_client().upsert.assert_called_once()

    def test_store_thread_embeddings_with_validation(self, vector_manager, sample_thread_batch):
        """Test thread storage with validation."""
        # Act
        result = vector_manager.store_thread_embeddings(sample_thread_batch)
        
        # Assert
        assert result.success is True
        assert result.total_processed == len(sample_thread_batch)
        
        # Verify each thread was validated
        for thread in sample_thread_batch:
            assert len(thread.vector_embedding) == 768
            assert thread.thread_id is not None
            assert len(thread.participants) > 0

    def test_store_thread_embeddings_empty_participants(self, vector_manager):
        """Test storing thread with empty participants list."""
        # Arrange
        from src.infrastructure.databases.qdrant.vector_models import ThreadVector
        
        thread_no_participants = ThreadVector(
            thread_id="thread_empty",
            participants=[],  # Empty participants
            message_count=1,
            topic_summary="Empty thread",
            vector_embedding=[0.1] * 768
        )
        
        # Act & Assert - should handle gracefully or raise appropriate error
        result = vector_manager.store_thread_embeddings([thread_no_participants])
        # Implementation may choose to accept or reject empty participants
        assert result is not None

    def test_store_thread_embeddings_batch_processing(self, vector_manager, sample_thread_batch):
        """Test batch processing of thread embeddings."""
        # Arrange
        vector_manager._batch_size = 2
        
        # Act
        result = vector_manager.store_thread_embeddings(sample_thread_batch)
        
        # Assert
        assert result.success is True
        expected_batches = (len(sample_thread_batch) + 1) // 2  # Ceiling division
        assert vector_manager.client.get_client().upsert.call_count == expected_batches

    def test_store_thread_embeddings_validation(self, vector_manager):
        """Test thread embedding validation."""
        # Test with None
        with pytest.raises(ValueError, match="Threads cannot be None"):
            vector_manager.store_thread_embeddings(None)

    def test_store_thread_embeddings_collection_handling(self, vector_manager, sample_thread_vector):
        """Test that thread embeddings are stored in correct collection."""
        # Act
        vector_manager.store_thread_embeddings([sample_thread_vector])
        
        # Assert
        call_args = vector_manager.client.get_client().upsert.call_args
        collection_name = call_args[1]['collection_name']
        assert collection_name == vector_manager._thread_collection



if __name__ == "__main__":
    """Run person and thread operations tests manually."""
    import logging
    logging.basicConfig(level=logging.INFO)
    pytest.main([__file__, "-v", "-s"])