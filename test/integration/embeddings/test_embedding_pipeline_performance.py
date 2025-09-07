"""
Performance and memory tests for the embedding pipeline.

Tests memory usage, performance characteristics, and resource cleanup
for the SP_003 embedding pipeline. Split from the original monolithic 
test file to comply with GL-RDD 150-line limit.
"""

import pytest
import logging
import psutil
import os

# Fixtures are imported from conftest.py automatically

logger = logging.getLogger(__name__)


class TestEmbeddingPipelinePerformance:
    """Test embedding pipeline performance and memory usage."""

    def test_memory_usage_and_cleanup(self, embedding_pipeline_components, parsed_sample_data):
        """Test memory usage and proper cleanup."""
        components = embedding_pipeline_components
        process = psutil.Process(os.getpid())
        
        # Get initial memory usage
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Process a reasonable batch of messages
        test_messages = parsed_sample_data['messages'][:100]  # Larger batch for memory test
        
        # Generate embeddings
        start_memory = process.memory_info().rss / 1024 / 1024
        message_embeddings = components['message_embedder'].embed_batch(test_messages)
        post_generation_memory = process.memory_info().rss / 1024 / 1024
        
        # Generate person profiles
        person_profiles = components['embedding_service'].process_person_profiles(
            parsed_sample_data['persons'][:10], message_embeddings
        )
        post_profiles_memory = process.memory_info().rss / 1024 / 1024
        
        # Calculate memory usage
        generation_memory_delta = post_generation_memory - start_memory
        profiles_memory_delta = post_profiles_memory - post_generation_memory
        total_memory_delta = post_profiles_memory - initial_memory
        
        logger.info(f"Memory usage analysis:")
        logger.info(f"  Initial memory: {initial_memory:.1f} MB")
        logger.info(f"  After message embedding: {post_generation_memory:.1f} MB (+{generation_memory_delta:.1f} MB)")
        logger.info(f"  After profile building: {post_profiles_memory:.1f} MB (+{profiles_memory_delta:.1f} MB)")
        logger.info(f"  Total memory increase: {total_memory_delta:.1f} MB")
        logger.info(f"  Memory per message: {total_memory_delta / len(test_messages):.2f} MB")
        
        # Memory usage should be reasonable (less than 500MB increase for 100 messages)
        assert total_memory_delta < 500, f"Memory usage too high: {total_memory_delta:.1f} MB"
        assert generation_memory_delta > 0, "Should use some memory for embeddings"
        
        # Test cleanup
        components['encoder'].cleanup()
        final_memory = process.memory_info().rss / 1024 / 1024
        logger.info(f"  After cleanup: {final_memory:.1f} MB")

    def test_performance_scaling(self, embedding_pipeline_components, parsed_sample_data):
        """Test how performance scales with different batch sizes."""
        components = embedding_pipeline_components
        data = parsed_sample_data
        
        batch_sizes = [5, 10, 20, 30]
        performance_results = []
        
        for batch_size in batch_sizes:
            if len(data['messages']) < batch_size:
                continue
                
            test_messages = data['messages'][:batch_size]
            
            import time
            start_time = time.time()
            embeddings = components['message_embedder'].embed_batch(test_messages)
            end_time = time.time()
            
            processing_time = end_time - start_time
            messages_per_second = batch_size / processing_time
            time_per_message = processing_time / batch_size
            
            performance_results.append({
                'batch_size': batch_size,
                'total_time': processing_time,
                'messages_per_second': messages_per_second,
                'time_per_message': time_per_message
            })
            
            logger.info(f"Batch size {batch_size}: {processing_time:.2f}s total, {messages_per_second:.1f} msg/s")
        
        # Performance should generally improve with larger batches (up to a point)
        assert len(performance_results) >= 2, "Need at least 2 batch sizes for comparison"
        
        # Check that we're getting reasonable performance
        for result in performance_results:
            assert result['messages_per_second'] > 0.1, f"Performance too slow: {result['messages_per_second']:.2f} msg/s"
            assert result['time_per_message'] < 10.0, f"Time per message too high: {result['time_per_message']:.2f}s"

    def test_concurrent_processing_safety(self, embedding_pipeline_components, parsed_sample_data):
        """Test that components can handle concurrent access safely."""
        import threading
        import time
        
        components = embedding_pipeline_components
        data = parsed_sample_data
        
        # Split messages into chunks for concurrent processing
        test_messages = data['messages'][:20]
        chunk_size = 5
        chunks = [test_messages[i:i+chunk_size] for i in range(0, len(test_messages), chunk_size)]
        
        results = []
        errors = []
        
        def process_chunk(chunk, chunk_id):
            try:
                start_time = time.time()
                embeddings = components['message_embedder'].embed_batch(chunk)
                end_time = time.time()
                
                results.append({
                    'chunk_id': chunk_id,
                    'embeddings': embeddings,
                    'processing_time': end_time - start_time,
                    'message_count': len(chunk)
                })
                logger.info(f"Chunk {chunk_id} completed: {len(embeddings)} embeddings in {end_time - start_time:.2f}s")
            except Exception as e:
                errors.append(f"Chunk {chunk_id} failed: {str(e)}")
                logger.error(f"Chunk {chunk_id} failed: {str(e)}")
        
        # Run chunks concurrently
        threads = []
        for i, chunk in enumerate(chunks):
            thread = threading.Thread(target=process_chunk, args=(chunk, i))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Validate results
        assert len(errors) == 0, f"Concurrent processing failed: {errors}"
        assert len(results) == len(chunks), f"Expected {len(chunks)} results, got {len(results)}"
        
        # Check that all messages were processed
        total_processed = sum(len(result['embeddings']) for result in results)
        expected_processed = sum(len(chunk) for chunk in chunks)
        assert total_processed == expected_processed, f"Processed {total_processed}, expected {expected_processed}"
        
        logger.info(f"Concurrent processing successful: {len(chunks)} chunks, {total_processed} total embeddings")


if __name__ == "__main__":
    """Run performance tests manually."""
    logging.basicConfig(level=logging.INFO)
    pytest.main([__file__, "-v", "-s"])