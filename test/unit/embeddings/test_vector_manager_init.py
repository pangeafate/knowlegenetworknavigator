"""
VectorManager Initialization Tests.

Tests for VectorManager initialization and basic setup functionality.
Split from original monolithic test file to comply with GL-RDD 150-line limit.
"""

import pytest
from unittest.mock import Mock

from src.infrastructure.embeddings.storage.vector_manager import VectorManager
from src.infrastructure.embeddings.storage.search_models import VectorOperationError
from src.infrastructure.databases.qdrant.qdrant_client import QdrantClient
# Fixtures now available from conftest.py:
# - mock_qdrant_client
# - vector_manager
from test.utils.patterns import (
    TestNaming,
    AAA,
    ErrorTestPatterns,
    PerformanceTestPatterns,
    standard_unit_test_structure
)
from test.utils.assertions import (
    assert_no_exceptions,
    assert_performance_within_bounds
)


class TestVectorManager:
    """Test suite for VectorManager class."""
    pass  # Placeholder for compatibility


class TestVectorManagerInitialization:
    """Test VectorManager initialization and setup."""

    @standard_unit_test_structure
    def test_init_with_valid_client(self, mock_qdrant_client):
        """Test VectorManager initialization with valid QdrantClient.
        
        Follows AAA pattern:
        - Arrange: Mock QdrantClient with connected state
        - Act: Create VectorManager instance
        - Assert: Verify proper initialization and ready state
        """
        # Arrange
        # mock_qdrant_client is already set up as connected via fixture
        
        # Act
        with assert_no_exceptions():
            manager = VectorManager(mock_qdrant_client)
        
        # Assert
        assert manager.client == mock_qdrant_client
        assert manager.is_ready
        assert hasattr(manager, '_batch_size')
        assert hasattr(manager, '_message_collection')

    @standard_unit_test_structure  
    def test_init_with_none_client(self):
        """Test VectorManager initialization with None client.
        
        Follows AAA pattern:
        - Arrange: None client parameter
        - Act: Attempt to create VectorManager
        - Assert: Verify ValueError is raised with expected message
        """
        # Arrange
        none_client = None
        expected_error_message = "QdrantClient cannot be None"
        
        # Act & Assert
        ErrorTestPatterns.test_exception_handling(
            VectorManager, ValueError, expected_error_message, none_client
        )

    @standard_unit_test_structure
    def test_init_with_disconnected_client(self, mock_qdrant_client):
        """Test VectorManager initialization with disconnected client.
        
        Follows AAA pattern:
        - Arrange: Mock client in disconnected state
        - Act: Attempt to create VectorManager
        - Assert: Verify VectorOperationError is raised
        """
        # Arrange
        mock_qdrant_client.is_connected = False
        expected_error_message = "Client is not connected to Qdrant server"
        
        # Act & Assert
        ErrorTestPatterns.test_exception_handling(
            VectorManager, VectorOperationError, expected_error_message, mock_qdrant_client
        )

    def test_manager_ready_state_validation(self, vector_manager):
        """Test that manager validates ready state for operations."""
        # Initially should be ready
        assert vector_manager.is_ready
        
        # Test that operations check ready state
        vector_manager._ready = False
        
        with pytest.raises(VectorOperationError, match="VectorManager is not ready"):
            vector_manager.store_message_embeddings([])

    def test_client_property_access(self, vector_manager, mock_qdrant_client):
        """Test that client property provides access to underlying client."""
        # Act
        client = vector_manager.client
        
        # Assert
        assert client == mock_qdrant_client
        assert hasattr(client, 'get_client')
        assert hasattr(client, 'is_connected')

    def test_manager_configuration_defaults(self, vector_manager):
        """Test that VectorManager has sensible default configuration."""
        # Check default batch size
        assert hasattr(vector_manager, '_batch_size')
        assert vector_manager._batch_size > 0
        
        # Check default collection names
        assert hasattr(vector_manager, '_message_collection')
        assert hasattr(vector_manager, '_person_collection') 
        assert hasattr(vector_manager, '_thread_collection')
        
        # Collections should have meaningful names
        assert 'message' in vector_manager._message_collection.lower()
        assert 'person' in vector_manager._person_collection.lower()
        assert 'thread' in vector_manager._thread_collection.lower()

    @standard_unit_test_structure
    def test_manager_health_check_success(self, vector_manager, mock_qdrant_client, test_timer):
        """Test VectorManager health check functionality with successful connection.
        
        Follows AAA pattern:
        - Arrange: Mock successful client connection and collections access
        - Act: Execute health check operation
        - Assert: Verify health check returns True and completes quickly
        """
        # Arrange
        mock_qdrant_client.is_connected = True
        mock_qdrant_client.get_client().get_collections.return_value = Mock()
        
        # Act
        with test_timer:
            is_healthy = vector_manager.health_check()
        
        # Assert
        assert is_healthy is True
        assert_performance_within_bounds(test_timer.elapsed, 1.0, operation_name="health_check")
        mock_qdrant_client.get_client().get_collections.assert_called_once()

    @standard_unit_test_structure
    def test_manager_health_check_failure(self, vector_manager, mock_qdrant_client):
        """Test VectorManager health check with connection failure.
        
        Follows AAA pattern:
        - Arrange: Mock client in disconnected state
        - Act: Execute health check operation
        - Assert: Verify health check returns False and doesn't raise exceptions
        """
        # Arrange
        mock_qdrant_client.is_connected = False
        
        # Act
        with assert_no_exceptions():
            is_healthy = vector_manager.health_check()
        
        # Assert
        assert is_healthy is False
        # The health check should fail early when client is disconnected
        # without attempting to call get_collections

    @standard_unit_test_structure
    def test_manager_cleanup_resources(self, vector_manager, mock_qdrant_client):
        """Test VectorManager resource cleanup.
        
        Follows AAA pattern:
        - Arrange: VectorManager in ready state
        - Act: Execute cleanup operation
        - Assert: Verify manager is marked as not ready but client reference preserved
        """
        # Arrange
        initial_ready_state = vector_manager.is_ready
        assert initial_ready_state is True  # Precondition check
        
        # Act
        with assert_no_exceptions():
            vector_manager.cleanup()
        
        # Assert
        assert vector_manager._ready is False
        assert vector_manager.is_ready is False
        # Client should still exist but manager should be marked as not ready
        assert vector_manager.client == mock_qdrant_client
        assert mock_qdrant_client is not None


if __name__ == "__main__":
    """Run initialization tests manually."""
    import logging
    logging.basicConfig(level=logging.INFO)
    pytest.main([__file__, "-v", "-s"])