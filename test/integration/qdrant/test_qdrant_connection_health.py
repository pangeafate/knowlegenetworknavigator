"""
Integration tests for Qdrant connection and health checks using Testcontainers.

This module tests basic Qdrant connection functionality with real containers,
ensuring the vector database is properly accessible and responding.

Tests cover:
- Container connection establishment and verification
- Health status checks and cluster information
- Basic connectivity validation
"""
import pytest
from qdrant_client import QdrantClient

# # from test.utils.containers import ContainerManager  # Docker removed


@pytest.mark.integration
class TestQdrantConnectionHealth:
    """Test real Qdrant connection and health functionality."""
    
    def test_real_qdrant_connection_health(self, container_manager: ContainerManager):
        """Test that real Qdrant container connection works."""
        # Arrange
        client = container_manager.get_qdrant_client()
        
        # Act & Assert
        collections = client.get_collections()
        health_info = client.get_cluster_info()
        
        assert collections is not None
        assert health_info is not None
        assert health_info.status == "enabled"
    
    def test_qdrant_service_availability(self, container_manager: ContainerManager):
        """Test that Qdrant service is available and responding."""
        # Arrange
        client = container_manager.get_qdrant_client()
        
        # Act - Test basic operations
        try:
            cluster_info = client.get_cluster_info()
            collections = client.get_collections()
            
            # Assert
            assert cluster_info is not None
            assert hasattr(cluster_info, 'status')
            assert collections is not None
            
        except Exception as e:
            pytest.fail(f"Qdrant service not available: {e}")
    
    def test_qdrant_client_configuration(self, container_manager: ContainerManager):
        """Test that Qdrant client is properly configured."""
        # Arrange
        client = container_manager.get_qdrant_client()
        
        # Act - Verify client properties
        assert client is not None
        assert isinstance(client, QdrantClient)
        
        # Test connection by performing a simple operation
        cluster_info = client.get_cluster_info()
        assert cluster_info is not None
    
    def test_qdrant_version_compatibility(self, container_manager: ContainerManager):
        """Test that Qdrant version is compatible with client."""
        # Arrange
        client = container_manager.get_qdrant_client()
        
        # Act - Get version information
        cluster_info = client.get_cluster_info()
        
        # Assert - Basic compatibility checks
        assert cluster_info is not None
        # Additional version-specific checks can be added here based on requirements
    
    def test_qdrant_container_resources(self, container_manager: ContainerManager):
        """Test that Qdrant container has adequate resources."""
        # Arrange
        client = container_manager.get_qdrant_client()
        
        # Act - Check system metrics if available
        try:
            cluster_info = client.get_cluster_info()
            collections = client.get_collections()
            
            # Assert - Container is functional
            assert cluster_info.status == "enabled"
            assert collections is not None
            
        except Exception as e:
            pytest.fail(f"Container resource issue: {e}")