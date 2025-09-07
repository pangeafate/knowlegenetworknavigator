"""Test performance optimization utilities."""

import functools
import gc
import multiprocessing
import os
import time
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from contextlib import contextmanager
from typing import Any, Callable, Dict, List, Optional, Union
import pytest
from unittest.mock import Mock, patch


class TestOptimizer:
    """Utilities for optimizing test execution performance."""
    
    @staticmethod
    def optimize_fixture_scope(fixture_func: Callable, scope: str = "function") -> Callable:
        """Optimize fixture scope based on usage patterns."""
        # Analyze fixture dependencies and usage to suggest optimal scope
        if hasattr(fixture_func, '_pytest_fixture_setup'):
            # Heavy setup operations should use wider scope
            setup_time = getattr(fixture_func, '_estimated_setup_time', 0)
            if setup_time > 1.0:  # Heavy setup
                recommended_scope = "session" if setup_time > 10 else "module"
                print(f"Consider changing fixture {fixture_func.__name__} scope to {recommended_scope}")
        
        return fixture_func
    
    @staticmethod
    def cache_expensive_setup(setup_func: Callable) -> Callable:
        """Cache expensive setup operations across test runs."""
        cache = {}
        
        @functools.wraps(setup_func)
        def wrapper(*args, **kwargs):
            # Create cache key from arguments
            cache_key = str(args) + str(sorted(kwargs.items()))
            
            if cache_key not in cache:
                cache[cache_key] = setup_func(*args, **kwargs)
            
            return cache[cache_key]
        
        wrapper.clear_cache = lambda: cache.clear()
        return wrapper
    
    @staticmethod
    def optimize_database_connections(max_connections: int = 5):
        """Optimize database connection pooling for tests."""
        connection_pool = []
        
        @contextmanager
        def get_connection():
            if connection_pool:
                conn = connection_pool.pop()
            else:
                conn = create_test_connection()  # Mock implementation
            
            try:
                yield conn
            finally:
                if len(connection_pool) < max_connections:
                    connection_pool.append(conn)
                else:
                    conn.close()
        
        return get_connection


def create_test_connection():
    """Mock database connection creation."""
    return Mock()


class ParallelTestRunner:
    """Utilities for running tests in parallel."""
    
    @staticmethod
    def run_independent_tests_parallel(
        test_functions: List[Callable],
        max_workers: int = None
    ) -> List[Any]:
        """Run independent test functions in parallel."""
        if max_workers is None:
            max_workers = min(len(test_functions), multiprocessing.cpu_count())
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(test_func) for test_func in test_functions]
            results = [future.result() for future in futures]
        
        return results
    
    @staticmethod
    def parallelize_data_setup(
        data_generators: List[Callable],
        max_workers: int = None
    ) -> List[Any]:
        """Parallelize test data generation."""
        if max_workers is None:
            max_workers = min(len(data_generators), multiprocessing.cpu_count())
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(gen) for gen in data_generators]
            data_sets = [future.result() for future in futures]
        
        return data_sets
    
    @staticmethod
    def batch_async_operations(
        operations: List[Callable],
        batch_size: int = 10
    ) -> List[List[Any]]:
        """Batch async operations for better performance."""
        import asyncio
        
        async def run_batch(batch):
            return await asyncio.gather(*[op() for op in batch])
        
        results = []
        for i in range(0, len(operations), batch_size):
            batch = operations[i:i + batch_size]
            batch_results = asyncio.run(run_batch(batch))
            results.append(batch_results)
        
        return results


class MemoryOptimizer:
    """Memory optimization utilities for tests."""
    
    @staticmethod
    def minimize_memory_footprint(test_func: Callable) -> Callable:
        """Decorator to minimize memory footprint during test execution."""
        @functools.wraps(test_func)
        def wrapper(*args, **kwargs):
            # Force garbage collection before test
            gc.collect()
            
            try:
                result = test_func(*args, **kwargs)
            finally:
                # Force garbage collection after test
                gc.collect()
            
            return result
        
        return wrapper
    
    @staticmethod
    def use_lightweight_mocks(heavy_objects: List[type]) -> Dict[type, Mock]:
        """Create lightweight mocks for heavy objects."""
        mocks = {}
        
        for obj_type in heavy_objects:
            # Create minimal mock with only essential methods
            mock = Mock(spec_set=obj_type)
            
            # Mock heavy operations to return minimal data
            for attr_name in dir(obj_type):
                if not attr_name.startswith('_'):
                    attr = getattr(obj_type, attr_name)
                    if callable(attr):
                        setattr(mock, attr_name, Mock(return_value=None))
            
            mocks[obj_type] = mock
        
        return mocks
    
    @staticmethod
    @contextmanager
    def memory_limit(limit_mb: int = 100):
        """Context manager to enforce memory limits during tests."""
        import psutil
        import resource
        
        # Set memory limit (Unix-like systems only)
        try:
            resource.setrlimit(resource.RLIMIT_AS, (limit_mb * 1024 * 1024, -1))
        except (ValueError, resource.error):
            pass  # Platform doesn't support memory limits
        
        try:
            yield
        finally:
            # Reset memory limit
            try:
                resource.setrlimit(resource.RLIMIT_AS, (-1, -1))
            except (ValueError, resource.error):
                pass


class MockOptimizer:
    """Optimize mock object creation and usage."""
    
    @staticmethod
    def create_shared_mocks(
        mock_specs: Dict[str, type],
        scope: str = "module"
    ) -> Dict[str, Mock]:
        """Create shared mock objects to reduce memory usage."""
        shared_mocks = {}
        
        for name, spec in mock_specs.items():
            mock = Mock(spec=spec)
            
            # Configure common behavior
            if hasattr(spec, 'close'):
                mock.close = Mock()
            if hasattr(spec, 'connect'):
                mock.connect = Mock(return_value=True)
            if hasattr(spec, 'is_connected'):
                mock.is_connected = True
            
            shared_mocks[name] = mock
        
        return shared_mocks
    
    @staticmethod
    def optimize_mock_calls(mock_obj: Mock, frequent_methods: List[str]) -> Mock:
        """Optimize mock object for frequently called methods."""
        for method_name in frequent_methods:
            if hasattr(mock_obj, method_name):
                # Pre-configure return values to avoid repeated setup
                getattr(mock_obj, method_name).return_value = Mock()
        
        return mock_obj
    
    @staticmethod
    def batch_mock_configurations(
        mocks: List[Mock],
        configurations: List[Dict[str, Any]]
    ) -> List[Mock]:
        """Apply configurations to multiple mocks efficiently."""
        for mock, config in zip(mocks, configurations):
            for attr_name, attr_value in config.items():
                setattr(mock, attr_name, attr_value)
        
        return mocks


class TestDataOptimizer:
    """Optimize test data creation and management."""
    
    @staticmethod
    def lazy_data_generation(data_generator: Callable) -> Callable:
        """Decorator for lazy test data generation."""
        @functools.wraps(data_generator)
        def wrapper(*args, **kwargs):
            # Return a generator instead of creating all data upfront
            def lazy_generator():
                return data_generator(*args, **kwargs)
            
            return lazy_generator
        
        return wrapper
    
    @staticmethod
    def reuse_test_data(
        data_creator: Callable,
        cache_key_func: Callable = None
    ) -> Callable:
        """Cache and reuse test data across tests."""
        cache = {}
        
        @functools.wraps(data_creator)
        def wrapper(*args, **kwargs):
            if cache_key_func:
                cache_key = cache_key_func(*args, **kwargs)
            else:
                cache_key = str(args) + str(sorted(kwargs.items()))
            
            if cache_key not in cache:
                cache[cache_key] = data_creator(*args, **kwargs)
            
            # Return deep copy to avoid mutation issues
            import copy
            return copy.deepcopy(cache[cache_key])
        
        wrapper.clear_cache = lambda: cache.clear()
        return wrapper
    
    @staticmethod
    def minimize_test_data(
        data_size: str = "small",
        complexity: str = "simple"
    ) -> Dict[str, Any]:
        """Generate minimal test data based on requirements."""
        data_templates = {
            "small": {
                "messages": 5,
                "users": 3,
                "vector_dimensions": 384,
                "batch_size": 10
            },
            "medium": {
                "messages": 50,
                "users": 10,
                "vector_dimensions": 384,
                "batch_size": 50
            },
            "large": {
                "messages": 500,
                "users": 50,
                "vector_dimensions": 384,
                "batch_size": 100
            }
        }
        
        complexity_modifiers = {
            "simple": {"nested_objects": 0, "relationships": 0},
            "moderate": {"nested_objects": 2, "relationships": 5},
            "complex": {"nested_objects": 10, "relationships": 25}
        }
        
        base_config = data_templates.get(data_size, data_templates["small"])
        complexity_config = complexity_modifiers.get(complexity, complexity_modifiers["simple"])
        
        return {**base_config, **complexity_config}


class DatabaseTestOptimizer:
    """Database-specific test optimizations."""
    
    @staticmethod
    def use_in_memory_database():
        """Configure in-memory database for faster tests."""
        return {
            "neo4j": {
                "uri": "bolt://localhost:7687",
                "database": ":memory:",
                "config": {"memory_only": True}
            },
            "qdrant": {
                "host": "localhost",
                "port": 6333,
                "in_memory": True
            }
        }
    
    @staticmethod
    def batch_database_operations(
        operations: List[Callable],
        batch_size: int = 50
    ) -> List[Any]:
        """Batch database operations for better performance."""
        results = []
        
        for i in range(0, len(operations), batch_size):
            batch = operations[i:i + batch_size]
            
            # Execute batch in transaction
            batch_results = []
            for op in batch:
                try:
                    result = op()
                    batch_results.append(result)
                except Exception as e:
                    batch_results.append(e)
            
            results.extend(batch_results)
        
        return results
    
    @staticmethod
    def optimize_database_cleanup():
        """Optimize database cleanup between tests."""
        cleanup_strategies = {
            "truncate_tables": "TRUNCATE ALL TABLES",
            "delete_test_data": "DELETE FROM table WHERE test_marker = true",
            "reset_sequences": "ALTER SEQUENCE seq RESTART WITH 1",
            "clear_indexes": "DROP INDEX IF EXISTS test_indexes"
        }
        
        return cleanup_strategies


class ConcurrencyOptimizer:
    """Optimize concurrent test execution."""
    
    @staticmethod
    def detect_test_dependencies(test_functions: List[Callable]) -> Dict[str, List[str]]:
        """Analyze test functions to detect dependencies."""
        dependencies = {}
        
        for test_func in test_functions:
            func_name = test_func.__name__
            dependencies[func_name] = []
            
            # Analyze function for database operations, shared resources, etc.
            # This is a simplified implementation
            if "database" in test_func.__doc__.lower() if test_func.__doc__ else False:
                dependencies[func_name].append("database_setup")
            
            if "integration" in func_name.lower():
                dependencies[func_name].append("containers")
        
        return dependencies
    
    @staticmethod
    def create_test_execution_plan(
        test_functions: List[Callable],
        max_parallel: int = 4
    ) -> List[List[Callable]]:
        """Create optimized test execution plan."""
        dependencies = ConcurrencyOptimizer.detect_test_dependencies(test_functions)
        
        # Group tests by dependency requirements
        independent_tests = []
        dependent_tests = []
        
        for test_func in test_functions:
            func_name = test_func.__name__
            if not dependencies.get(func_name):
                independent_tests.append(test_func)
            else:
                dependent_tests.append(test_func)
        
        # Create execution batches
        execution_plan = []
        
        # Run independent tests in parallel batches
        for i in range(0, len(independent_tests), max_parallel):
            batch = independent_tests[i:i + max_parallel]
            execution_plan.append(batch)
        
        # Run dependent tests sequentially (or in smaller groups)
        for test_func in dependent_tests:
            execution_plan.append([test_func])
        
        return execution_plan


# Convenience decorators
def optimize_test_performance(
    minimize_memory: bool = True,
    cache_setup: bool = True,
    parallel_safe: bool = False
):
    """Comprehensive test performance optimization decorator."""
    def decorator(test_func: Callable) -> Callable:
        optimized_func = test_func
        
        if minimize_memory:
            optimized_func = MemoryOptimizer.minimize_memory_footprint(optimized_func)
        
        if cache_setup and hasattr(test_func, 'setup'):
            test_func.setup = TestOptimizer.cache_expensive_setup(test_func.setup)
        
        if parallel_safe:
            # Mark test as safe for parallel execution
            optimized_func._parallel_safe = True
        
        return optimized_func
    
    return decorator


def fast_test_suite(
    data_size: str = "small",
    mock_heavy_operations: bool = True,
    use_memory_db: bool = True
):
    """Configure test suite for maximum speed."""
    def decorator(test_class: type) -> type:
        # Configure class-level optimizations
        if use_memory_db:
            test_class._use_memory_db = True
        
        if mock_heavy_operations:
            test_class._mock_heavy_ops = True
        
        test_class._data_config = TestDataOptimizer.minimize_test_data(data_size)
        
        return test_class
    
    return decorator


# Pytest plugin integration
class PerformanceOptimizationPlugin:
    """Pytest plugin for automatic performance optimization."""
    
    def pytest_collection_modifyitems(self, config, items):
        """Modify test collection to apply optimizations."""
        for item in items:
            # Apply automatic optimizations based on test characteristics
            if "integration" in item.name:
                item.add_marker(pytest.mark.slow)
            
            if "database" in str(item.function.__doc__).lower():
                item.add_marker(pytest.mark.database)
    
    def pytest_configure(self, config):
        """Configure optimization settings."""
        config.addinivalue_line(
            "markers", 
            "slow: marks tests as slow (may be skipped in quick runs)"
        )
        config.addinivalue_line(
            "markers",
            "database: marks tests that require database"
        )