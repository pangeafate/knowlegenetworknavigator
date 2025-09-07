"""Concurrent operations load testing.

Tests system behavior under concurrent user load.
Performance target: 100 concurrent users with >95% success rate.
"""

import pytest
import asyncio
import time
import random
from typing import List, Dict, Any
from unittest.mock import MagicMock, AsyncMock
import numpy as np
from dataclasses import dataclass

from test.utils.performance import (
    ConcurrencyProfiler,
    LoadTestProfiler,
    AsyncPerformanceProfiler
)


@dataclass
class LoadTestResult:
    """Container for load test results."""
    total_requests: int
    successful_requests: int
    failed_requests: int
    average_response_time: float
    min_response_time: float
    max_response_time: float
    percentile_95: float
    requests_per_second: float
    error_rate: float
    duration: float


class MockSystem:
    """Mock system for load testing."""
    
    def __init__(self, failure_rate: float = 0.01):
        self.failure_rate = failure_rate
        self.request_count = 0
        self.lock = asyncio.Lock()
    
    async def process_embedding_request(self, text: str) -> np.ndarray:
        """Simulate embedding generation."""
        async with self.lock:
            self.request_count += 1
        
        # Simulate variable processing time
        processing_time = random.uniform(0.01, 0.05)
        await asyncio.sleep(processing_time)
        
        # Simulate occasional failures
        if random.random() < self.failure_rate:
            raise RuntimeError("Simulated processing failure")
        
        return np.random.randn(768)
    
    async def search_vectors(self, query: np.ndarray, limit: int = 10) -> List[Dict]:
        """Simulate vector search."""
        # Simulate search time
        search_time = random.uniform(0.005, 0.02)
        await asyncio.sleep(search_time)
        
        if random.random() < self.failure_rate:
            raise RuntimeError("Search service unavailable")
        
        return [
            {'id': f'doc_{i}', 'score': 0.9 - i * 0.01}
            for i in range(limit)
        ]
    
    async def query_database(self, query: str) -> List[Dict]:
        """Simulate database query."""
        # Simulate query time based on complexity
        if 'JOIN' in query:
            query_time = random.uniform(0.02, 0.1)
        else:
            query_time = random.uniform(0.005, 0.02)
        
        await asyncio.sleep(query_time)
        
        if random.random() < self.failure_rate:
            raise RuntimeError("Database connection error")
        
        return [{'id': i, 'data': f'row_{i}'} for i in range(10)]


@pytest.mark.load
@pytest.mark.performance
class TestConcurrentOperations:
    """Test system performance under concurrent load."""
    
    @pytest.mark.asyncio
    async def test_concurrent_embedding_generation(
        self,
        concurrency_profiler,
        performance_config
    ):
        """Test concurrent embedding generation performance."""
        system = MockSystem(failure_rate=0.02)
        
        async def generate_embedding():
            text = f"Test message {random.randint(1, 1000)}"
            return await system.process_embedding_request(text)
        
        # Test different concurrency levels
        results = await concurrency_profiler.profile_concurrent_operation(
            generate_embedding,
            concurrency_levels=[10, 50, 100]
        )
        
        # Verify performance at each level
        for concurrency, metrics in results.items():
            # Check execution time scales appropriately
            if concurrency <= 50:
                assert metrics.execution_time < 10, (
                    f"Concurrent embedding too slow at concurrency={concurrency}"
                )
            
            # Memory should not explode
            assert metrics.peak_memory_mb < 500, (
                f"Memory usage too high: {metrics.peak_memory_mb:.1f}MB"
            )
    
    @pytest.mark.asyncio
    async def test_mixed_operation_load(
        self,
        performance_config
    ):
        """Test system under mixed operation load."""
        system = MockSystem(failure_rate=0.01)
        
        async def user_scenario():
            """Simulate a typical user interaction."""
            results = {}
            
            try:
                # Generate embedding
                text = f"User query {random.randint(1, 100)}"
                embedding = await system.process_embedding_request(text)
                results['embedding'] = True
                
                # Perform search
                search_results = await system.search_vectors(embedding, limit=20)
                results['search'] = True
                
                # Query database
                query = "SELECT * FROM messages WHERE user_id = ?"
                db_results = await system.query_database(query)
                results['database'] = True
                
                return results
            except Exception as e:
                results['error'] = str(e)
                return results
        
        # Run load test
        num_users = 100
        duration = 10  # seconds
        
        start_time = time.time()
        completed_scenarios = []
        errors = []
        
        async def run_user(user_id: int):
            """Run scenarios for a single user."""
            while time.time() - start_time < duration:
                scenario_start = time.time()
                result = await user_scenario()
                scenario_time = time.time() - scenario_start
                
                if 'error' in result:
                    errors.append(result['error'])
                else:
                    completed_scenarios.append(scenario_time)
                
                # Small delay between scenarios
                await asyncio.sleep(random.uniform(0.1, 0.5))
        
        # Launch concurrent users
        tasks = [run_user(i) for i in range(num_users)]
        await asyncio.gather(*tasks, return_exceptions=True)
        
        # Calculate metrics
        success_rate = len(completed_scenarios) / (len(completed_scenarios) + len(errors))
        avg_response_time = sum(completed_scenarios) / len(completed_scenarios) if completed_scenarios else 0
        
        # Verify performance
        target_success_rate = performance_config['load_test']['success_rate_threshold']
        assert success_rate >= target_success_rate, (
            f"Success rate too low: {success_rate:.2%} (target: {target_success_rate:.0%})"
        )
        
        assert avg_response_time < 1.0, (
            f"Average response time too high: {avg_response_time:.3f}s"
        )
    
    @pytest.mark.asyncio
    async def test_sustained_load(
        self,
        load_test_profiler,
        performance_config
    ):
        """Test system under sustained load over time."""
        system = MockSystem(failure_rate=0.005)
        
        async def operation():
            """Single operation to test."""
            text = f"Message {random.randint(1, 1000)}"
            return await system.process_embedding_request(text)
        
        # Run sustained load test
        results = await load_test_profiler.run_load_test(
            operation,
            operations_per_second=50
        )
        
        # Verify sustained performance
        assert results['error_rate'] < 0.05, (
            f"Error rate too high under sustained load: {results['error_rate']:.2%}"
        )
        
        assert results['average_response_time'] < 0.5, (
            f"Response time degraded under load: {results['average_response_time']:.3f}s"
        )
        
        # System should maintain throughput
        expected_ops = 50 * results['duration']
        actual_ops = results['total_operations']
        throughput_ratio = actual_ops / expected_ops
        
        assert throughput_ratio > 0.9, (
            f"Throughput degraded: {throughput_ratio:.1%} of target"
        )
    
    @pytest.mark.asyncio
    async def test_spike_load_handling(self):
        """Test system response to sudden load spikes."""
        system = MockSystem(failure_rate=0.01)
        
        async def operation():
            return await system.search_vectors(np.random.randn(768))
        
        # Normal load
        normal_load = 10
        spike_load = 100
        
        results = {
            'normal_before': [],
            'spike': [],
            'normal_after': []
        }
        
        # Phase 1: Normal load
        for _ in range(20):
            start = time.perf_counter()
            tasks = [operation() for _ in range(normal_load)]
            await asyncio.gather(*tasks, return_exceptions=True)
            elapsed = time.perf_counter() - start
            results['normal_before'].append(elapsed)
            await asyncio.sleep(0.1)
        
        # Phase 2: Spike
        for _ in range(10):
            start = time.perf_counter()
            tasks = [operation() for _ in range(spike_load)]
            await asyncio.gather(*tasks, return_exceptions=True)
            elapsed = time.perf_counter() - start
            results['spike'].append(elapsed)
            await asyncio.sleep(0.1)
        
        # Phase 3: Return to normal
        for _ in range(20):
            start = time.perf_counter()
            tasks = [operation() for _ in range(normal_load)]
            await asyncio.gather(*tasks, return_exceptions=True)
            elapsed = time.perf_counter() - start
            results['normal_after'].append(elapsed)
            await asyncio.sleep(0.1)
        
        # Analyze results
        avg_normal_before = sum(results['normal_before']) / len(results['normal_before'])
        avg_spike = sum(results['spike']) / len(results['spike'])
        avg_normal_after = sum(results['normal_after']) / len(results['normal_after'])
        
        # System should handle spike (maybe slower but not fail)
        assert avg_spike < avg_normal_before * 15, (
            f"Spike handling too slow: {avg_spike/avg_normal_before:.1f}x normal"
        )
        
        # System should recover after spike
        assert avg_normal_after < avg_normal_before * 1.5, (
            f"System didn't recover after spike: {avg_normal_after:.3f}s vs {avg_normal_before:.3f}s"
        )
    
    @pytest.mark.asyncio
    async def test_connection_pool_saturation(self):
        """Test behavior when connection pools are saturated."""
        
        class MockConnectionPool:
            def __init__(self, max_connections: int = 10):
                self.semaphore = asyncio.Semaphore(max_connections)
                self.active_connections = 0
                self.max_active = 0
                self.wait_times = []
            
            async def execute(self, operation):
                wait_start = time.perf_counter()
                async with self.semaphore:
                    wait_time = time.perf_counter() - wait_start
                    self.wait_times.append(wait_time)
                    
                    self.active_connections += 1
                    self.max_active = max(self.max_active, self.active_connections)
                    
                    try:
                        # Simulate operation
                        await asyncio.sleep(random.uniform(0.01, 0.05))
                        return await operation()
                    finally:
                        self.active_connections -= 1
        
        pool = MockConnectionPool(max_connections=20)
        
        async def db_operation():
            return {'result': 'success'}
        
        # Create more concurrent requests than pool size
        num_requests = 100
        
        async def make_request():
            return await pool.execute(db_operation)
        
        start = time.perf_counter()
        tasks = [make_request() for _ in range(num_requests)]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        total_time = time.perf_counter() - start
        
        # Check results
        errors = [r for r in results if isinstance(r, Exception)]
        assert len(errors) == 0, f"Errors during pool saturation: {len(errors)}"
        
        # Analyze wait times
        avg_wait = sum(pool.wait_times) / len(pool.wait_times)
        max_wait = max(pool.wait_times)
        
        assert avg_wait < 1.0, f"Average wait time too high: {avg_wait:.3f}s"
        assert max_wait < 5.0, f"Max wait time too high: {max_wait:.3f}s"
        
        # Pool should have been fully utilized
        assert pool.max_active == 20, f"Pool not fully utilized: {pool.max_active}/20"
    
    @pytest.mark.asyncio
    async def test_graceful_degradation(self, performance_config):
        """Test system degrades gracefully under extreme load."""
        system = MockSystem(failure_rate=0.0)  # No random failures
        
        # Track metrics at different load levels
        load_levels = [10, 50, 100, 200, 500]
        metrics = {}
        
        for load in load_levels:
            async def operation():
                return await system.process_embedding_request("test")
            
            # Measure performance at this load level
            start = time.perf_counter()
            tasks = [operation() for _ in range(load)]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            elapsed = time.perf_counter() - start
            
            errors = [r for r in results if isinstance(r, Exception)]
            success_rate = (load - len(errors)) / load
            
            metrics[load] = {
                'total_time': elapsed,
                'throughput': load / elapsed,
                'success_rate': success_rate,
                'avg_latency': elapsed / load
            }
        
        # Verify graceful degradation
        # Throughput should increase with load (up to a point)
        assert metrics[100]['throughput'] > metrics[10]['throughput'], (
            "Throughput should improve with moderate load increase"
        )
        
        # But latency should not explode
        latency_ratio = metrics[500]['avg_latency'] / metrics[10]['avg_latency']
        assert latency_ratio < 100, (
            f"Latency explosion under load: {latency_ratio:.1f}x"
        )
        
        # Success rate should remain high even under extreme load
        for load, m in metrics.items():
            min_success_rate = 0.9 if load <= 200 else 0.7
            assert m['success_rate'] >= min_success_rate, (
                f"Success rate too low at load={load}: {m['success_rate']:.2%}"
            )