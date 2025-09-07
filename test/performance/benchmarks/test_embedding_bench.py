"""Benchmark tests for embedding pipeline performance.

Tests performance of message embedding, batch processing, and caching.
Performance target: <2s per message for single processing.
"""

import pytest
import time
import numpy as np
from typing import List
from unittest.mock import MagicMock, Mock

from src.domain.entities.message import Message
from src.infrastructure.embeddings.generators.message_embedder import MessageEmbedder
from src.infrastructure.embeddings.labse_encoder import LaBSEEncoder


@pytest.fixture
def sample_messages() -> List[Message]:
    """Generate sample messages for benchmarking."""
    messages = []
    for i in range(100):
        msg = Message(
            id=i,
            date=f"2024-01-{i+1:02d}",
            from_id=f"user_{i % 10}",
            from_name=f"User {i % 10}",
            text=f"This is a test message {i}. " * 10,  # ~100 words
            reply_to_message_id=None if i == 0 else i - 1,
            type="message"
        )
        messages.append(msg)
    return messages


@pytest.fixture
def mock_encoder():
    """Create mock encoder for isolated benchmarking."""
    encoder = MagicMock()
    # Simulate realistic embedding generation time
    def encode_single(text):
        time.sleep(0.01)  # Simulate 10ms processing
        return np.random.randn(768)
    
    def encode_batch(texts):
        time.sleep(0.001 * len(texts))  # Batch processing is more efficient
        return np.random.randn(len(texts), 768)
    
    encoder.encode = Mock(side_effect=encode_single)
    encoder.encode_batch = Mock(side_effect=encode_batch)
    return encoder


@pytest.mark.benchmark
@pytest.mark.performance
class TestEmbeddingBenchmarks:
    """Benchmark tests for embedding pipeline."""
    
    def test_single_message_embedding_performance(
        self, 
        mock_encoder, 
        sample_messages,
        benchmark_timer,
        performance_config
    ):
        """Benchmark single message embedding performance."""
        embedder = MessageEmbedder(mock_encoder)
        message = sample_messages[0]
        
        # Warmup
        for _ in range(3):
            embedder.embed_message(message)
        
        # Benchmark
        times = []
        for _ in range(10):
            result, elapsed = benchmark_timer.time(
                embedder.embed_message, 
                message
            )
            times.append(elapsed)
        
        stats = benchmark_timer.get_stats()
        target = performance_config['targets']['message_embedding']
        
        assert stats['mean'] < target, (
            f"Single message embedding too slow: {stats['mean']:.3f}s "
            f"(target: {target}s)"
        )
        assert stats['max'] < target * 1.5, (
            f"Max embedding time too high: {stats['max']:.3f}s"
        )
    
    def test_batch_embedding_performance(
        self,
        mock_encoder,
        sample_messages,
        benchmark_timer,
        performance_config
    ):
        """Benchmark batch message embedding performance."""
        embedder = MessageEmbedder(mock_encoder)
        
        batch_sizes = [10, 25, 50, 100]
        results = {}
        
        for batch_size in batch_sizes:
            batch = sample_messages[:batch_size]
            
            # Warmup
            embedder.embed_batch(batch)
            
            # Benchmark
            result, elapsed = benchmark_timer.time(
                embedder.embed_batch,
                batch
            )
            
            per_message_time = elapsed / batch_size
            results[batch_size] = {
                'total_time': elapsed,
                'per_message': per_message_time,
                'throughput': batch_size / elapsed
            }
        
        # Verify batch processing is more efficient
        assert results[100]['per_message'] < results[10]['per_message'], (
            "Batch processing should be more efficient per message"
        )
        
        # Check against target
        target = performance_config['targets']['message_embedding']
        for size, metrics in results.items():
            assert metrics['per_message'] < target, (
                f"Batch {size}: {metrics['per_message']:.3f}s per message "
                f"(target: {target}s)"
            )
    
    def test_embedding_caching_performance(
        self,
        mock_encoder,
        sample_messages,
        benchmark_timer
    ):
        """Test performance impact of embedding caching."""
        embedder = MessageEmbedder(mock_encoder)
        
        # First pass - no cache
        first_pass_times = []
        for msg in sample_messages[:10]:
            _, elapsed = benchmark_timer.time(
                embedder.embed_message,
                msg
            )
            first_pass_times.append(elapsed)
        
        # Second pass - with potential caching
        # Note: Current implementation may not have caching,
        # but this test documents expected behavior
        second_pass_times = []
        for msg in sample_messages[:10]:
            _, elapsed = benchmark_timer.time(
                embedder.embed_message,
                msg
            )
            second_pass_times.append(elapsed)
        
        avg_first = sum(first_pass_times) / len(first_pass_times)
        avg_second = sum(second_pass_times) / len(second_pass_times)
        
        # Document caching behavior (may need implementation)
        print(f"First pass avg: {avg_first:.3f}s")
        print(f"Second pass avg: {avg_second:.3f}s")
        print(f"Speedup: {avg_first/avg_second:.2f}x")
    
    def test_text_preprocessing_overhead(
        self,
        mock_encoder,
        benchmark_timer
    ):
        """Measure text preprocessing overhead."""
        embedder = MessageEmbedder(mock_encoder)
        
        test_texts = [
            "Simple text",
            "<b>HTML text</b> with <i>tags</i>",
            "Text with emojis 😀 🎉 ❤️",
            "Very " * 100 + "long text",
            "Mixed <b>HTML</b> and emojis 😀"
        ]
        
        preprocessing_times = []
        for text in test_texts * 20:  # Run multiple times for accuracy
            start = time.perf_counter()
            embedder.preprocess_text(text)
            elapsed = time.perf_counter() - start
            preprocessing_times.append(elapsed)
        
        avg_time = sum(preprocessing_times) / len(preprocessing_times)
        max_time = max(preprocessing_times)
        
        # Preprocessing should be fast (< 1ms average)
        assert avg_time < 0.001, f"Preprocessing too slow: {avg_time*1000:.2f}ms"
        assert max_time < 0.01, f"Max preprocessing time too high: {max_time*1000:.2f}ms"
    
    @pytest.mark.regression
    def test_embedding_performance_regression(
        self,
        mock_encoder,
        sample_messages,
        benchmark_timer,
        baseline_manager
    ):
        """Test for performance regression in embedding generation."""
        embedder = MessageEmbedder(mock_encoder)
        test_name = "embedding_batch_50"
        
        # Run benchmark
        batch = sample_messages[:50]
        
        # Warmup
        for _ in range(3):
            embedder.embed_batch(batch)
        
        # Measure
        times = []
        for _ in range(5):
            _, elapsed = benchmark_timer.time(
                embedder.embed_batch,
                batch
            )
            times.append(elapsed)
        
        current_metrics = {
            'mean_time': sum(times) / len(times),
            'min_time': min(times),
            'max_time': max(times),
            'per_message': sum(times) / len(times) / len(batch)
        }
        
        # Check for regression
        regression_result = baseline_manager.check_regression(
            test_name,
            current_metrics,
            threshold=0.2  # Allow 20% variance
        )
        
        if regression_result['has_regression']:
            for reg in regression_result['regressions']:
                print(f"REGRESSION: {reg['metric']} degraded by "
                      f"{reg['variance']*100:.1f}% "
                      f"(baseline: {reg['baseline']:.3f}, "
                      f"current: {reg['current']:.3f})")
        
        # Update baseline for future comparisons
        baseline_manager.update_baseline(test_name, current_metrics)
        
        # Fail test if significant regression detected
        assert not regression_result['has_regression'], (
            f"Performance regression detected: {regression_result['regressions']}"
        )