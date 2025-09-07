"""
Shared health check test patterns to avoid duplication across test files.

This module provides reusable patterns for testing health check functionality
across different client types (Neo4j, Qdrant, etc.).

TDD Phase: GREEN - These patterns support existing tests.
"""
from typing import Any, Callable, Dict, Optional, Protocol
from unittest.mock import Mock, MagicMock, patch
import pytest


class HealthCheckClient(Protocol):
    """Protocol for clients that support health checks."""
    
    def health_check(self) -> bool:
        """Return True if client is healthy, False otherwise."""
        ...


class Neo4jHealthCheckPattern:
    """Common health check patterns for Neo4j clients."""
    
    @staticmethod
    def setup_successful_health_check_mock(mock_driver_constructor: Mock) -> tuple[Mock, Mock, Mock]:
        """Setup mocks for successful Neo4j health check.
        
        Args:
            mock_driver_constructor: Mock for neo4j.GraphDatabase.driver
            
        Returns:
            Tuple of (mock_driver, mock_session, mock_result)
        """
        mock_driver = Mock()
        mock_session = Mock()
        mock_result = Mock()
        
        # Configure mock chain
        mock_driver_constructor.return_value = mock_driver
        mock_session_context = Mock()
        mock_session_context.__enter__ = Mock(return_value=mock_session)
        mock_session_context.__exit__ = Mock(return_value=None)
        mock_driver.session.return_value = mock_session_context
        
        # Configure successful health check result
        mock_result.data.return_value = [{'result': 1}]
        mock_session.run.return_value = mock_result
        
        return mock_driver, mock_session, mock_result
    
    @staticmethod
    def setup_failed_health_check_mock(mock_driver_constructor: Mock, error_msg: str = "Connection failed") -> tuple[Mock, Mock]:
        """Setup mocks for failed Neo4j health check.
        
        Args:
            mock_driver_constructor: Mock for neo4j.GraphDatabase.driver
            error_msg: Error message to simulate
            
        Returns:
            Tuple of (mock_driver, mock_session)
        """
        mock_driver = Mock()
        mock_session = Mock()
        
        # Configure mock chain
        mock_driver_constructor.return_value = mock_driver
        mock_session_context = Mock()
        mock_session_context.__enter__ = Mock(return_value=mock_session)
        mock_session_context.__exit__ = Mock(return_value=None)
        mock_driver.session.return_value = mock_session_context
        
        # Configure failed health check
        mock_session.run.side_effect = Exception(error_msg)
        
        return mock_driver, mock_session
    
    @staticmethod
    def assert_health_check_query_called(mock_session: Mock, expected_query: str = "RETURN 1 as result"):
        """Assert that health check query was called correctly.
        
        Args:
            mock_session: Mock session object
            expected_query: Expected health check query
        """
        mock_session.run.assert_called_once_with(expected_query, {})


class QdrantHealthCheckPattern:
    """Common health check patterns for Qdrant clients."""
    
    @staticmethod
    def setup_successful_health_check_mock(client: Any) -> Mock:
        """Setup mock for successful Qdrant health check.
        
        Args:
            client: Client object to mock
            
        Returns:
            Mock instance that was set
        """
        mock_instance = Mock()
        mock_instance.get_collections.return_value = Mock()
        client._client = mock_instance
        return mock_instance
    
    @staticmethod
    def setup_failed_health_check_mock(client: Any, error_msg: str = "Service unavailable") -> Mock:
        """Setup mock for failed Qdrant health check.
        
        Args:
            client: Client object to mock
            error_msg: Error message to simulate
            
        Returns:
            Mock instance that was set
        """
        mock_instance = Mock()
        mock_instance.get_collections.side_effect = Exception(error_msg)
        client._client = mock_instance
        return mock_instance


class GenericHealthCheckPattern:
    """Generic health check patterns for any client type."""
    
    @staticmethod
    def test_health_check_success(client: HealthCheckClient, setup_success_mock: Callable[[], None]):
        """Generic test for successful health check.
        
        Args:
            client: Client to test
            setup_success_mock: Function to setup success mocks
        """
        setup_success_mock()
        is_healthy = client.health_check()
        assert is_healthy is True
    
    @staticmethod
    def test_health_check_failure(client: HealthCheckClient, setup_failure_mock: Callable[[], None]):
        """Generic test for failed health check.
        
        Args:
            client: Client to test
            setup_failure_mock: Function to setup failure mocks
        """
        setup_failure_mock()
        is_healthy = client.health_check()
        assert is_healthy is False
    
    @staticmethod
    def test_health_check_with_connection_toggle(client: Any):
        """Test health check with connection state toggle.
        
        Args:
            client: Client with is_connected attribute
        """
        # Initial health check - should be True
        assert client.health_check() is True
        
        # Simulate connection issue
        client.is_connected = False
        assert client.health_check() is False
        
        # Restore connection
        client.is_connected = True
        assert client.health_check() is True


class HealthCheckAssertions:
    """Common assertions for health check tests."""
    
    @staticmethod
    def assert_health_status(actual: bool, expected: bool, message: Optional[str] = None):
        """Assert health check status with clear error message.
        
        Args:
            actual: Actual health status returned
            expected: Expected health status
            message: Optional custom message
        """
        default_msg = f"Expected health check to return {expected}, but got {actual}"
        assert actual is expected, message or default_msg
    
    @staticmethod
    def assert_health_check_called_once(mock_method: Mock):
        """Assert that health_check method was called exactly once.
        
        Args:
            mock_method: Mock health_check method
        """
        mock_method.assert_called_once()
        
    @staticmethod
    def assert_no_health_check_calls(mock_method: Mock):
        """Assert that health_check method was not called.
        
        Args:
            mock_method: Mock health_check method
        """
        mock_method.assert_not_called()


# Convenience functions for common patterns
def create_neo4j_health_check_success_test(client_factory: Callable, mock_patch_target: str):
    """Factory function to create a successful Neo4j health check test.
    
    Args:
        client_factory: Function that creates the client to test
        mock_patch_target: Target for patch decorator (e.g., 'neo4j.GraphDatabase.driver')
        
    Returns:
        Decorator for test method
    """
    def decorator(test_func):
        @patch(mock_patch_target)
        def wrapper(mock_driver_constructor):
            # Setup mocks
            mock_driver, mock_session, mock_result = Neo4jHealthCheckPattern.setup_successful_health_check_mock(
                mock_driver_constructor
            )
            
            # Create client and test
            client = client_factory()
            is_healthy = client.health_check()
            
            # Assertions
            HealthCheckAssertions.assert_health_status(is_healthy, True)
            Neo4jHealthCheckPattern.assert_health_check_query_called(mock_session)
            
            return test_func(client, mock_driver, mock_session, mock_result)
        return wrapper
    return decorator


def create_neo4j_health_check_failure_test(client_factory: Callable, mock_patch_target: str, error_msg: str = "Connection failed"):
    """Factory function to create a failed Neo4j health check test.
    
    Args:
        client_factory: Function that creates the client to test
        mock_patch_target: Target for patch decorator
        error_msg: Error message to simulate
        
    Returns:
        Decorator for test method
    """
    def decorator(test_func):
        @patch(mock_patch_target)
        def wrapper(mock_driver_constructor):
            # Setup mocks
            mock_driver, mock_session = Neo4jHealthCheckPattern.setup_failed_health_check_mock(
                mock_driver_constructor, error_msg
            )
            
            # Create client and test
            client = client_factory()
            is_healthy = client.health_check()
            
            # Assertions
            HealthCheckAssertions.assert_health_status(is_healthy, False)
            
            return test_func(client, mock_driver, mock_session)
        return wrapper
    return decorator


# Export commonly used patterns for easy import
__all__ = [
    'Neo4jHealthCheckPattern',
    'QdrantHealthCheckPattern', 
    'GenericHealthCheckPattern',
    'HealthCheckAssertions',
    'HealthCheckClient',
    'create_neo4j_health_check_success_test',
    'create_neo4j_health_check_failure_test'
]