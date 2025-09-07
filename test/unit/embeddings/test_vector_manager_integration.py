"""
VectorManager Integration Tests.

Integration tests for VectorManager including progress tracking, 
search results, and end-to-end workflows. Split from original monolithic 
test file to comply with GL-RDD 150-line limit.
"""

import pytest
from unittest.mock import Mock

from src.infrastructure.embeddings.storage.models import BatchProgress, SearchResult
# Fixtures now available from conftest.py:
# - vector_manager
# - sample_message_vector_batch
# - sample_person_vector_batch
# - mock_progress_callback
# - mock_search_results


class TestProgressTracking:
    """Test progress tracking functionality."""

    def test_progress_tracking_message_storage(self, vector_manager, sample_message_batch, mock_progress_callback):
        """Test progress tracking during message storage."""
        # Arrange
        vector_manager._batch_size = 3  # Force multiple batches
        
        # Act
        result = vector_manager.store_message_embeddings(
            sample_message_batch,
            progress_callback=mock_progress_callback
        )
        
        # Assert
        assert result.success is True
        assert mock_progress_callback.call_count > 0
        
        # Verify progress updates are meaningful
        progress_calls = mock_progress_callback.call_args_list
        for call in progress_calls:
            current, total = call[0]
            assert current <= total
            assert current >= 0
            assert total == len(sample_message_batch)

    def test_batch_progress_object(self, vector_manager):
        """Test BatchProgress object functionality."""
        # Create batch progress instance
        progress = BatchProgress(
            current=5,
            total=10,
            stage="Processing",
            success_count=4,
            failure_count=1
        )
        
        # Assert properties
        assert progress.current == 5
        assert progress.total == 10
        assert progress.stage == "Processing"
        assert progress.success_count == 4
        assert progress.failure_count == 1
        assert progress.completion_percentage == 50.0
        assert progress.success_rate == 80.0

    def test_progress_callback_error_handling(self, vector_manager, sample_message_batch):
        """Test that progress callback errors don't break operations."""
        # Arrange
        error_callback = Mock(side_effect=Exception("Callback failed"))
        
        # Act - should not raise exception
        result = vector_manager.store_message_embeddings(
            sample_message_batch,
            progress_callback=error_callback
        )
        
        # Assert
        assert result.success is True  # Operation should still succeed


class TestSearchResult:
    """Test search result functionality."""

    def test_search_result_creation(self, mock_search_results):
        """Test SearchResult object creation and properties."""
        result = mock_search_results[0]
        
        # Assert basic properties
        assert result.id == "msg_001"
        assert result.score == 0.95
        assert isinstance(result.metadata, dict)
        assert "content" in result.metadata
        assert "author" in result.metadata

    def test_search_result_comparison(self, mock_search_results):
        """Test SearchResult comparison for sorting."""
        result1, result2, result3 = mock_search_results
        
        # Test comparison by score
        assert result1.score > result2.score
        assert result2.score > result3.score
        
        # Test sorting
        sorted_results = sorted(mock_search_results, key=lambda x: x.score, reverse=True)
        assert sorted_results[0].score >= sorted_results[1].score >= sorted_results[2].score

    def test_search_result_metadata_access(self, mock_search_results):
        """Test convenient metadata access in SearchResult."""
        result = mock_search_results[0]
        
        # Test direct access
        assert result.metadata["content"] == "Highly relevant message"
        assert result.metadata["author"] == "expert_user"
        
        # Test with missing keys
        assert result.metadata.get("nonexistent_key") is None
        assert result.metadata.get("missing", "default") == "default"


class TestVectorManagerIntegration:
    """Integration tests for VectorManager workflows."""

    def test_end_to_end_workflow(self, vector_manager, sample_message_batch, sample_person_batch):
        """Test complete end-to-end VectorManager workflow."""
        # Store messages
        message_result = vector_manager.store_message_embeddings(sample_message_batch)
        assert message_result.success is True
        
        # Store person profiles
        person_result = vector_manager.store_person_profiles(sample_person_batch)
        assert person_result.success is True
        
        # Perform search
        query_vector = [0.1] * 768
        vector_manager.client.get_client().search.return_value = []
        
        search_results = vector_manager.search_similar(query_vector, limit=5)
        assert isinstance(search_results, list)
        
        # Verify all operations completed
        assert vector_manager.client.get_client().upsert.call_count >= 2
        assert vector_manager.client.get_client().search.call_count == 1

    def test_error_recovery_integration(self, vector_manager, sample_message_batch):
        """Test error recovery in integrated operations."""
        # Setup partial failure scenario
        vector_manager.client.get_client().upsert.side_effect = [
            None,  # First batch succeeds
            Exception("Network error"),  # Second batch fails
            None   # Recovery succeeds
        ]
        
        # Act
        result = vector_manager.store_message_embeddings(sample_message_batch)
        
        # Assert partial success
        assert result.total_processed < len(sample_message_batch)
        assert result.failed_count > 0

    def test_health_check_integration(self, vector_manager):
        """Test health check in integration context."""
        # Initial health check
        assert vector_manager.health_check() is True
        
        # Simulate connection issue
        vector_manager.client.is_connected = False
        assert vector_manager.health_check() is False
        
        # Restore connection
        vector_manager.client.is_connected = True
        assert vector_manager.health_check() is True


if __name__ == "__main__":
    """Run integration tests manually."""
    import logging
    logging.basicConfig(level=logging.INFO)
    pytest.main([__file__, "-v", "-s"])