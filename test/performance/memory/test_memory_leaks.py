"""Memory leak detection tests.

Tests for memory leaks in long-running operations and resource cleanup.
"""

import pytest
import gc
import weakref
import psutil
import os
import time
import asyncio
from typing import List, Set
from unittest.mock import MagicMock, AsyncMock
import numpy as np

from src.domain.entities.message import Message
from src.infrastructure.embeddings.generators.message_embedder import MessageEmbedder


@pytest.mark.memory
@pytest.mark.performance
class TestMemoryLeaks:
    """Test for memory leaks in various operations."""
    
    def test_embedding_object_cleanup(self):
        """Test that embedding objects are properly cleaned up."""
        encoder = MagicMock()
        encoder.encode = lambda x: np.random.randn(768)
        
        # Track object references
        weak_refs = []
        
        for i in range(100):
            embedder = MessageEmbedder(encoder)
            msg = Message(
                id=i,
                date="2024-01-01",
                from_id="user_1",
                from_name="User 1",
                text=f"Test message {i}",
                reply_to_message_id=None,
                type="message"
            )
            
            embedding = embedder.embed_message(msg)
            
            # Create weak reference to track cleanup
            weak_refs.append(weakref.ref(embedding))
            
            # Delete references
            del embedding
            del embedder
            del msg
        
        # Force garbage collection
        gc.collect()
        time.sleep(0.1)
        
        # Check that objects were cleaned up
        alive_count = sum(1 for ref in weak_refs if ref() is not None)
        assert alive_count == 0, (
            f"Memory leak detected: {alive_count} embedding objects still alive"
        )
    
    def test_circular_reference_cleanup(self):
        """Test cleanup of potential circular references."""
        
        class MockEncoder:
            def __init__(self):
                self.cache = {}
                self.embedder = None  # Potential circular ref
            
            def encode(self, text):
                if text not in self.cache:
                    self.cache[text] = np.random.randn(768)
                return self.cache[text]
            
            def encode_batch(self, texts):
                return np.array([self.encode(t) for t in texts])
        
        # Track memory before
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024
        
        # Create and destroy objects multiple times
        for iteration in range(10):
            encoder = MockEncoder()
            embedder = MessageEmbedder(encoder)
            encoder.embedder = embedder  # Create circular reference
            
            # Process some messages
            for i in range(100):
                msg = Message(
                    id=i,
                    date="2024-01-01",
                    from_id="user_1",
                    from_name="User 1",
                    text=f"Message {i}",
                    reply_to_message_id=None,
                    type="message"
                )
                embedder.embed_message(msg)
            
            # Break circular reference
            encoder.embedder = None
            del embedder
            del encoder
            gc.collect()
        
        # Check memory after
        final_memory = process.memory_info().rss / 1024 / 1024
        memory_growth = final_memory - initial_memory
        
        # Memory growth should be minimal
        assert memory_growth < 50, (
            f"Potential memory leak: {memory_growth:.1f}MB growth after "
            "repeated object creation/destruction"
        )
    
    @pytest.mark.asyncio
    async def test_async_operation_cleanup(self):
        """Test memory cleanup in async operations."""
        
        class AsyncVectorStore:
            def __init__(self):
                self.vectors = []
            
            async def add_vector(self, vector, metadata):
                await asyncio.sleep(0.001)  # Simulate I/O
                self.vectors.append((vector, metadata))
                return len(self.vectors)
        
        # Track memory
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024
        
        # Run multiple async operations
        for iteration in range(5):
            store = AsyncVectorStore()
            
            # Add vectors concurrently
            tasks = []
            for i in range(100):
                vector = np.random.randn(768)
                metadata = {'id': f'vec_{i}', 'data': 'x' * 1000}
                tasks.append(store.add_vector(vector, metadata))
            
            await asyncio.gather(*tasks)
            
            # Cleanup
            del store
            del tasks
            gc.collect()
            await asyncio.sleep(0.1)
        
        # Check memory
        final_memory = process.memory_info().rss / 1024 / 1024
        memory_growth = final_memory - initial_memory
        
        assert memory_growth < 30, (
            f"Memory leak in async operations: {memory_growth:.1f}MB growth"
        )
    
    def test_cache_memory_management(self):
        """Test that caches don't cause memory leaks."""
        
        class CachingEmbedder:
            def __init__(self, max_cache_size=1000):
                self.cache = {}
                self.max_cache_size = max_cache_size
                self.encoder = MagicMock()
                self.encoder.encode = lambda x: np.random.randn(768)
            
            def embed_with_cache(self, text):
                if text not in self.cache:
                    # Implement LRU-style cache management
                    if len(self.cache) >= self.max_cache_size:
                        # Remove oldest entry
                        oldest = next(iter(self.cache))
                        del self.cache[oldest]
                    
                    self.cache[text] = self.encoder.encode(text)
                
                return self.cache[text]
        
        embedder = CachingEmbedder(max_cache_size=100)
        
        # Track memory over many operations
        process = psutil.Process(os.getpid())
        memory_samples = []
        
        for i in range(1000):
            # Generate unique text
            text = f"Message {i % 200}"  # Some repetition
            embedding = embedder.embed_with_cache(text)
            
            # Sample memory periodically
            if i % 100 == 0:
                memory_mb = process.memory_info().rss / 1024 / 1024
                memory_samples.append(memory_mb)
        
        # Memory should stabilize (cache should not grow unbounded)
        if len(memory_samples) > 2:
            early_memory = memory_samples[2]  # After warmup
            late_memory = memory_samples[-1]
            memory_growth = late_memory - early_memory
            
            assert memory_growth < 20, (
                f"Cache causing memory growth: {memory_growth:.1f}MB"
            )
            
            # Cache size should be limited
            assert len(embedder.cache) <= 100, (
                f"Cache exceeded max size: {len(embedder.cache)}"
            )
    
    def test_connection_pool_cleanup(self):
        """Test that connection pools don't leak memory."""
        
        class MockConnectionPool:
            def __init__(self, max_size=10):
                self.connections = []
                self.max_size = max_size
                self.closed = False
            
            def get_connection(self):
                if len(self.connections) < self.max_size:
                    conn = MagicMock()
                    conn.data = np.random.randn(1000)  # Simulate data
                    self.connections.append(conn)
                    return conn
                return self.connections[0]
            
            def close_all(self):
                for conn in self.connections:
                    conn.close = MagicMock()
                    conn.close()
                self.connections.clear()
                self.closed = True
        
        # Track pool cleanup
        weak_pools = []
        
        for i in range(10):
            pool = MockConnectionPool()
            
            # Use connections
            for j in range(50):
                conn = pool.get_connection()
                # Simulate some work
                _ = conn.data.sum()
            
            # Track with weak reference
            weak_pools.append(weakref.ref(pool))
            
            # Cleanup
            pool.close_all()
            del pool
        
        gc.collect()
        time.sleep(0.1)
        
        # All pools should be cleaned up
        alive_pools = sum(1 for ref in weak_pools if ref() is not None)
        assert alive_pools == 0, (
            f"Connection pool leak: {alive_pools} pools still alive"
        )
    
    def test_large_batch_memory_release(self):
        """Test memory is released after processing large batches."""
        encoder = MagicMock()
        encoder.encode_batch = lambda x: np.random.randn(len(x), 768)
        
        process = psutil.Process(os.getpid())
        
        # Process large batch
        embedder = MessageEmbedder(encoder)
        large_batch = []
        for i in range(500):
            msg = Message(
                id=i,
                date="2024-01-01",
                from_id=f"user_{i}",
                from_name=f"User {i}",
                text="x" * 1000,  # Large text
                reply_to_message_id=None,
                type="message"
            )
            large_batch.append(msg)
        
        # Memory before processing
        gc.collect()
        memory_before = process.memory_info().rss / 1024 / 1024
        
        # Process batch
        embeddings = embedder.embed_batch(large_batch)
        memory_during = process.memory_info().rss / 1024 / 1024
        
        # Clear everything
        del embeddings
        del large_batch
        del embedder
        gc.collect()
        time.sleep(0.2)
        
        # Memory after cleanup
        memory_after = process.memory_info().rss / 1024 / 1024
        
        # Most memory should be released
        memory_retained = memory_after - memory_before
        memory_used = memory_during - memory_before
        
        assert memory_retained < memory_used * 0.3, (
            f"Memory not properly released after batch processing. "
            f"Used: {memory_used:.1f}MB, Still retained: {memory_retained:.1f}MB"
        )
    
    def test_exception_handling_cleanup(self):
        """Test memory cleanup when exceptions occur."""
        
        class FailingEncoder:
            def __init__(self, fail_after=50):
                self.count = 0
                self.fail_after = fail_after
                self.resources = []
            
            def encode(self, text):
                self.count += 1
                # Allocate some resources
                self.resources.append(np.random.randn(768))
                
                if self.count > self.fail_after:
                    raise RuntimeError("Simulated encoding failure")
                
                return self.resources[-1]
            
            def cleanup(self):
                self.resources.clear()
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024
        
        for iteration in range(10):
            encoder = FailingEncoder(fail_after=50)
            embedder = MessageEmbedder(encoder)
            
            try:
                # Process until failure
                for i in range(100):
                    msg = Message(
                        id=i,
                        date="2024-01-01",
                        from_id="user_1",
                        from_name="User 1",
                        text=f"Message {i}",
                        reply_to_message_id=None,
                        type="message"
                    )
                    embedder.embed_message(msg)
            except RuntimeError:
                # Expected failure
                pass
            finally:
                # Cleanup should happen even with exceptions
                encoder.cleanup()
                del encoder
                del embedder
            
            gc.collect()
        
        final_memory = process.memory_info().rss / 1024 / 1024
        memory_growth = final_memory - initial_memory
        
        assert memory_growth < 30, (
            f"Memory leak with exception handling: {memory_growth:.1f}MB growth"
        )