"""
Unit tests for Qdrant client wrapper.

This module tests the Qdrant client wrapper for vector database operations,
following TDD principles.
"""
import pytest
from unittest.mock import Mock, patch
from typing import List, Dict, Any
import numpy as np

from test.utils.health_check_patterns import (
    QdrantHealthCheckPattern,
    HealthCheckAssertions
)

from src.infrastructure.databases.qdrant.qdrant_client import (
    QdrantClient,
    QdrantConnectionError,
    QdrantOperationError
)


class TestQdrantClient:
    """Test cases for Qdrant client wrapper."""

    def setup_method(self):
        """Set up test fixtures."""
        self.client = QdrantClient(
            host="localhost",
            port=6333,
            grpc_port=6334
        )

    def test_qdrant_client_initialization(self):
        """Test QdrantClient initialization with connection parameters."""
        client = QdrantClient(
            host="localhost",
            port=6333,
            grpc_port=6334,
            prefer_grpc=True
        )
        assert client.host == "localhost"
        assert client.port == 6333
        assert client.grpc_port == 6334
        assert client.prefer_grpc is True

    def test_qdrant_client_initialization_defaults(self):
        """Test QdrantClient initialization with default parameters."""
        client = QdrantClient()
        assert client.host == "localhost"
        assert client.port == 6333
        assert client.grpc_port == 6334
        assert client.prefer_grpc is False

    def test_qdrant_client_initialization_custom_url(self):
        """Test QdrantClient initialization with custom URL."""
        client = QdrantClient(url="http://remote-qdrant:6333")
        assert client.url == "http://remote-qdrant:6333"

    @patch('src.infrastructure.databases.qdrant.qdrant_client.QdrantPythonClient')
    def test_connect_success(self, mock_qdrant_client):
        """Test successful connection to Qdrant."""
        mock_instance = Mock()
        mock_qdrant_client.return_value = mock_instance
        
        result = self.client.connect()
        
        assert result is True
        assert self.client._client is not None
        mock_qdrant_client.assert_called_once()

    @patch('src.infrastructure.databases.qdrant.qdrant_client.QdrantPythonClient')
    def test_connect_failure(self, mock_qdrant_client):
        """Test connection failure to Qdrant."""
        mock_qdrant_client.side_effect = Exception("Connection refused")
        
        with pytest.raises(QdrantConnectionError):
            self.client.connect()

    def test_health_check_success(self):
        """Test successful health check using shared patterns."""
        # Setup mocks using shared pattern
        QdrantHealthCheckPattern.setup_successful_health_check_mock(self.client)
        
        is_healthy = self.client.health_check()
        
        # Use shared assertion
        HealthCheckAssertions.assert_health_status(is_healthy, True)

    def test_health_check_failure(self):
        """Test health check failure using shared patterns."""
        # Setup mocks using shared pattern
        QdrantHealthCheckPattern.setup_failed_health_check_mock(self.client, "Service unavailable")
        
        is_healthy = self.client.health_check()
        
        # Use shared assertion
        HealthCheckAssertions.assert_health_status(is_healthy, False)

    def test_get_client_not_connected(self):
        """Test getting client when not connected."""
        with pytest.raises(QdrantConnectionError):
            self.client.get_client()

    def test_get_client_connected(self):
        """Test getting client when connected."""
        mock_instance = Mock()
        self.client._client = mock_instance
        self.client._connected = True
        
        client = self.client.get_client()
        
        assert client == mock_instance

    def test_close_connection(self):
        """Test connection cleanup."""
        mock_client = Mock()
        self.client._client = mock_client
        
        self.client.close()
        
        assert self.client._client is None
        assert self.client._connected is False

    @patch('src.infrastructure.databases.qdrant.qdrant_client.QdrantPythonClient')
    def test_context_manager_success(self, mock_qdrant_client):
        """Test QdrantClient as context manager."""
        mock_instance = Mock()
        mock_qdrant_client.return_value = mock_instance
        
        with self.client as client:
            assert client.get_client() == mock_instance
        
        assert self.client._client is None

    @patch('src.infrastructure.databases.qdrant.qdrant_client.QdrantPythonClient')
    def test_context_manager_with_exception(self, mock_qdrant_client):
        """Test QdrantClient context manager with exception."""
        mock_instance = Mock()
        mock_qdrant_client.return_value = mock_instance
        
        with pytest.raises(ValueError):
            with self.client:
                raise ValueError("Test exception")
        
        assert self.client._client is None


class TestQdrantConnectionError:
    """Test cases for QdrantConnectionError exception."""

    def test_connection_error_creation(self):
        """Test QdrantConnectionError creation."""
        error = QdrantConnectionError("Failed to connect to Qdrant")
        assert str(error) == "Failed to connect to Qdrant"

    def test_connection_error_with_cause(self):
        """Test QdrantConnectionError with underlying cause."""
        original_error = Exception("Connection refused")
        error = QdrantConnectionError("Database connection failed", cause=original_error)
        
        assert "Database connection failed" in str(error)
        assert error.cause == original_error


class TestQdrantOperationError:
    """Test cases for QdrantOperationError exception."""

    def test_operation_error_creation(self):
        """Test QdrantOperationError creation."""
        error = QdrantOperationError("Vector operation failed")
        assert str(error) == "Vector operation failed"

    def test_operation_error_with_operation(self):
        """Test QdrantOperationError with operation context."""
        operation = "upsert_vectors"
        error = QdrantOperationError("Operation failed", operation=operation)
        
        assert "Operation failed" in str(error)
        assert error.operation == operation