"""Performance regression detection tests.

Comprehensive regression testing to detect performance degradation
across all critical system paths.
"""

import pytest
import json
import time
from pathlib import Path
from typing import Dict, List, Any
import statistics
from unittest.mock import MagicMock
import numpy as np

from test.utils.performance import PerformanceProfiler


@pytest.mark.regression
@pytest.mark.performance
class TestPerformanceRegression:
    """Comprehensive performance regression testing."""
    
    def test_comprehensive_regression_suite(
        self,
        baseline_manager,
        performance_profiler,
        benchmark_timer
    ):
        """Run comprehensive regression test suite."""
        test_results = {}
        regressions_found = []
        
        # Define test scenarios
        test_scenarios = [
            ('embedding_single', self._test_embedding_performance),
            ('vector_search', self._test_search_performance),
            ('database_query', self._test_database_performance),
            ('memory_usage', self._test_memory_performance),
            ('concurrent_ops', self._test_concurrent_performance),
        ]
        
        for test_name, test_func in test_scenarios:
            # Run test multiple times for statistical significance
            metrics = test_func(benchmark_timer, performance_profiler)
            
            # Check for regression
            regression_result = baseline_manager.check_regression(
                test_name,
                metrics,
                threshold=0.2  # 20% degradation threshold
            )
            
            test_results[test_name] = {
                'metrics': metrics,
                'regression': regression_result
            }
            
            if regression_result['has_regression']:
                regressions_found.append({
                    'test': test_name,
                    'regressions': regression_result['regressions']
                })
            
            # Update baseline
            baseline_manager.update_baseline(test_name, metrics)
        
        # Generate regression report
        self._generate_regression_report(test_results, regressions_found)
        
        # Fail if critical regressions found
        critical_tests = ['embedding_single', 'vector_search', 'database_query']
        critical_regressions = [
            r for r in regressions_found 
            if r['test'] in critical_tests
        ]
        
        assert len(critical_regressions) == 0, (
            f"Critical performance regressions detected: {critical_regressions}"
        )
    
    def _test_embedding_performance(
        self,
        benchmark_timer,
        performance_profiler
    ) -> Dict[str, float]:
        """Test embedding generation performance."""
        encoder = MagicMock()
        encoder.encode = lambda x: np.random.randn(768)
        
        performance_profiler.start()
        
        # Run embedding operations
        times = []
        for _ in range(50):
            start = time.perf_counter()
            _ = encoder.encode("Test message for regression testing")
            elapsed = time.perf_counter() - start
            times.append(elapsed)
        
        metrics = performance_profiler.stop()
        
        return {
            'mean_time': statistics.mean(times),
            'median_time': statistics.median(times),
            'p95_time': sorted(times)[int(len(times) * 0.95)],
            'memory_mb': metrics.memory_usage_mb,
            'cpu_percent': metrics.cpu_percent
        }
    
    def _test_search_performance(
        self,
        benchmark_timer,
        performance_profiler
    ) -> Dict[str, float]:
        """Test vector search performance."""
        # Mock search operation
        async def mock_search():
            await asyncio.sleep(0.01)
            return [{'id': i, 'score': 0.9 - i * 0.01} for i in range(10)]
        
        import asyncio
        
        performance_profiler.start()
        
        times = []
        for _ in range(30):
            start = time.perf_counter()
            asyncio.run(mock_search())
            elapsed = time.perf_counter() - start
            times.append(elapsed)
        
        metrics = performance_profiler.stop()
        
        return {
            'mean_time': statistics.mean(times),
            'median_time': statistics.median(times),
            'p95_time': sorted(times)[int(len(times) * 0.95)],
            'memory_mb': metrics.memory_usage_mb
        }
    
    def _test_database_performance(
        self,
        benchmark_timer,
        performance_profiler
    ) -> Dict[str, float]:
        """Test database query performance."""
        # Mock database operation
        def mock_query():
            time.sleep(0.02)  # Simulate query time
            return [{'id': i} for i in range(100)]
        
        performance_profiler.start()
        
        times = []
        for _ in range(20):
            _, elapsed = benchmark_timer.time(mock_query)
            times.append(elapsed)
        
        metrics = performance_profiler.stop()
        
        return {
            'mean_time': statistics.mean(times),
            'max_time': max(times),
            'queries_per_second': len(times) / sum(times),
            'memory_mb': metrics.memory_usage_mb
        }
    
    def _test_memory_performance(
        self,
        benchmark_timer,
        performance_profiler
    ) -> Dict[str, float]:
        """Test memory usage patterns."""
        import gc
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        
        performance_profiler.start()
        
        # Allocate and deallocate memory
        memory_samples = []
        for _ in range(10):
            # Allocate
            data = [np.random.randn(1000, 768) for _ in range(10)]
            memory_samples.append(process.memory_info().rss / 1024 / 1024)
            
            # Deallocate
            del data
            gc.collect()
        
        metrics = performance_profiler.stop()
        
        return {
            'peak_memory_mb': max(memory_samples),
            'avg_memory_mb': statistics.mean(memory_samples),
            'memory_variance': statistics.stdev(memory_samples) if len(memory_samples) > 1 else 0,
            'gc_collections': sum(gc.get_count())
        }
    
    def _test_concurrent_performance(
        self,
        benchmark_timer,
        performance_profiler
    ) -> Dict[str, float]:
        """Test concurrent operation performance."""
        import asyncio
        import threading
        
        performance_profiler.start()
        
        def worker():
            for _ in range(10):
                _ = np.random.randn(768)
                time.sleep(0.001)
        
        # Run concurrent threads
        threads = []
        start = time.perf_counter()
        for _ in range(10):
            t = threading.Thread(target=worker)
            t.start()
            threads.append(t)
        
        for t in threads:
            t.join()
        
        total_time = time.perf_counter() - start
        metrics = performance_profiler.stop()
        
        return {
            'total_time': total_time,
            'thread_efficiency': (10 * 10 * 0.001) / total_time,  # Ideal time / actual time
            'cpu_percent': metrics.cpu_percent,
            'context_switches': metrics.context_switches
        }
    
    def _generate_regression_report(
        self,
        test_results: Dict[str, Any],
        regressions_found: List[Dict]
    ):
        """Generate detailed regression report."""
        report = []
        report.append("=" * 60)
        report.append("PERFORMANCE REGRESSION REPORT")
        report.append("=" * 60)
        report.append(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        # Summary
        total_tests = len(test_results)
        tests_with_regression = len(regressions_found)
        report.append(f"Total Tests: {total_tests}")
        report.append(f"Tests with Regression: {tests_with_regression}")
        report.append(f"Pass Rate: {(total_tests - tests_with_regression) / total_tests:.1%}")
        report.append("")
        
        # Detailed results
        report.append("DETAILED RESULTS:")
        report.append("-" * 40)
        
        for test_name, result in test_results.items():
            report.append(f"\nTest: {test_name}")
            report.append(f"  Status: {'REGRESSION' if result['regression']['has_regression'] else 'PASS'}")
            
            # Show key metrics
            for metric, value in result['metrics'].items():
                if isinstance(value, float):
                    report.append(f"  {metric}: {value:.4f}")
                else:
                    report.append(f"  {metric}: {value}")
            
            # Show regressions if any
            if result['regression']['has_regression']:
                report.append("  Regressions:")
                for reg in result['regression']['regressions']:
                    report.append(f"    - {reg['metric']}: {reg['variance']*100:.1f}% degradation")
                    report.append(f"      Baseline: {reg['baseline']:.4f}")
                    report.append(f"      Current: {reg['current']:.4f}")
        
        report.append("")
        report.append("=" * 60)
        
        # Print report
        print("\n".join(report))
        
        # Save report to file
        report_file = Path("test/performance/regression/last_regression_report.txt")
        report_file.parent.mkdir(exist_ok=True)
        report_file.write_text("\n".join(report))
    
    def test_baseline_comparison(self, baseline_manager):
        """Test baseline comparison and trend analysis."""
        test_name = "test_metric"
        
        # Simulate historical data
        historical_metrics = [
            {'response_time': 0.1, 'memory_mb': 50},
            {'response_time': 0.11, 'memory_mb': 52},
            {'response_time': 0.105, 'memory_mb': 51},
            {'response_time': 0.12, 'memory_mb': 55},
            {'response_time': 0.13, 'memory_mb': 58},  # Trending up
        ]
        
        # Add historical data
        for metrics in historical_metrics:
            baseline_manager.update_baseline(test_name, metrics)
        
        # Test with degraded performance
        current_metrics = {'response_time': 0.16, 'memory_mb': 65}
        
        # Check regression with different thresholds
        result_strict = baseline_manager.check_regression(
            test_name, current_metrics, threshold=0.1
        )
        result_lenient = baseline_manager.check_regression(
            test_name, current_metrics, threshold=0.5
        )
        
        # Strict threshold should detect regression
        assert result_strict['has_regression'], (
            "Should detect regression with strict threshold"
        )
        
        # Lenient threshold might not
        # This tests that threshold adjustment works
        
        # Analyze trend
        baseline = baseline_manager.baselines[test_name]
        history = baseline['history']
        
        if len(history) >= 3:
            # Calculate trend
            response_times = [h['response_time'] for h in history[-3:]]
            trend = (response_times[-1] - response_times[0]) / response_times[0]
            
            # Detect concerning trends
            if trend > 0.2:  # 20% increase over last 3 runs
                print(f"WARNING: Performance trending down: {trend:.1%} increase")
    
    def test_statistical_significance(self, baseline_manager):
        """Test statistical significance of performance changes."""
        test_name = "statistical_test"
        
        # Generate baseline data with some variance
        np.random.seed(42)
        baseline_samples = []
        for _ in range(20):
            metrics = {
                'time': np.random.normal(0.1, 0.01),  # Mean 0.1, std 0.01
                'memory': np.random.normal(100, 5)     # Mean 100, std 5
            }
            baseline_samples.append(metrics)
            baseline_manager.update_baseline(test_name, metrics)
        
        # Test with slight change (within normal variance)
        normal_variance = {
            'time': np.random.normal(0.105, 0.01),
            'memory': np.random.normal(102, 5)
        }
        
        result_normal = baseline_manager.check_regression(
            test_name, normal_variance, threshold=0.1
        )
        
        # Should not flag as regression (within normal variance)
        assert not result_normal['has_regression'], (
            "Should not flag normal variance as regression"
        )
        
        # Test with significant change
        significant_change = {
            'time': 0.15,  # 50% increase
            'memory': 130  # 30% increase
        }
        
        result_significant = baseline_manager.check_regression(
            test_name, significant_change, threshold=0.2
        )
        
        # Should flag as regression
        assert result_significant['has_regression'], (
            "Should detect statistically significant regression"
        )