"""Performance test fixtures and configuration.

Provides fixtures for benchmark testing, memory profiling, and load testing.
"""

import json
import os
import pytest
from pathlib import Path
from typing import Any, Dict, Generator
import time
import psutil
import asyncio

from test.utils.performance import (
    PerformanceProfiler,
    AsyncPerformanceProfiler,
    BatchPerformanceAnalyzer,
    ConcurrencyProfiler,
    LoadTestProfiler,
)


# Performance test configuration
PERFORMANCE_CONFIG = {
    'targets': {
        'message_embedding': 2.0,  # seconds per message
        'vector_search': 0.1,  # seconds per search
        'database_query': 0.5,  # seconds for complex query
        'graph_init': 3.0,  # seconds for 3D graph initialization
        'memory_limit': 500,  # MB for 1000 messages
    },
    'load_test': {
        'concurrent_users': 100,
        'duration_seconds': 60,
        'success_rate_threshold': 0.95,
    },
    'benchmark': {
        'warmup_rounds': 3,
        'benchmark_rounds': 10,
        'min_rounds': 5,
    }
}


@pytest.fixture(scope='session')
def performance_config() -> Dict[str, Any]:
    """Provide performance test configuration."""
    return PERFORMANCE_CONFIG


@pytest.fixture
def performance_profiler() -> Generator[PerformanceProfiler, None, None]:
    """Provide performance profiler for tests."""
    profiler = PerformanceProfiler(sample_interval=0.05)
    yield profiler


@pytest.fixture
async def async_performance_profiler() -> AsyncPerformanceProfiler:
    """Provide async performance profiler."""
    return AsyncPerformanceProfiler(sample_interval=0.05)


@pytest.fixture(scope='session')
def baseline_file() -> Path:
    """Path to performance baseline file."""
    baseline_path = Path(__file__).parent / 'regression' / 'baselines.json'
    baseline_path.parent.mkdir(exist_ok=True)
    return baseline_path


@pytest.fixture
def baseline_manager(baseline_file: Path):
    """Manage performance baselines for regression detection."""
    
    class BaselineManager:
        def __init__(self, filepath: Path):
            self.filepath = filepath
            self.baselines = self._load_baselines()
        
        def _load_baselines(self) -> Dict[str, Any]:
            """Load existing baselines or create empty dict."""
            if self.filepath.exists():
                with open(self.filepath, 'r') as f:
                    return json.load(f)
            return {}
        
        def save_baselines(self):
            """Save baselines to file."""
            with open(self.filepath, 'w') as f:
                json.dump(self.baselines, f, indent=2)
        
        def update_baseline(self, test_name: str, metrics: Dict[str, float]):
            """Update baseline for a test."""
            if test_name not in self.baselines:
                self.baselines[test_name] = {
                    'metrics': metrics,
                    'history': [],
                    'updated_at': time.time()
                }
            else:
                # Keep history of last 10 runs
                self.baselines[test_name]['history'].append(metrics)
                if len(self.baselines[test_name]['history']) > 10:
                    self.baselines[test_name]['history'].pop(0)
                
                # Update baseline with average of recent runs
                self.baselines[test_name]['metrics'] = self._calculate_baseline(
                    self.baselines[test_name]['history']
                )
                self.baselines[test_name]['updated_at'] = time.time()
            
            self.save_baselines()
        
        def _calculate_baseline(self, history: list) -> Dict[str, float]:
            """Calculate baseline from historical data."""
            if not history:
                return {}
            
            baseline = {}
            keys = history[0].keys()
            
            for key in keys:
                values = [h[key] for h in history if key in h]
                if values:
                    # Use median for more stable baseline
                    sorted_values = sorted(values)
                    mid = len(sorted_values) // 2
                    if len(sorted_values) % 2 == 0:
                        baseline[key] = (sorted_values[mid-1] + sorted_values[mid]) / 2
                    else:
                        baseline[key] = sorted_values[mid]
            
            return baseline
        
        def check_regression(
            self, 
            test_name: str, 
            current_metrics: Dict[str, float],
            threshold: float = 0.2
        ) -> Dict[str, Any]:
            """Check if current metrics show regression.
            
            Args:
                test_name: Name of the test
                current_metrics: Current performance metrics
                threshold: Acceptable variance (0.2 = 20% slower is acceptable)
            
            Returns:
                Dict with regression detection results
            """
            if test_name not in self.baselines:
                return {
                    'has_regression': False,
                    'reason': 'No baseline available',
                    'metrics': current_metrics
                }
            
            baseline = self.baselines[test_name]['metrics']
            regressions = []
            
            for metric, current_value in current_metrics.items():
                if metric in baseline:
                    baseline_value = baseline[metric]
                    if baseline_value > 0:  # Avoid division by zero
                        variance = (current_value - baseline_value) / baseline_value
                        if variance > threshold:
                            regressions.append({
                                'metric': metric,
                                'baseline': baseline_value,
                                'current': current_value,
                                'variance': variance
                            })
            
            return {
                'has_regression': len(regressions) > 0,
                'regressions': regressions,
                'metrics': current_metrics
            }
    
    return BaselineManager(baseline_file)


@pytest.fixture
def memory_tracker():
    """Track memory usage during tests."""
    
    class MemoryTracker:
        def __init__(self):
            self.process = psutil.Process(os.getpid())
            self.initial_memory = None
            self.peak_memory = 0
            self.samples = []
        
        def start(self):
            """Start memory tracking."""
            self.initial_memory = self.get_memory_mb()
            self.peak_memory = self.initial_memory
            self.samples = [self.initial_memory]
        
        def sample(self):
            """Take a memory sample."""
            current = self.get_memory_mb()
            self.samples.append(current)
            self.peak_memory = max(self.peak_memory, current)
            return current
        
        def get_memory_mb(self) -> float:
            """Get current memory usage in MB."""
            return self.process.memory_info().rss / 1024 / 1024
        
        def get_stats(self) -> Dict[str, float]:
            """Get memory statistics."""
            if not self.samples:
                return {}
            
            return {
                'initial_mb': self.initial_memory,
                'current_mb': self.get_memory_mb(),
                'peak_mb': self.peak_memory,
                'delta_mb': self.get_memory_mb() - self.initial_memory,
                'average_mb': sum(self.samples) / len(self.samples),
                'samples': len(self.samples)
            }
        
        def __enter__(self):
            self.start()
            return self
        
        def __exit__(self, exc_type, exc_val, exc_tb):
            self.sample()
    
    return MemoryTracker()


@pytest.fixture
def batch_analyzer() -> BatchPerformanceAnalyzer:
    """Provide batch performance analyzer."""
    return BatchPerformanceAnalyzer()


@pytest.fixture
def concurrency_profiler() -> ConcurrencyProfiler:
    """Provide concurrency profiler for load testing."""
    return ConcurrencyProfiler(max_workers=10)


@pytest.fixture
def load_test_profiler() -> LoadTestProfiler:
    """Provide load test profiler."""
    return LoadTestProfiler(duration_seconds=30)


@pytest.fixture
def benchmark_timer():
    """Simple benchmark timer for quick measurements."""
    
    class BenchmarkTimer:
        def __init__(self):
            self.times = []
        
        def time(self, func, *args, **kwargs):
            """Time a function execution."""
            start = time.perf_counter()
            result = func(*args, **kwargs)
            elapsed = time.perf_counter() - start
            self.times.append(elapsed)
            return result, elapsed
        
        async def async_time(self, func, *args, **kwargs):
            """Time an async function execution."""
            start = time.perf_counter()
            result = await func(*args, **kwargs)
            elapsed = time.perf_counter() - start
            self.times.append(elapsed)
            return result, elapsed
        
        def get_stats(self) -> Dict[str, float]:
            """Get timing statistics."""
            if not self.times:
                return {}
            
            sorted_times = sorted(self.times)
            return {
                'mean': sum(self.times) / len(self.times),
                'min': min(self.times),
                'max': max(self.times),
                'median': sorted_times[len(sorted_times) // 2],
                'total': sum(self.times),
                'count': len(self.times)
            }
    
    return BenchmarkTimer()


# Mark for performance tests
def pytest_configure(config):
    """Register custom markers."""
    config.addinivalue_line(
        "markers", 
        "performance: mark test as performance test"
    )
    config.addinivalue_line(
        "markers",
        "benchmark: mark test as benchmark test"
    )
    config.addinivalue_line(
        "markers",
        "memory: mark test as memory test"
    )
    config.addinivalue_line(
        "markers",
        "load: mark test as load test"
    )
    config.addinivalue_line(
        "markers",
        "regression: mark test for regression detection"
    )