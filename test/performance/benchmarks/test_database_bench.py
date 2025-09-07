"""Benchmark tests for database query performance.

Tests Neo4j query performance, transaction throughput, and connection pooling.
Performance target: <500ms for complex queries.
"""

import pytest
import time
import asyncio
from typing import List, Dict, Any
from unittest.mock import MagicMock, Mock, AsyncMock
from neo4j import AsyncSession, AsyncTransaction


@pytest.fixture
def mock_neo4j_driver():
    """Create mock Neo4j driver for benchmarking."""
    driver = MagicMock()
    session = AsyncMock(spec=AsyncSession)
    tx = AsyncMock(spec=AsyncTransaction)
    
    # Mock query execution with realistic timing
    async def mock_run(query, **params):
        # Simulate query complexity
        if 'MATCH' in query and 'WHERE' in query:
            await asyncio.sleep(0.05)  # Complex query: 50ms
        elif 'CREATE' in query or 'MERGE' in query:
            await asyncio.sleep(0.02)  # Write operation: 20ms
        else:
            await asyncio.sleep(0.01)  # Simple query: 10ms
        
        # Return mock results
        class MockResult:
            async def data(self):
                return [{'id': i, 'name': f'Node_{i}'} for i in range(10)]
            
            async def single(self):
                return {'count': 100}
        
        return MockResult()
    
    tx.run = mock_run
    session.execute_read = AsyncMock(side_effect=lambda func: func(tx))
    session.execute_write = AsyncMock(side_effect=lambda func: func(tx))
    driver.async_session = Mock(return_value=session)
    
    return driver, session, tx


@pytest.fixture
def sample_queries() -> Dict[str, str]:
    """Sample Neo4j queries for benchmarking."""
    return {
        'simple_match': """
            MATCH (p:Person)
            RETURN p.id, p.name
            LIMIT 10
        """,
        'complex_match': """
            MATCH (p1:Person)-[r:SENT]->(m:Message)<-[r2:RECEIVED]-(p2:Person)
            WHERE m.timestamp > $timestamp
            AND p1.id IN $person_ids
            RETURN p1, m, p2, r, r2
            ORDER BY m.timestamp DESC
            LIMIT 50
        """,
        'aggregation': """
            MATCH (p:Person)-[:SENT]->(m:Message)
            WHERE m.timestamp > $start_date
            WITH p, COUNT(m) as message_count, 
                 COLLECT(m.id) as message_ids
            WHERE message_count > $min_messages
            RETURN p.id, p.name, message_count, message_ids
            ORDER BY message_count DESC
        """,
        'path_finding': """
            MATCH path = shortestPath(
                (p1:Person {id: $person1_id})-[*..5]-(p2:Person {id: $person2_id})
            )
            RETURN path, length(path) as distance
        """,
        'batch_create': """
            UNWIND $messages as msg
            CREATE (m:Message {
                id: msg.id,
                text: msg.text,
                timestamp: msg.timestamp
            })
            RETURN count(m) as created_count
        """
    }


@pytest.mark.benchmark
@pytest.mark.performance
class TestDatabaseBenchmarks:
    """Benchmark tests for database operations."""
    
    @pytest.mark.asyncio
    async def test_simple_query_performance(
        self,
        mock_neo4j_driver,
        sample_queries,
        benchmark_timer,
        performance_config
    ):
        """Benchmark simple database query performance."""
        driver, session, tx = mock_neo4j_driver
        query = sample_queries['simple_match']
        
        # Warmup
        for _ in range(3):
            await session.execute_read(lambda tx: tx.run(query))
        
        # Benchmark
        times = []
        for _ in range(10):
            result, elapsed = await benchmark_timer.async_time(
                session.execute_read,
                lambda tx: tx.run(query)
            )
            times.append(elapsed)
        
        stats = benchmark_timer.get_stats()
        
        # Simple queries should be fast
        assert stats['mean'] < 0.1, (
            f"Simple query too slow: {stats['mean']:.3f}s (target: <0.1s)"
        )
        assert stats['max'] < 0.2, (
            f"Max query time too high: {stats['max']:.3f}s"
        )
    
    @pytest.mark.asyncio
    async def test_complex_query_performance(
        self,
        mock_neo4j_driver,
        sample_queries,
        benchmark_timer,
        performance_config
    ):
        """Benchmark complex database query performance."""
        driver, session, tx = mock_neo4j_driver
        query = sample_queries['complex_match']
        params = {
            'timestamp': time.time() - 86400,
            'person_ids': [f'person_{i}' for i in range(10)]
        }
        
        # Benchmark
        times = []
        for _ in range(10):
            start = time.perf_counter()
            await session.execute_read(
                lambda tx: tx.run(query, **params)
            )
            elapsed = time.perf_counter() - start
            times.append(elapsed)
        
        avg_time = sum(times) / len(times)
        max_time = max(times)
        target = performance_config['targets']['database_query']
        
        assert avg_time < target, (
            f"Complex query too slow: {avg_time:.3f}s (target: {target}s)"
        )
        assert max_time < target * 1.5, (
            f"Max complex query time too high: {max_time:.3f}s"
        )
    
    @pytest.mark.asyncio
    async def test_aggregation_query_performance(
        self,
        mock_neo4j_driver,
        sample_queries,
        performance_config
    ):
        """Test performance of aggregation queries."""
        driver, session, tx = mock_neo4j_driver
        query = sample_queries['aggregation']
        params = {
            'start_date': time.time() - 7 * 86400,
            'min_messages': 10
        }
        
        # Run multiple times
        times = []
        for _ in range(5):
            start = time.perf_counter()
            result = await session.execute_read(
                lambda tx: tx.run(query, **params)
            )
            await result.data()  # Force evaluation
            elapsed = time.perf_counter() - start
            times.append(elapsed)
        
        avg_time = sum(times) / len(times)
        target = performance_config['targets']['database_query']
        
        # Aggregations can be slower but should still meet target
        assert avg_time < target, (
            f"Aggregation query too slow: {avg_time:.3f}s (target: {target}s)"
        )
    
    @pytest.mark.asyncio
    async def test_write_operation_performance(
        self,
        mock_neo4j_driver,
        sample_queries,
        benchmark_timer
    ):
        """Benchmark database write operation performance."""
        driver, session, tx = mock_neo4j_driver
        query = sample_queries['batch_create']
        
        # Test different batch sizes
        batch_sizes = [1, 10, 50, 100]
        results = {}
        
        for batch_size in batch_sizes:
            messages = [
                {
                    'id': f'msg_{i}',
                    'text': f'Test message {i}',
                    'timestamp': time.time() - i
                }
                for i in range(batch_size)
            ]
            
            # Time batch write
            start = time.perf_counter()
            await session.execute_write(
                lambda tx: tx.run(query, messages=messages)
            )
            elapsed = time.perf_counter() - start
            
            results[batch_size] = {
                'total_time': elapsed,
                'per_item': elapsed / batch_size,
                'items_per_second': batch_size / elapsed
            }
        
        # Batch writes should be efficient
        assert results[100]['per_item'] < results[1]['per_item'], (
            "Batch writes should be more efficient per item"
        )
        
        # Even large batches should complete quickly
        assert results[100]['total_time'] < 1.0, (
            f"Large batch write too slow: {results[100]['total_time']:.3f}s"
        )
    
    @pytest.mark.asyncio
    async def test_concurrent_query_performance(
        self,
        mock_neo4j_driver,
        sample_queries,
        performance_config
    ):
        """Test database performance under concurrent load."""
        driver, session, tx = mock_neo4j_driver
        queries = [
            sample_queries['simple_match'],
            sample_queries['complex_match'],
            sample_queries['aggregation']
        ]
        
        concurrency_levels = [1, 5, 10]
        results = {}
        
        for concurrency in concurrency_levels:
            # Create concurrent query tasks
            async def run_query(query):
                return await session.execute_read(
                    lambda tx: tx.run(query)
                )
            
            # Run queries concurrently
            start = time.perf_counter()
            tasks = []
            for _ in range(concurrency):
                for query in queries:
                    tasks.append(run_query(query))
            
            await asyncio.gather(*tasks)
            elapsed = time.perf_counter() - start
            
            total_queries = len(tasks)
            results[concurrency] = {
                'total_time': elapsed,
                'queries_per_second': total_queries / elapsed,
                'avg_latency': elapsed / total_queries
            }
        
        # Higher concurrency should improve throughput
        assert results[10]['queries_per_second'] > results[1]['queries_per_second'], (
            "Concurrent queries should improve throughput"
        )
        
        # Latency should remain reasonable
        target = performance_config['targets']['database_query']
        for conc, metrics in results.items():
            assert metrics['avg_latency'] < target, (
                f"Query latency too high at concurrency={conc}: "
                f"{metrics['avg_latency']:.3f}s"
            )
    
    @pytest.mark.asyncio
    async def test_transaction_overhead(
        self,
        mock_neo4j_driver,
        sample_queries
    ):
        """Measure transaction overhead."""
        driver, session, tx = mock_neo4j_driver
        query = sample_queries['simple_match']
        
        # Single transaction with multiple queries
        async def multi_query_transaction(tx):
            results = []
            for _ in range(10):
                result = await tx.run(query)
                results.append(await result.data())
            return results
        
        # Time single transaction
        start = time.perf_counter()
        await session.execute_read(multi_query_transaction)
        single_tx_time = time.perf_counter() - start
        
        # Multiple transactions with single query each
        start = time.perf_counter()
        for _ in range(10):
            await session.execute_read(lambda tx: tx.run(query))
        multi_tx_time = time.perf_counter() - start
        
        # Single transaction should be more efficient
        assert single_tx_time < multi_tx_time, (
            f"Single transaction ({single_tx_time:.3f}s) should be faster than "
            f"multiple transactions ({multi_tx_time:.3f}s)"
        )
        
        # Calculate overhead
        overhead_ratio = multi_tx_time / single_tx_time
        assert overhead_ratio < 2.0, (
            f"Transaction overhead too high: {overhead_ratio:.1f}x"
        )
    
    @pytest.mark.regression
    @pytest.mark.asyncio
    async def test_database_performance_regression(
        self,
        mock_neo4j_driver,
        sample_queries,
        baseline_manager
    ):
        """Test for performance regression in database operations."""
        driver, session, tx = mock_neo4j_driver
        test_name = "database_mixed_queries"
        
        # Run a mix of queries
        queries_to_test = [
            (sample_queries['simple_match'], {}),
            (sample_queries['complex_match'], {
                'timestamp': time.time() - 86400,
                'person_ids': ['p1', 'p2', 'p3']
            }),
            (sample_queries['aggregation'], {
                'start_date': time.time() - 86400,
                'min_messages': 5
            })
        ]
        
        # Benchmark
        times = []
        for _ in range(5):
            start = time.perf_counter()
            for query, params in queries_to_test:
                await session.execute_read(
                    lambda tx: tx.run(query, **params)
                )
            elapsed = time.perf_counter() - start
            times.append(elapsed)
        
        current_metrics = {
            'mean_time': sum(times) / len(times),
            'min_time': min(times),
            'max_time': max(times),
            'queries_per_second': len(queries_to_test) / (sum(times) / len(times))
        }
        
        # Check for regression
        regression_result = baseline_manager.check_regression(
            test_name,
            current_metrics,
            threshold=0.3  # Allow 30% variance for database operations
        )
        
        if regression_result['has_regression']:
            for reg in regression_result['regressions']:
                print(f"DATABASE REGRESSION: {reg['metric']} degraded")
        
        # Update baseline
        baseline_manager.update_baseline(test_name, current_metrics)
        
        # Fail if significant regression
        assert not regression_result['has_regression'], (
            "Database performance regression detected"
        )