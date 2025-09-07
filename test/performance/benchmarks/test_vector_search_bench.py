"""Benchmark tests for vector search performance.

Tests performance of vector similarity search, nearest neighbor queries,
and index optimization.
Performance target: <100ms per search operation.
"""

import pytest
import time
import numpy as np
from typing import List, Dict, Any
from unittest.mock import MagicMock, Mock
import asyncio

from src.infrastructure.embeddings.storage.search_operations import SearchOperations
from src.infrastructure.embeddings.storage.search_models import SearchQuery, SearchResult


@pytest.fixture
def mock_qdrant_client():
    """Create mock Qdrant client for benchmarking."""
    client = MagicMock()
    
    # Simulate realistic search times
    async def mock_search(collection_name, query_vector, limit=10, **kwargs):
        await asyncio.sleep(0.01)  # Simulate 10ms search time
        results = []
        for i in range(min(limit, 100)):
            results.append({
                'id': f'msg_{i}',
                'score': 0.95 - (i * 0.01),
                'payload': {
                    'message_id': i,
                    'text': f'Result message {i}',
                    'timestamp': time.time() - i * 3600
                }
            })
        return results
    
    client.search = Mock(side_effect=mock_search)
    return client


@pytest.fixture
def search_operations(mock_qdrant_client):
    """Create SearchOperations instance with mock client."""
    return SearchOperations(mock_qdrant_client)


@pytest.fixture
def sample_vectors() -> Dict[str, np.ndarray]:
    """Generate sample vectors for search testing."""
    np.random.seed(42)
    return {
        'query': np.random.randn(768),
        'batch': [np.random.randn(768) for _ in range(10)]
    }


@pytest.mark.benchmark
@pytest.mark.performance
class TestVectorSearchBenchmarks:
    """Benchmark tests for vector search operations."""
    
    @pytest.mark.asyncio
    async def test_single_search_performance(
        self,
        search_operations,
        sample_vectors,
        benchmark_timer,
        performance_config
    ):
        """Benchmark single vector search performance."""
        query_vector = sample_vectors['query']
        
        # Warmup
        for _ in range(3):
            await search_operations.search_similar(
                collection_name='messages',
                query_vector=query_vector,
                limit=10
            )
        
        # Benchmark
        times = []
        for _ in range(10):
            start = time.perf_counter()
            results = await search_operations.search_similar(
                collection_name='messages',
                query_vector=query_vector,
                limit=10
            )
            elapsed = time.perf_counter() - start
            times.append(elapsed)
        
        avg_time = sum(times) / len(times)
        max_time = max(times)
        target = performance_config['targets']['vector_search']
        
        assert avg_time < target, (
            f"Average search time too slow: {avg_time:.3f}s "
            f"(target: {target}s)"
        )
        assert max_time < target * 1.5, (
            f"Max search time too high: {max_time:.3f}s"
        )
    
    @pytest.mark.asyncio
    async def test_batch_search_performance(
        self,
        search_operations,
        sample_vectors,
        performance_config
    ):
        """Benchmark batch vector search performance."""
        batch_vectors = sample_vectors['batch']
        
        # Test different batch sizes
        batch_sizes = [1, 5, 10]
        results = {}
        
        for batch_size in batch_sizes:
            vectors = batch_vectors[:batch_size]
            
            # Time batch search
            start = time.perf_counter()
            tasks = [
                search_operations.search_similar(
                    collection_name='messages',
                    query_vector=vec,
                    limit=10
                )
                for vec in vectors
            ]
            batch_results = await asyncio.gather(*tasks)
            elapsed = time.perf_counter() - start
            
            per_search_time = elapsed / batch_size
            results[batch_size] = {
                'total_time': elapsed,
                'per_search': per_search_time,
                'throughput': batch_size / elapsed
            }
        
        # Verify performance targets
        target = performance_config['targets']['vector_search']
        for size, metrics in results.items():
            # Batch operations can be slightly slower per item
            assert metrics['per_search'] < target * 2, (
                f"Batch {size}: {metrics['per_search']:.3f}s per search "
                f"(target: {target * 2}s for batch)"
            )
    
    @pytest.mark.asyncio
    async def test_search_with_filters_performance(
        self,
        search_operations,
        sample_vectors,
        benchmark_timer,
        performance_config
    ):
        """Test performance impact of search filters."""
        query_vector = sample_vectors['query']
        
        # Test different filter complexities
        filters = [
            None,  # No filter
            {'timestamp': {'$gte': time.time() - 86400}},  # Simple filter
            {  # Complex filter
                '$and': [
                    {'timestamp': {'$gte': time.time() - 86400}},
                    {'user_id': {'$in': ['user_1', 'user_2', 'user_3']}},
                    {'message_type': 'text'}
                ]
            }
        ]
        
        results = {}
        for i, filter_query in enumerate(filters):
            filter_name = ['no_filter', 'simple', 'complex'][i]
            
            # Benchmark with filter
            times = []
            for _ in range(5):
                start = time.perf_counter()
                await search_operations.search_similar(
                    collection_name='messages',
                    query_vector=query_vector,
                    limit=10,
                    filter=filter_query
                )
                elapsed = time.perf_counter() - start
                times.append(elapsed)
            
            avg_time = sum(times) / len(times)
            results[filter_name] = avg_time
        
        # Filters should not significantly impact performance
        target = performance_config['targets']['vector_search']
        for filter_type, avg_time in results.items():
            assert avg_time < target * 1.5, (
                f"Search with {filter_type} too slow: {avg_time:.3f}s"
            )
        
        # Complex filters should be < 2x slower than no filter
        if 'no_filter' in results and 'complex' in results:
            ratio = results['complex'] / results['no_filter']
            assert ratio < 2.0, (
                f"Complex filter overhead too high: {ratio:.1f}x slower"
            )
    
    @pytest.mark.asyncio
    async def test_search_result_size_impact(
        self,
        search_operations,
        sample_vectors,
        performance_config
    ):
        """Test performance impact of result set size."""
        query_vector = sample_vectors['query']
        
        result_sizes = [1, 10, 50, 100]
        performance_data = {}
        
        for limit in result_sizes:
            # Measure search time
            times = []
            for _ in range(5):
                start = time.perf_counter()
                results = await search_operations.search_similar(
                    collection_name='messages',
                    query_vector=query_vector,
                    limit=limit
                )
                elapsed = time.perf_counter() - start
                times.append(elapsed)
            
            avg_time = sum(times) / len(times)
            performance_data[limit] = avg_time
        
        # Verify reasonable scaling
        # Time should not scale linearly with result size
        time_ratio = performance_data[100] / performance_data[10]
        assert time_ratio < 3.0, (
            f"Search time scales poorly with result size: {time_ratio:.1f}x "
            f"for 10x more results"
        )
        
        # All should meet base target
        target = performance_config['targets']['vector_search']
        for size, avg_time in performance_data.items():
            # Allow more time for larger result sets
            adjusted_target = target * (1 + size / 100)
            assert avg_time < adjusted_target, (
                f"Search for {size} results too slow: {avg_time:.3f}s"
            )
    
    @pytest.mark.asyncio
    async def test_concurrent_search_performance(
        self,
        search_operations,
        sample_vectors,
        performance_config
    ):
        """Test performance under concurrent search load."""
        query_vectors = [np.random.randn(768) for _ in range(20)]
        
        concurrency_levels = [1, 5, 10]
        results = {}
        
        for concurrency in concurrency_levels:
            # Create concurrent search tasks
            start = time.perf_counter()
            
            # Use semaphore to limit concurrency
            semaphore = asyncio.Semaphore(concurrency)
            
            async def limited_search(vector):
                async with semaphore:
                    return await search_operations.search_similar(
                        collection_name='messages',
                        query_vector=vector,
                        limit=10
                    )
            
            tasks = [limited_search(vec) for vec in query_vectors]
            await asyncio.gather(*tasks)
            
            elapsed = time.perf_counter() - start
            
            results[concurrency] = {
                'total_time': elapsed,
                'queries_per_second': len(query_vectors) / elapsed,
                'avg_latency': elapsed / len(query_vectors)
            }
        
        # Verify concurrent performance
        # Higher concurrency should improve throughput
        assert results[10]['queries_per_second'] > results[1]['queries_per_second'], (
            "Concurrent searches should improve throughput"
        )
        
        # Average latency should remain reasonable
        target = performance_config['targets']['vector_search']
        for conc, metrics in results.items():
            # Allow some overhead for concurrency
            assert metrics['avg_latency'] < target * 3, (
                f"Concurrent search latency too high at concurrency={conc}: "
                f"{metrics['avg_latency']:.3f}s"
            )
    
    @pytest.mark.regression
    @pytest.mark.asyncio
    async def test_search_performance_regression(
        self,
        search_operations,
        sample_vectors,
        baseline_manager
    ):
        """Test for performance regression in vector search."""
        test_name = "vector_search_standard"
        query_vector = sample_vectors['query']
        
        # Run benchmark
        times = []
        for _ in range(10):
            start = time.perf_counter()
            await search_operations.search_similar(
                collection_name='messages',
                query_vector=query_vector,
                limit=20
            )
            elapsed = time.perf_counter() - start
            times.append(elapsed)
        
        current_metrics = {
            'mean_time': sum(times) / len(times),
            'min_time': min(times),
            'max_time': max(times),
            'p95_time': sorted(times)[int(len(times) * 0.95)]
        }
        
        # Check for regression
        regression_result = baseline_manager.check_regression(
            test_name,
            current_metrics,
            threshold=0.25  # Allow 25% variance for network operations
        )
        
        if regression_result['has_regression']:
            for reg in regression_result['regressions']:
                print(f"REGRESSION: {reg['metric']} degraded by "
                      f"{reg['variance']*100:.1f}%")
        
        # Update baseline
        baseline_manager.update_baseline(test_name, current_metrics)
        
        # Fail if regression detected
        assert not regression_result['has_regression'], (
            "Vector search performance regression detected"
        )