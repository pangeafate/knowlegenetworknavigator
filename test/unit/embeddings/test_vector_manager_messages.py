"""
VectorManager Message Operations Tests.

Consolidated tests for VectorManager message embedding operations including storage,
batch processing, and error handling. Follows GL-RDD 150-line limit with strategic
consolidation through parametrized tests.
"""

import pytest
from unittest.mock import Mock, call

from src.infrastructure.embeddings.storage.search_models import VectorOperationError
# Fixtures now available from conftest.py:
# - vector_manager
# - sample_message_vector
# - sample_message_vector_batch
# - mock_progress_callback


class TestMessageEmbeddingOperations:
    """Consolidated test suite for message embedding storage operations."""

    @pytest.mark.parametrize("test_scenario", [
        {
            "name": "single_message_success",
            "messages_count": 1,
            "expected_result": True,
            "description": "Test successful storage of single message embedding"
        },
        {
            "name": "empty_list_handling", 
            "messages_count": 0,
            "expected_result": True,
            "description": "Test storage with empty message list returns True"
        },
        {
            "name": "batch_processing",
            "messages_count": 10,
            "batch_size": 5,
            "expected_result": True,
            "description": "Test batch processing completes successfully"
        }
    ])
    def test_message_storage_scenarios(self, vector_manager, sample_message_vector, sample_message_vector_batch, test_scenario):
        """Test various message storage scenarios using consolidated parametrized approach."""
        # Arrange
        if test_scenario["messages_count"] == 0:
            messages = []
        elif test_scenario["messages_count"] == 1:
            messages = [sample_message_vector]
        else:
            messages = sample_message_vector_batch
        
        if "batch_size" in test_scenario:
            vector_manager._batch_size = test_scenario["batch_size"]
        
        # Act
        result = vector_manager.store_message_embeddings(messages)
        
        # Assert
        assert result == test_scenario["expected_result"]

    def test_message_storage_validation_none_input(self, vector_manager):
        """Test that None input raises TypeError."""
        # Act & Assert
        with pytest.raises(TypeError):
            vector_manager.store_message_embeddings(None)

    def test_message_storage_with_progress_callback(self, vector_manager, sample_message_vector_batch, mock_progress_callback):
        """Test message storage with progress tracking callback."""
        # Arrange
        vector_manager._batch_size = 3  # Force multiple batches for progress testing
        
        # Act
        result = vector_manager.store_message_embeddings(sample_message_vector_batch, progress_callback=mock_progress_callback)
        
        # Assert
        assert result is True
        assert mock_progress_callback.call_count > 0

    def test_concurrent_message_storage(self, vector_manager, sample_message_vector_batch):
        """Test thread-safe concurrent message storage operations."""
        import threading
        
        results = []
        errors = []
        
        def store_batch_subset(start_idx):
            try:
                subset = sample_message_vector_batch[start_idx:start_idx+2]
                result = vector_manager.store_message_embeddings(subset)
                results.append(result)
            except Exception as e:
                errors.append(str(e))
        
        # Execute concurrent operations
        threads = [threading.Thread(target=store_batch_subset, args=(i*2,)) for i in range(3)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        
        # Assert thread safety
        assert len(errors) == 0
        assert len(results) == 3
        assert all(result is True for result in results)


if __name__ == "__main__":
    """Run consolidated message operations tests manually."""
    import logging
    logging.basicConfig(level=logging.INFO)
    pytest.main([__file__, "-v", "-s"])