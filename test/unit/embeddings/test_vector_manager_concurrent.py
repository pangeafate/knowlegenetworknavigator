"""
VectorManager Concurrent Operations Tests.

Tests for VectorManager concurrent and threading behavior.
Split from integration tests to comply with GL-RDD 150-line limit.
"""

import pytest
import threading

# Fixtures now available from conftest.py:
# - vector_manager
# - sample_message_vector_batch 
# - sample_person_vector_batch


class TestVectorManagerConcurrency:
    """Test concurrent operations in VectorManager."""

    def test_concurrent_operations_integration(self, vector_manager, sample_message_batch, sample_person_batch):
        """Test concurrent operations don't interfere."""
        results = {}
        
        def store_messages():
            results['messages'] = vector_manager.store_message_embeddings(sample_message_batch[:5])
        
        def store_persons():
            results['persons'] = vector_manager.store_person_profiles(sample_person_batch[:3])
        
        # Run operations concurrently
        thread1 = threading.Thread(target=store_messages)
        thread2 = threading.Thread(target=store_persons)
        
        thread1.start()
        thread2.start()
        
        thread1.join()
        thread2.join()
        
        # Assert both operations completed
        assert 'messages' in results
        assert 'persons' in results
        assert results['messages'].success is True
        assert results['persons'].success is True

    def test_concurrent_search_operations(self, vector_manager):
        """Test concurrent search operations."""
        vector_manager.client.get_client().search.return_value = []
        results = {}
        
        def search_messages():
            query_vector = [0.1] * 768
            results['search1'] = vector_manager.search_similar_messages(query_vector, limit=5)
        
        def search_persons():
            query_vector = [0.2] * 768
            results['search2'] = vector_manager.search_similar_persons(query_vector, limit=3)
        
        # Run searches concurrently
        thread1 = threading.Thread(target=search_messages)
        thread2 = threading.Thread(target=search_persons)
        
        thread1.start()
        thread2.start()
        
        thread1.join()
        thread2.join()
        
        # Assert both searches completed
        assert 'search1' in results
        assert 'search2' in results
        assert isinstance(results['search1'], list)
        assert isinstance(results['search2'], list)

    def test_thread_safety_storage_operations(self, vector_manager, sample_message_batch):
        """Test thread safety of storage operations."""
        import time
        
        errors = []
        results = []
        
        def store_batch(batch_id):
            try:
                # Use subset of messages to avoid conflicts
                subset = sample_message_batch[batch_id:batch_id+2]
                result = vector_manager.store_message_embeddings(subset)
                results.append(result)
            except Exception as e:
                errors.append(str(e))
        
        # Create multiple threads
        threads = []
        for i in range(3):
            thread = threading.Thread(target=store_batch, args=(i*2,))
            threads.append(thread)
            thread.start()
        
        # Wait for all to complete
        for thread in threads:
            thread.join()
        
        # Assert no errors occurred
        assert len(errors) == 0
        assert len(results) == 3
        assert all(result.success for result in results)

    def test_concurrent_access_with_progress_tracking(self, vector_manager, sample_message_batch):
        """Test concurrent operations with progress tracking."""
        from unittest.mock import Mock
        
        progress_callbacks = []
        results = []
        
        def store_with_progress(batch_subset, callback_id):
            callback = Mock()
            progress_callbacks.append(callback)
            
            result = vector_manager.store_message_embeddings(
                batch_subset,
                progress_callback=callback
            )
            results.append(result)
        
        # Run concurrent operations with progress tracking
        threads = []
        for i in range(2):
            subset = sample_message_batch[i*3:(i+1)*3]
            thread = threading.Thread(target=store_with_progress, args=(subset, i))
            threads.append(thread)
            thread.start()
        
        # Wait for completion
        for thread in threads:
            thread.join()
        
        # Assert all operations completed successfully
        assert len(results) == 2
        assert all(result.success for result in results)
        assert len(progress_callbacks) == 2
        assert all(callback.called for callback in progress_callbacks)


if __name__ == "__main__":
    """Run concurrent tests manually."""
    import logging
    logging.basicConfig(level=logging.INFO)
    pytest.main([__file__, "-v", "-s"])