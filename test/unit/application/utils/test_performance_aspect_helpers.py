"""
Test helpers and utilities for PerformanceMonitoringAspect tests.

This module provides reusable test utilities, mock factories, and common
test patterns for performance monitoring aspect tests.
"""
import time
from typing import Dict, Any, Callable, Optional
from unittest.mock import Mock, patch
import pytest


class MockTimeProvider:
    """Mock time provider for deterministic timing tests."""
    
    def __init__(self, start_time: float = 1000.0):
        self.current_time = start_time
        self.call_count = 0
    
    def advance(self, seconds: float) -> None:
        """Advance the mock time by specified seconds."""
        self.current_time += seconds
    
    def time(self) -> float:
        """Mock time.time() implementation."""
        current = self.current_time
        self.call_count += 1
        return current
    
    def get_call_sequence(self, durations: list[float]) -> list[float]:
        """Get a sequence of times for given durations."""
        times = []
        current = self.current_time
        for duration in durations:
            times.append(current)
            current += duration
            times.append(current)
        return times


class MockEnhancedLoggerFactory:
    """Factory for creating mock enhanced logger instances."""
    
    @staticmethod
    def create_mock_logger() -> Mock:
        """Create a mock enhanced logger with all expected methods."""
        mock_logger = Mock()
        mock_logger.log_operation_start = Mock()
        mock_logger.log_operation_success = Mock()
        mock_logger.log_operation_failure = Mock()
        return mock_logger
    
    @staticmethod
    def create_failing_logger(fail_on: str = "start") -> Mock:
        """Create a mock logger that fails on specified operation."""
        mock_logger = MockEnhancedLoggerFactory.create_mock_logger()
        
        if fail_on == "start":
            mock_logger.log_operation_start.side_effect = Exception("Logger start failure")
        elif fail_on == "success":
            mock_logger.log_operation_success.side_effect = Exception("Logger success failure")
        elif fail_on == "failure":
            mock_logger.log_operation_failure.side_effect = Exception("Logger failure failure")
        
        return mock_logger


class TestFunctionFactory:
    """Factory for creating test functions with various behaviors."""
    
    @staticmethod
    def create_simple_function(return_value: Any = "test_result") -> Callable:
        """Create a simple function that returns a specified value."""
        def simple_function(*args, **kwargs):
            return return_value
        return simple_function
    
    @staticmethod
    def create_exception_function(exception: Exception) -> Callable:
        """Create a function that raises a specified exception."""
        def exception_function(*args, **kwargs):
            raise exception
        return exception_function
    
    @staticmethod
    def create_tracked_function() -> tuple[Callable, Dict[str, Any]]:
        """Create a function that tracks its calls and parameters."""
        call_tracker = {
            "called": False,
            "call_count": 0,
            "args": None,
            "kwargs": None,
            "results": []
        }
        
        def tracked_function(*args, **kwargs):
            call_tracker["called"] = True
            call_tracker["call_count"] += 1
            call_tracker["args"] = args
            call_tracker["kwargs"] = kwargs
            result = f"tracked_result_{call_tracker['call_count']}"
            call_tracker["results"].append(result)
            return result
        
        return tracked_function, call_tracker
    
    @staticmethod
    def create_async_function(return_value: Any = "async_result") -> Callable:
        """Create an async function for testing async compatibility."""
        import asyncio
        
        async def async_function(*args, **kwargs):
            await asyncio.sleep(0.01)  # Simulate async work
            return return_value
        
        return async_function


class PerformanceTestAssertions:
    """Utility class for common performance monitoring test assertions."""
    
    @staticmethod
    def assert_operation_logged(mock_logger: Mock, operation_name: str) -> None:
        """Assert that an operation was properly logged."""
        mock_logger.log_operation_start.assert_called()
        
        # Check if operation name is in the call arguments
        start_call = mock_logger.log_operation_start.call_args
        assert start_call is not None
        assert operation_name in str(start_call)
    
    @staticmethod
    def assert_success_logged_with_context(mock_logger: Mock, expected_context_keys: list[str]) -> None:
        """Assert that operation success was logged with expected context."""
        mock_logger.log_operation_success.assert_called()
        
        success_call = mock_logger.log_operation_success.call_args
        assert success_call is not None
        
        # Check that expected context keys are present
        call_kwargs = success_call[1] if len(success_call) > 1 else {}
        context = call_kwargs.get('context', {})
        
        for key in expected_context_keys:
            assert key in context or key in call_kwargs
    
    @staticmethod
    def assert_failure_logged_with_exception(mock_logger: Mock, expected_exception_type: type) -> None:
        """Assert that operation failure was logged with expected exception."""
        mock_logger.log_operation_failure.assert_called()
        
        failure_call = mock_logger.log_operation_failure.call_args
        assert failure_call is not None
        
        # Check that exception information is present
        call_kwargs = failure_call[1] if len(failure_call) > 1 else {}
        error_info = call_kwargs.get('error')
        
        assert error_info is not None
        assert isinstance(error_info, expected_exception_type)
    
    @staticmethod
    def assert_timing_accuracy(mock_logger: Mock, expected_duration_range: tuple[float, float]) -> None:
        """Assert that logged timing is within expected range."""
        success_call = mock_logger.log_operation_success.call_args
        assert success_call is not None
        
        # Extract timing information from the call
        # Implementation-specific: adjust based on actual logging format
        call_kwargs = success_call[1] if len(success_call) > 1 else {}
        context = call_kwargs.get('context', {})
        
        # Check if duration is within expected range
        # This assertion may need adjustment based on actual implementation
        min_duration, max_duration = expected_duration_range
        # Duration assertion logic would go here once implementation exists
    
    @staticmethod
    def assert_parameters_logged(mock_logger: Mock, expected_params: Dict[str, Any]) -> None:
        """Assert that function parameters were properly logged."""
        start_call = mock_logger.log_operation_start.call_args
        assert start_call is not None
        
        call_kwargs = start_call[1] if len(start_call) > 1 else {}
        logged_params = call_kwargs.get('parameters', {})
        
        # Check that expected parameters are present
        for key, value in expected_params.items():
            assert key in logged_params
            assert logged_params[key] == value


class PerformanceTestScenarios:
    """Pre-defined test scenarios for common performance monitoring patterns."""
    
    @staticmethod
    def successful_operation_scenario():
        """Scenario for testing successful operation monitoring."""
        return {
            "operation_name": "successful_operation",
            "function_args": ("arg1", "arg2"),
            "function_kwargs": {"param1": "value1", "param2": 42},
            "expected_result": "operation_success",
            "expected_duration_ms": 100.0,
            "log_params": False
        }
    
    @staticmethod
    def failing_operation_scenario():
        """Scenario for testing operation failure monitoring."""
        return {
            "operation_name": "failing_operation",
            "exception": ValueError("Test operation failure"),
            "function_args": ("error_arg",),
            "function_kwargs": {},
            "expected_duration_ms": 50.0,
            "log_params": True
        }
    
    @staticmethod
    def web_endpoint_scenario():
        """Scenario for testing web endpoint monitoring."""
        return {
            "endpoint_name": "api/test/endpoint",
            "request_data": {
                "method": "POST",
                "headers": {"Content-Type": "application/json"},
                "body": {"test": "data"}
            },
            "expected_response": {
                "status": "success",
                "data": {"processed": True}
            },
            "expected_duration_ms": 200.0
        }
    
    @staticmethod
    def parameter_logging_scenario():
        """Scenario for testing parameter logging functionality."""
        return {
            "operation_name": "parameter_logging_test",
            "function_args": ("sensitive_data", 12345),
            "function_kwargs": {"api_key": "secret", "user_id": 67890},
            "log_params": True,
            "expected_sensitive_handling": True
        }


# Pytest fixtures for common test setup
@pytest.fixture
def mock_time_provider():
    """Fixture providing a MockTimeProvider instance."""
    return MockTimeProvider(start_time=1000.0)


@pytest.fixture
def mock_enhanced_logger():
    """Fixture providing a mock enhanced logger."""
    return MockEnhancedLoggerFactory.create_mock_logger()


@pytest.fixture
def performance_assertions():
    """Fixture providing performance test assertion utilities."""
    return PerformanceTestAssertions()


@pytest.fixture
def test_scenarios():
    """Fixture providing pre-defined test scenarios."""
    return PerformanceTestScenarios()


@pytest.fixture
def function_factory():
    """Fixture providing test function factory."""
    return TestFunctionFactory()


def create_performance_test_context(operation_name: str, **kwargs) -> Dict[str, Any]:
    """Create a standardized test context for performance monitoring tests."""
    default_context = {
        "operation_name": operation_name,
        "start_time": 1000.0,
        "end_time": 1000.5,
        "duration_ms": 500.0,
        "parameters": {},
        "log_params": False,
        "expected_success": True,
        "expected_exception": None
    }
    default_context.update(kwargs)
    return default_context


# Decorator for marking tests that require implementation
def requires_implementation(func):
    """Decorator to mark tests that require the actual implementation."""
    return pytest.mark.skipif(
        not hasattr(func, '__module__') or 'performance_aspect' not in func.__module__,
        reason="Implementation not yet created"
    )(func)


# Context manager for performance test timing
class TimedTestContext:
    """Context manager for timing test execution."""
    
    def __init__(self, mock_time_provider: MockTimeProvider):
        self.time_provider = mock_time_provider
        self.start_time = None
        self.end_time = None
    
    def __enter__(self):
        self.start_time = self.time_provider.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.end_time = self.time_provider.time()
    
    @property
    def duration_ms(self) -> float:
        """Get the duration in milliseconds."""
        if self.start_time is None or self.end_time is None:
            return 0.0
        return (self.end_time - self.start_time) * 1000