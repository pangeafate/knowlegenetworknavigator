"""Memory usage validation tests.

Tests memory consumption patterns and validates against targets.
Performance target: <500MB for processing 1000 messages.
"""

import pytest
import gc
import psutil
import os
import numpy as np
from typing import List
from unittest.mock import MagicMock
import time

from src.domain.entities.message import Message
from src.infrastructure.embeddings.generators.message_embedder import MessageEmbedder
from test.utils.performance import PerformanceProfiler


@pytest.fixture
def large_message_dataset() -> List[Message]:
    """Generate large dataset for memory testing."""
    messages = []
    for i in range(1000):
        # Create messages with varying text lengths
        text_length = 100 + (i % 500)  # 100-600 words
        text = " ".join([f"word{j}" for j in range(text_length)])
        
        msg = Message(
            id=i,
            date=f"2024-01-{(i % 30) + 1:02d}",
            from_id=f"user_{i % 50}",
            from_name=f"User {i % 50}",
            text=text,
            reply_to_message_id=None if i == 0 else max(0, i - 10),
            type="message"
        )
        messages.append(msg)
    return messages


@pytest.mark.memory
@pytest.mark.performance
class TestMemoryUsage:
    """Test memory usage patterns and efficiency."""
    
    def test_embedding_memory_usage(
        self,
        large_message_dataset,
        memory_tracker,
        performance_config
    ):
        """Test memory usage for embedding generation."""
        # Create mock encoder
        encoder = MagicMock()
        encoder.encode = lambda x: np.random.randn(768)
        encoder.encode_batch = lambda x: np.random.randn(len(x), 768)
        
        embedder = MessageEmbedder(encoder)
        
        # Track memory during processing
        with memory_tracker:
            # Process messages in batches
            batch_size = 100
            for i in range(0, len(large_message_dataset), batch_size):
                batch = large_message_dataset[i:i+batch_size]
                embeddings = embedder.embed_batch(batch)
                
                # Sample memory periodically
                if i % 200 == 0:
                    memory_tracker.sample()
                    gc.collect()  # Force garbage collection
        
        stats = memory_tracker.get_stats()
        target = performance_config['targets']['memory_limit']
        
        # Check memory usage
        assert stats['delta_mb'] < target, (
            f"Memory usage too high: {stats['delta_mb']:.1f}MB "
            f"(target: {target}MB for 1000 messages)"
        )
        
        # Check for memory efficiency
        memory_per_message = stats['delta_mb'] / len(large_message_dataset)
        assert memory_per_message < 0.5, (
            f"Memory per message too high: {memory_per_message:.3f}MB"
        )
    
    def test_vector_storage_memory(
        self,
        memory_tracker,
        performance_config
    ):
        """Test memory usage for vector storage operations."""
        # Simulate vector storage
        vectors = []
        metadata = []
        
        with memory_tracker:
            # Generate and store vectors
            for i in range(1000):
                vector = np.random.randn(768).astype(np.float32)
                vectors.append(vector)
                
                # Add metadata
                meta = {
                    'id': f'msg_{i}',
                    'timestamp': time.time() - i,
                    'user_id': f'user_{i % 50}',
                    'text_preview': f'Message {i}' * 10
                }
                metadata.append(meta)
                
                # Sample memory periodically
                if i % 100 == 0:
                    memory_tracker.sample()
        
        stats = memory_tracker.get_stats()
        
        # Calculate expected memory usage
        vector_memory = len(vectors) * 768 * 4 / (1024 * 1024)  # float32 = 4 bytes
        
        # Actual should be close to expected (with some overhead)
        assert stats['delta_mb'] < vector_memory * 2, (
            f"Vector storage using too much memory: {stats['delta_mb']:.1f}MB "
            f"(expected ~{vector_memory:.1f}MB for vectors alone)"
        )
    
    def test_memory_cleanup(
        self,
        large_message_dataset,
        memory_tracker
    ):
        """Test memory cleanup after operations."""
        encoder = MagicMock()
        encoder.encode = lambda x: np.random.randn(768)
        encoder.encode_batch = lambda x: np.random.randn(len(x), 768)
        
        # Initial memory
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024
        
        # Process data
        embedder = MessageEmbedder(encoder)
        embeddings = embedder.embed_batch(large_message_dataset[:100])
        
        # Memory after processing
        post_process_memory = process.memory_info().rss / 1024 / 1024
        
        # Cleanup
        del embeddings
        del embedder
        gc.collect()
        time.sleep(0.1)  # Allow cleanup to complete
        
        # Memory after cleanup
        final_memory = process.memory_info().rss / 1024 / 1024
        
        # Memory should be released
        memory_retained = final_memory - initial_memory
        memory_used = post_process_memory - initial_memory
        
        # At least 50% of memory should be released
        assert memory_retained < memory_used * 0.5, (
            f"Memory not properly released. Used: {memory_used:.1f}MB, "
            f"Still retained: {memory_retained:.1f}MB"
        )
    
    def test_batch_size_memory_scaling(
        self,
        large_message_dataset,
        memory_tracker
    ):
        """Test how memory scales with batch size."""
        encoder = MagicMock()
        encoder.encode_batch = lambda x: np.random.randn(len(x), 768)
        
        embedder = MessageEmbedder(encoder)
        batch_sizes = [10, 50, 100, 200]
        memory_results = {}
        
        for batch_size in batch_sizes:
            batch = large_message_dataset[:batch_size]
            
            # Measure memory for this batch size
            with memory_tracker:
                embeddings = embedder.embed_batch(batch)
                memory_tracker.sample()
            
            stats = memory_tracker.get_stats()
            memory_results[batch_size] = stats['delta_mb']
            
            # Cleanup
            del embeddings
            gc.collect()
        
        # Memory should scale roughly linearly with batch size
        # Check scaling factor
        scaling_10_to_100 = memory_results[100] / memory_results[10]
        assert 5 < scaling_10_to_100 < 15, (
            f"Memory scaling not linear: 10x batch size resulted in "
            f"{scaling_10_to_100:.1f}x memory usage"
        )
        
        # Larger batches should be more memory-efficient per item
        memory_per_item_10 = memory_results[10] / 10
        memory_per_item_200 = memory_results[200] / 200
        assert memory_per_item_200 <= memory_per_item_10, (
            "Larger batches should be more memory-efficient per item"
        )
    
    def test_concurrent_operation_memory(
        self,
        large_message_dataset,
        memory_tracker
    ):
        """Test memory usage under concurrent operations."""
        import threading
        import queue
        
        encoder = MagicMock()
        encoder.encode = lambda x: np.random.randn(768)
        
        # Queue for thread communication
        result_queue = queue.Queue()
        
        def process_messages(messages, queue):
            embedder = MessageEmbedder(encoder)
            for msg in messages:
                embedding = embedder.embed_message(msg)
                queue.put(embedding)
        
        with memory_tracker:
            # Start multiple threads
            threads = []
            chunk_size = 50
            for i in range(0, 200, chunk_size):
                chunk = large_message_dataset[i:i+chunk_size]
                thread = threading.Thread(
                    target=process_messages,
                    args=(chunk, result_queue)
                )
                thread.start()
                threads.append(thread)
            
            # Wait for completion
            for thread in threads:
                thread.join()
            
            memory_tracker.sample()
        
        stats = memory_tracker.get_stats()
        
        # Concurrent operations shouldn't cause excessive memory usage
        assert stats['peak_mb'] < 300, (
            f"Peak memory too high during concurrent operations: "
            f"{stats['peak_mb']:.1f}MB"
        )
    
    def test_memory_usage_over_time(
        self,
        large_message_dataset,
        performance_profiler
    ):
        """Test memory usage pattern over extended operation."""
        encoder = MagicMock()
        encoder.encode_batch = lambda x: np.random.randn(len(x), 768)
        
        embedder = MessageEmbedder(encoder)
        
        # Track memory over time
        performance_profiler.start()
        
        # Process messages in waves
        batch_size = 50
        for iteration in range(5):
            for i in range(0, 200, batch_size):
                batch = large_message_dataset[i:i+batch_size]
                embeddings = embedder.embed_batch(batch)
                
                # Simulate some processing time
                time.sleep(0.01)
                
                # Cleanup periodically
                if i % 100 == 0:
                    del embeddings
                    gc.collect()
        
        metrics = performance_profiler.stop()
        
        # Memory should not grow unbounded
        memory_growth_rate = metrics.memory_usage_mb / metrics.execution_time
        assert memory_growth_rate < 10, (
            f"Memory growing too fast: {memory_growth_rate:.1f}MB/s"
        )
        
        # Peak memory should be reasonable
        assert metrics.peak_memory_mb < 500, (
            f"Peak memory too high: {metrics.peak_memory_mb:.1f}MB"
        )