"""Performance testing utilities for monitoring test execution."""

import asyncio
import gc
import os
import psutil
import time
from contextlib import contextmanager, asynccontextmanager
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union, Callable
import threading
from collections import defaultdict


@dataclass
class PerformanceMetrics:
    """Container for performance measurement data."""
    
    execution_time: float = 0.0
    memory_usage_mb: float = 0.0
    peak_memory_mb: float = 0.0
    cpu_percent: float = 0.0
    io_operations: int = 0
    context_switches: int = 0
    garbage_collections: Dict[str, int] = field(default_factory=lambda: {"gen0": 0, "gen1": 0, "gen2": 0})
    custom_metrics: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert metrics to dictionary."""
        return {
            "execution_time": self.execution_time,
            "memory_usage_mb": self.memory_usage_mb,
            "peak_memory_mb": self.peak_memory_mb,
            "cpu_percent": self.cpu_percent,
            "io_operations": self.io_operations,
            "context_switches": self.context_switches,
            "garbage_collections": self.garbage_collections,
            "custom_metrics": self.custom_metrics
        }


class PerformanceProfiler:
    """Comprehensive performance profiler for tests."""
    
    def __init__(self, sample_interval: float = 0.1):
        """Initialize profiler.
        
        Args:
            sample_interval: How often to sample metrics (seconds)
        """
        self.sample_interval = sample_interval
        self.process = psutil.Process(os.getpid())
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
        self.initial_memory: Optional[float] = None
        self.peak_memory: float = 0.0
        self.cpu_samples: List[float] = []
        self.memory_samples: List[float] = []
        self.initial_gc_stats: Optional[Dict[str, int]] = None
        self.initial_io_stats: Optional[Any] = None
        self.sampling_thread: Optional[threading.Thread] = None
        self.sampling_active: bool = False
        
    def start(self):
        """Start performance monitoring."""
        gc.collect()  # Clean up before starting
        
        self.start_time = time.perf_counter()
        self.initial_memory = self._get_memory_usage()
        self.peak_memory = self.initial_memory
        self.initial_gc_stats = self._get_gc_stats()
        try:
            self.initial_io_stats = self.process.io_counters()
        except AttributeError:
            # io_counters not available on some platforms (e.g., macOS)
            self.initial_io_stats = None
        
        # Start background sampling
        self.sampling_active = True
        self.sampling_thread = threading.Thread(target=self._sample_metrics, daemon=True)
        self.sampling_thread.start()
        
    def stop(self) -> PerformanceMetrics:
        """Stop monitoring and return metrics."""
        self.end_time = time.perf_counter()
        self.sampling_active = False
        
        if self.sampling_thread:
            self.sampling_thread.join(timeout=1.0)
        
        execution_time = self.end_time - (self.start_time or 0)
        current_memory = self._get_memory_usage()
        
        # Calculate garbage collection activity
        gc_stats = self._get_gc_stats()
        gc_activity = {
            f"gen{i}": gc_stats[f"gen{i}"] - self.initial_gc_stats.get(f"gen{i}", 0)
            for i in range(3)
        }
        
        # Calculate I/O activity
        io_operations = 0
        if self.initial_io_stats is not None:
            try:
                io_stats = self.process.io_counters()
                io_operations = (
                    (io_stats.read_count - self.initial_io_stats.read_count) +
                    (io_stats.write_count - self.initial_io_stats.write_count)
                )
            except AttributeError:
                # io_counters not available on some platforms
                io_operations = 0
        
        return PerformanceMetrics(
            execution_time=execution_time,
            memory_usage_mb=current_memory - (self.initial_memory or 0),
            peak_memory_mb=self.peak_memory,
            cpu_percent=sum(self.cpu_samples) / len(self.cpu_samples) if self.cpu_samples else 0.0,
            io_operations=io_operations,
            context_switches=0,  # Would need more complex tracking
            garbage_collections=gc_activity
        )
        
    def _sample_metrics(self):
        """Background thread for sampling metrics."""
        while self.sampling_active:
            try:
                # Sample CPU usage
                cpu_percent = self.process.cpu_percent()
                self.cpu_samples.append(cpu_percent)
                
                # Sample memory usage
                memory_mb = self._get_memory_usage()
                self.memory_samples.append(memory_mb)
                self.peak_memory = max(self.peak_memory, memory_mb)
                
                time.sleep(self.sample_interval)
            except Exception:
                break  # Process might have ended or other issues
                
    def _get_memory_usage(self) -> float:
        """Get current memory usage in MB."""
        memory_info = self.process.memory_info()
        return memory_info.rss / 1024 / 1024  # Convert to MB
        
    def _get_gc_stats(self) -> Dict[str, int]:
        """Get garbage collection statistics."""
        return {f"gen{i}": gc.get_count()[i] for i in range(3)}


@contextmanager
def performance_monitor(sample_interval: float = 0.1):
    """Context manager for performance monitoring.
    
    Usage:
        with performance_monitor() as metrics:
            # Your code here
            pass
        print(f"Execution took {metrics.execution_time:.4f}s")
    """
    profiler = PerformanceProfiler(sample_interval)
    profiler.start()
    try:
        yield profiler
    finally:
        metrics = profiler.stop()
        # Store metrics in profiler for access outside context
        profiler.metrics = metrics


def memory_usage_tracker():
    """Decorator to track memory usage of test functions."""
    def decorator(func: Callable) -> Callable:
        def wrapper(*args, **kwargs):
            with performance_monitor() as profiler:
                result = func(*args, **kwargs)
            
            metrics = profiler.metrics
            print(f"\n{func.__name__} Performance Metrics:")
            print(f"  Execution time: {metrics.execution_time:.4f}s")
            print(f"  Memory usage: {metrics.memory_usage_mb:.2f}MB")
            print(f"  Peak memory: {metrics.peak_memory_mb:.2f}MB")
            print(f"  CPU average: {metrics.cpu_percent:.1f}%")
            
            return result
        return wrapper
    return decorator


class AsyncPerformanceProfiler:
    """Async version of performance profiler."""
    
    def __init__(self, sample_interval: float = 0.1):
        self.sample_interval = sample_interval
        self.profiler = PerformanceProfiler(sample_interval)
        self.sampling_task: Optional[asyncio.Task] = None
        
    async def start(self):
        """Start async performance monitoring."""
        self.profiler.start()
        self.sampling_task = asyncio.create_task(self._async_sample_metrics())
        
    async def stop(self) -> PerformanceMetrics:
        """Stop monitoring and return metrics."""
        if self.sampling_task:
            self.sampling_task.cancel()
            try:
                await self.sampling_task
            except asyncio.CancelledError:
                pass
                
        return self.profiler.stop()
        
    async def _async_sample_metrics(self):
        """Async background task for sampling metrics."""
        try:
            while True:
                await asyncio.sleep(self.sample_interval)
                # Additional async-specific metrics could go here
        except asyncio.CancelledError:
            pass


@asynccontextmanager
async def async_performance_monitor(sample_interval: float = 0.1):
    """Async context manager for performance monitoring.
    
    Usage:
        async with async_performance_monitor() as profiler:
            await some_async_operation()
        metrics = await profiler.stop()
    """
    profiler = AsyncPerformanceProfiler(sample_interval)
    await profiler.start()
    try:
        yield profiler
    finally:
        metrics = await profiler.stop()
        profiler.metrics = metrics


def async_performance_tracker():
    """Decorator to track performance of async test functions."""
    def decorator(func: Callable) -> Callable:
        async def wrapper(*args, **kwargs):
            async with async_performance_monitor() as profiler:
                result = await func(*args, **kwargs)
            
            metrics = profiler.metrics
            print(f"\n{func.__name__} Async Performance Metrics:")
            print(f"  Execution time: {metrics.execution_time:.4f}s")
            print(f"  Memory usage: {metrics.memory_usage_mb:.2f}MB")
            print(f"  Peak memory: {metrics.peak_memory_mb:.2f}MB")
            print(f"  CPU average: {metrics.cpu_percent:.1f}%")
            
            return result
        return wrapper
    return decorator


class BatchPerformanceAnalyzer:
    """Analyze performance across multiple test runs."""
    
    def __init__(self):
        self.measurements: List[PerformanceMetrics] = []
        self.test_names: List[str] = []
        
    def add_measurement(self, metrics: PerformanceMetrics, test_name: str):
        """Add a performance measurement."""
        self.measurements.append(metrics)
        self.test_names.append(test_name)
        
    def get_summary(self) -> Dict[str, Any]:
        """Get performance summary statistics."""
        if not self.measurements:
            return {}
            
        execution_times = [m.execution_time for m in self.measurements]
        memory_usages = [m.memory_usage_mb for m in self.measurements]
        cpu_percentages = [m.cpu_percent for m in self.measurements]
        
        return {
            "total_tests": len(self.measurements),
            "execution_time": {
                "total": sum(execution_times),
                "average": sum(execution_times) / len(execution_times),
                "min": min(execution_times),
                "max": max(execution_times),
            },
            "memory_usage": {
                "average": sum(memory_usages) / len(memory_usages),
                "min": min(memory_usages),
                "max": max(memory_usages),
                "total_peak": sum(m.peak_memory_mb for m in self.measurements)
            },
            "cpu_usage": {
                "average": sum(cpu_percentages) / len(cpu_percentages),
                "min": min(cpu_percentages),
                "max": max(cpu_percentages)
            }
        }
        
    def get_slowest_tests(self, count: int = 5) -> List[tuple]:
        """Get the slowest test runs."""
        test_times = list(zip(self.test_names, [m.execution_time for m in self.measurements]))
        return sorted(test_times, key=lambda x: x[1], reverse=True)[:count]
        
    def get_memory_intensive_tests(self, count: int = 5) -> List[tuple]:
        """Get the most memory-intensive test runs."""
        test_memory = list(zip(self.test_names, [m.peak_memory_mb for m in self.measurements]))
        return sorted(test_memory, key=lambda x: x[1], reverse=True)[:count]


class ConcurrencyProfiler:
    """Profile performance under concurrent load."""
    
    def __init__(self, max_workers: int = 10):
        self.max_workers = max_workers
        self.results: List[PerformanceMetrics] = []
        
    async def profile_concurrent_operation(
        self, 
        operation: Callable,
        concurrency_levels: List[int] = None
    ) -> Dict[int, PerformanceMetrics]:
        """Profile operation under different concurrency levels.
        
        Args:
            operation: Async operation to profile
            concurrency_levels: List of concurrency levels to test
            
        Returns:
            Dict mapping concurrency level to performance metrics
        """
        if concurrency_levels is None:
            concurrency_levels = [1, 2, 5, 10]
            
        results = {}
        
        for concurrency in concurrency_levels:
            print(f"Testing concurrency level: {concurrency}")
            
            async with async_performance_monitor() as profiler:
                # Create semaphore to limit concurrency
                semaphore = asyncio.Semaphore(concurrency)
                
                async def limited_operation():
                    async with semaphore:
                        return await operation()
                
                # Run operations concurrently
                tasks = [limited_operation() for _ in range(concurrency * 2)]
                await asyncio.gather(*tasks)
                
            results[concurrency] = profiler.metrics
            
        return results


class LoadTestProfiler:
    """Profile system behavior under sustained load."""
    
    def __init__(self, duration_seconds: int = 30):
        self.duration = duration_seconds
        self.operation_count = 0
        self.error_count = 0
        self.response_times: List[float] = []
        
    async def run_load_test(
        self, 
        operation: Callable,
        operations_per_second: int = 10
    ) -> Dict[str, Any]:
        """Run load test on operation.
        
        Args:
            operation: Async operation to test
            operations_per_second: Target operations per second
            
        Returns:
            Load test results
        """
        start_time = time.time()
        end_time = start_time + self.duration
        
        interval = 1.0 / operations_per_second
        
        async with async_performance_monitor() as profiler:
            while time.time() < end_time:
                operation_start = time.time()
                
                try:
                    await operation()
                    self.operation_count += 1
                    
                    operation_time = time.time() - operation_start
                    self.response_times.append(operation_time)
                    
                except Exception:
                    self.error_count += 1
                
                # Wait until next operation time
                elapsed = time.time() - operation_start
                if elapsed < interval:
                    await asyncio.sleep(interval - elapsed)
        
        metrics = profiler.metrics
        
        return {
            "duration": self.duration,
            "total_operations": self.operation_count,
            "operations_per_second": self.operation_count / self.duration,
            "error_rate": self.error_count / (self.operation_count + self.error_count),
            "average_response_time": sum(self.response_times) / len(self.response_times),
            "min_response_time": min(self.response_times) if self.response_times else 0,
            "max_response_time": max(self.response_times) if self.response_times else 0,
            "system_metrics": metrics.to_dict()
        }


# Convenience functions
def measure_execution_time(func: Callable) -> tuple:
    """Measure execution time of a function.
    
    Returns:
        Tuple of (result, execution_time)
    """
    start_time = time.perf_counter()
    result = func()
    execution_time = time.perf_counter() - start_time
    return result, execution_time


async def measure_async_execution_time(func: Callable) -> tuple:
    """Measure execution time of an async function.
    
    Returns:
        Tuple of (result, execution_time)
    """
    start_time = time.perf_counter()
    result = await func()
    execution_time = time.perf_counter() - start_time
    return result, execution_time


def compare_performance(
    functions: List[Callable],
    names: List[str] = None,
    iterations: int = 100
) -> Dict[str, Any]:
    """Compare performance of multiple functions.
    
    Args:
        functions: List of functions to compare
        names: Names for the functions (optional)
        iterations: Number of iterations per function
        
    Returns:
        Performance comparison results
    """
    if names is None:
        names = [f"function_{i}" for i in range(len(functions))]
    
    results = {}
    
    for func, name in zip(functions, names):
        times = []
        
        for _ in range(iterations):
            _, exec_time = measure_execution_time(func)
            times.append(exec_time)
        
        results[name] = {
            "average_time": sum(times) / len(times),
            "min_time": min(times),
            "max_time": max(times),
            "total_time": sum(times)
        }
    
    return results