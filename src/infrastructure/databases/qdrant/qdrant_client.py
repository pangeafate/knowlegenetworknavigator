"""
Qdrant client wrapper for Knowledge Network Navigator.

This module provides a wrapper around the Qdrant client for vector database operations.
Handles connection management, health checks, and error handling.
"""
from typing import Optional
import logging
from qdrant_client import QdrantClient as QdrantPythonClient

logger = logging.getLogger(__name__)


class QdrantConnectionError(Exception):
    """Exception raised when Qdrant connection fails."""
    
    def __init__(self, message: str, cause: Optional[Exception] = None):
        super().__init__(message)
        self.cause = cause


class QdrantOperationError(Exception):
    """Exception raised when Qdrant operation fails."""
    
    def __init__(self, message: str, operation: Optional[str] = None):
        super().__init__(message)
        self.operation = operation


class QdrantClient:
    """
    Qdrant client wrapper for vector database operations.
    
    Provides a clean interface for Qdrant operations with connection management,
    health checks, and error handling for the Knowledge Network Navigator.
    """
    
    def __init__(
        self,
        host: str = "localhost",
        port: int = 6333,
        grpc_port: int = 6334,
        prefer_grpc: bool = False,
        url: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: float = 10.0
    ):
        """
        Initialize Qdrant client with connection parameters.
        
        Args:
            host: Qdrant server host (default: localhost)
            port: Qdrant REST API port (default: 6333)
            grpc_port: Qdrant gRPC port (default: 6334)
            prefer_grpc: Whether to prefer gRPC over REST (default: False)
            url: Full URL to Qdrant server (overrides host/port if provided)
            api_key: API key for authentication (optional)
            timeout: Connection timeout in seconds (default: 10.0)
        """
        self.host = host
        self.port = port
        self.grpc_port = grpc_port
        self.prefer_grpc = prefer_grpc
        self.url = url
        self.api_key = api_key
        self.timeout = timeout
        
        self._client: Optional[QdrantPythonClient] = None
        self._connected: bool = False

    def connect(self) -> bool:
        """
        Establish connection to Qdrant server.
        
        Returns:
            True if connection successful
            
        Raises:
            QdrantConnectionError: If connection fails
        """
        try:
            if self.url:
                self._client = QdrantPythonClient(
                    url=self.url,
                    api_key=self.api_key,
                    timeout=self.timeout
                )
            else:
                self._client = QdrantPythonClient(
                    host=self.host,
                    port=self.port,
                    grpc_port=self.grpc_port,
                    prefer_grpc=self.prefer_grpc,
                    api_key=self.api_key,
                    timeout=self.timeout
                )
            
            self._connected = True
            logger.info(f"Connected to Qdrant at {self.url or f'{self.host}:{self.port}'}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to Qdrant: {e}")
            raise QdrantConnectionError(f"Failed to connect to Qdrant: {e}", cause=e)

    def health_check(self) -> bool:
        """
        Check if Qdrant server is healthy and accessible.
        
        Returns:
            True if server is healthy, False otherwise
        """
        try:
            if not self._client:
                return False
                
            # Simple operation to verify connection
            self._client.get_collections()
            return True
            
        except Exception as e:
            logger.warning(f"Qdrant health check failed: {e}")
            return False

    def get_client(self) -> QdrantPythonClient:
        """
        Get the underlying Qdrant client instance.
        
        Returns:
            QdrantPythonClient instance
            
        Raises:
            QdrantConnectionError: If not connected
        """
        if not self._connected or not self._client:
            raise QdrantConnectionError("Not connected to Qdrant server")
        return self._client

    def close(self) -> None:
        """Close the connection and cleanup resources."""
        if self._client:
            try:
                self._client.close()
            except Exception as e:
                logger.warning(f"Error closing Qdrant connection: {e}")
            
        self._client = None
        self._connected = False
        logger.info("Qdrant connection closed")

    def __enter__(self):
        """Context manager entry - establish connection."""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - close connection."""
        self.close()
        return False  # Don't suppress exceptions

    @property
    def is_connected(self) -> bool:
        """Check if client is connected to Qdrant server."""
        return self._connected and self._client is not None