"""Test infrastructure verification tests.

This module contains tests to verify that our test infrastructure
is working correctly, including container management and mocking.
"""

import pytest
from typing import Any

# from test.utils.containers import ContainerManager  # Docker removed
from test.utils.mocks import (
    MockNeo4jDriver,
    MockQdrantClient,
    DatabaseMockFactory
)


class TestMockInfrastructure:
    """Test the mocking infrastructure."""
    
    def test_mock_neo4j_driver_creation(self, mock_neo4j_driver: MockNeo4jDriver):
        """Test that mock Neo4j driver can be created and used."""
        # Test driver creation
        assert mock_neo4j_driver is not None
        assert not mock_neo4j_driver.closed
        
        # Test session creation
        session = mock_neo4j_driver.session()
        assert session is not None
        assert not session.closed
        
        # Test basic query execution
        result = session.run("RETURN 1 as test")
        assert result is not None
        
        # Test session cleanup
        session.close()
        assert session.closed
        
    def test_mock_neo4j_query_results(self, mock_neo4j_driver: MockNeo4jDriver):
        """Test that mock Neo4j can return predefined results."""
        session = mock_neo4j_driver.session()
        
        # Set up mock result
        test_query = "MATCH (n) RETURN n"
        test_result = [{"n": {"id": "1", "name": "Test Node"}}]
        session.set_query_result(test_query, test_result)
        
        # Execute query and verify result
        result = session.run(test_query)
        assert len(result) == 1
        assert result.single()["n"]["id"] == "1"
        assert result.single()["n"]["name"] == "Test Node"
        
        session.close()
        
    def test_mock_qdrant_client_creation(self, mock_qdrant_client: MockQdrantClient):
        """Test that mock Qdrant client can be created and used."""
        # Test client creation
        assert mock_qdrant_client is not None
        assert not mock_qdrant_client.closed
        
        # Test collection operations
        collections = mock_qdrant_client.get_collections()
        assert isinstance(collections, list)
        assert len(collections) == 0  # Initially empty
        
    def test_mock_qdrant_collection_operations(self, mock_qdrant_client: MockQdrantClient):
        """Test that mock Qdrant can handle collection operations."""
        from qdrant_client.models import VectorParams, Distance
        
        # Create collection
        collection_name = "test_collection"
        result = mock_qdrant_client.create_collection(
            collection_name,
            VectorParams(size=384, distance=Distance.COSINE)
        )
        assert result is True
        
        # Verify collection exists
        collections = mock_qdrant_client.get_collections()
        assert len(collections) == 1
        assert collections[0].name == collection_name
        
        # Delete collection
        result = mock_qdrant_client.delete_collection(collection_name)
        assert result is True
        
        # Verify collection is gone
        collections = mock_qdrant_client.get_collections()
        assert len(collections) == 0
        
    def test_database_mock_factory(self):
        """Test the database mock factory."""
        # Test Neo4j mocks
        neo4j_mocks = DatabaseMockFactory.create_neo4j_mocks(with_data=True)
        assert "driver" in neo4j_mocks
        assert "session" in neo4j_mocks
        
        driver = neo4j_mocks["driver"]
        session = neo4j_mocks["session"]
        
        # Verify sample data is present
        executed_queries = session.get_executed_queries()
        assert len(executed_queries) == 0  # No queries executed yet
        
        # Test Qdrant mocks
        qdrant_mocks = DatabaseMockFactory.create_qdrant_mocks(with_collections=True)
        assert "client" in qdrant_mocks
        
        client = qdrant_mocks["client"]
        collections = client.get_collections()
        assert len(collections) == 1  # Sample collection created
        assert collections[0].name == "test_collection"


@pytest.mark.integration
class TestContainerInfrastructure:
    """Test the container infrastructure (integration tests)."""
    
    def test_container_manager_lifecycle(self, container_manager: ContainerManager):
        """Test container manager can start and manage containers."""
        # Note: Container startup is handled by the fixture
        # We just verify we can get clients
        
        # Test Neo4j client
        neo4j_client = container_manager.get_neo4j_client()
        assert neo4j_client is not None
        
        # Test Qdrant client  
        qdrant_client = container_manager.get_qdrant_client()
        assert qdrant_client is not None
        
    def test_neo4j_integration(self, neo4j_client: Any):
        """Test Neo4j integration through containers."""
        with neo4j_client.session() as session:
            # Test basic connectivity
            result = session.run("RETURN 1 as test")
            assert result.single()["test"] == 1
            
            # Test node creation
            session.run(
                "CREATE (n:TestNode {id: $id, name: $name})",
                id="test_123",
                name="Integration Test Node"
            )
            
            # Test node retrieval
            result = session.run(
                "MATCH (n:TestNode {id: $id}) RETURN n",
                id="test_123"
            )
            node = result.single()["n"]
            assert node["id"] == "test_123"
            assert node["name"] == "Integration Test Node"
            
    def test_qdrant_integration(self, qdrant_client):
        """Test Qdrant integration through containers."""
        from qdrant_client.models import VectorParams, Distance
        
        # Test basic connectivity
        collections = qdrant_client.get_collections()
        assert isinstance(collections, list)
        
        # Test collection creation
        collection_name = "integration_test_collection"
        qdrant_client.create_collection(
            collection_name,
            VectorParams(size=384, distance=Distance.COSINE)
        )
        
        # Test collection exists
        collections = qdrant_client.get_collections()
        collection_names = [c.name for c in collections]
        assert collection_name in collection_names
        
        # Test vector insertion
        test_vectors = [
            {
                "id": "test_vec_1",
                "vector": [0.1] * 384,
                "payload": {"content": "Test content 1"}
            }
        ]
        
        result = qdrant_client.upsert(collection_name, test_vectors)
        assert result["status"] == "completed"
        
    def test_database_reset(self, container_manager: ContainerManager):
        """Test that databases can be reset between tests."""
        # Create some data
        neo4j_client = container_manager.get_neo4j_client()
        with neo4j_client.session() as session:
            session.run("CREATE (n:TestReset {id: 'reset_test'})")
            
        # Reset databases
        container_manager.reset_databases()
        
        # Verify data is gone
        with neo4j_client.session() as session:
            result = session.run("MATCH (n:TestReset) RETURN count(n) as count")
            assert result.single()["count"] == 0


class TestFixtureIntegration:
    """Test that fixtures work correctly together."""
    
    def test_sample_data_fixtures(
        self,
        sample_message_data,
        sample_person_data,
        sample_chat_data,
        sample_vector_data
    ):
        """Test that sample data fixtures provide expected data."""
        # Test message data
        assert "id" in sample_message_data
        assert "content" in sample_message_data
        assert sample_message_data["id"] == "msg_123"
        
        # Test person data
        assert "id" in sample_person_data
        assert "name" in sample_person_data
        assert sample_person_data["id"] == "person_123"
        
        # Test chat data
        assert "id" in sample_chat_data
        assert "title" in sample_chat_data
        assert sample_chat_data["id"] == "chat_123"
        
        # Test vector data
        assert "id" in sample_vector_data
        assert "vector" in sample_vector_data
        assert len(sample_vector_data["vector"]) == 384
        
    def test_temp_data_dir(self, temp_data_dir, sample_html_file):
        """Test that temporary data directory fixtures work."""
        assert temp_data_dir.exists()
        assert temp_data_dir.is_dir()
        
        assert sample_html_file.exists()
        assert sample_html_file.is_file()
        
        content = sample_html_file.read_text()
        assert "Test User" in content
        assert "Hello world!" in content
        
    def test_database_mocks_fixture(self, database_mocks, database_mocks_with_data):
        """Test database mocks fixtures."""
        # Test empty mocks
        assert "neo4j" in database_mocks
        assert "qdrant" in database_mocks
        
        # Test mocks with data
        assert "neo4j" in database_mocks_with_data
        assert "qdrant" in database_mocks_with_data
        
        # Verify data is present in the data version
        qdrant_client = database_mocks_with_data["qdrant"]["client"]
        collections = qdrant_client.get_collections()
        assert len(collections) > 0


@pytest.mark.performance
class TestPerformanceMonitoring:
    """Test performance monitoring features."""
    
    def test_fast_operation(self):
        """Test a fast operation (should not trigger performance warning)."""
        import time
        time.sleep(0.001)  # 1ms - should be fine
        assert True
        
    @pytest.mark.slow
    def test_slow_operation(self):
        """Test a slow operation (should trigger performance warning)."""
        import time
        time.sleep(1.1)  # 1.1s - should trigger warning
        assert True


class TestErrorHandling:
    """Test error handling in the test infrastructure."""
    
    def test_mock_error_handling(self, mock_neo4j_driver: MockNeo4jDriver):
        """Test that mocks handle errors correctly."""
        session = mock_neo4j_driver.session()
        session.close()
        
        # Should raise error when trying to use closed session
        with pytest.raises(RuntimeError, match="Cannot run query on closed session"):
            session.run("RETURN 1")
            
    def test_mock_qdrant_error_handling(self, mock_qdrant_client: MockQdrantClient):
        """Test that Qdrant mock handles errors correctly."""
        # Should raise error when trying to use non-existent collection
        with pytest.raises(ValueError, match="Collection nonexistent does not exist"):
            mock_qdrant_client.search("nonexistent", [0.1] * 384)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])