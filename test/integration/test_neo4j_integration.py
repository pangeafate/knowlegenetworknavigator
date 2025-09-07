"""
Integration tests for Neo4j layer components.

Tests the complete Neo4j integration including client, schema manager,
and repository working together with mocked MCP tools.
"""
import pytest
from datetime import datetime, timezone
from unittest.mock import Mock, patch
from typing import Dict, List, Any

from src.infrastructure.databases.neo4j.neo4j_client import Neo4jClient
from src.infrastructure.databases.neo4j.schema_manager import SchemaManager
from src.infrastructure.databases.neo4j.node_models import PersonNode, MessageNode, ThreadNode


class TestNeo4jIntegration:
    """Integration tests for Neo4j layer components."""

    @patch('mcp__neo4j_database.get_neo4j_schema')
    @patch('mcp__neo4j_database.read_neo4j_cypher')
    @patch('mcp__neo4j_database.write_neo4j_cypher')
    def test_complete_neo4j_workflow(self, mock_write, mock_read, mock_schema):
        """Test complete workflow from client to repository operations."""
        
        # Setup mocks
        mock_schema.return_value = {
            "nodes": ["Person", "Message", "Thread"],
            "relationships": ["SENT", "REPLIED_TO", "BELONGS_TO"]
        }
        
        mock_read.return_value = [{"result": 1}]
        mock_write.return_value = []
        
        # Initialize components
        client = Neo4jClient("bolt://localhost:7687", "neo4j", "password")
        schema_manager = SchemaManager(client)
        
        # Test schema operations
        schema_info = client.get_schema()
        assert "nodes" in schema_info
        assert len(schema_info["nodes"]) == 3
        
        # Test health check
        assert client.health_check() is True
        
        # Test schema setup
        result = schema_manager.create_all_constraints()
        assert result is True
        
        # Verify mock calls
        mock_schema.assert_called()
        mock_read.assert_called()
        assert mock_write.call_count >= 3  # At least 3 constraints created

    @patch('mcp__neo4j_database.write_neo4j_cypher')
    @patch('mcp__neo4j_database.read_neo4j_cypher')
    def test_repository_operations_with_real_client(self, mock_read, mock_write):
        """Test repository operations using real client with mocked MCP."""
        from src.infrastructure.databases.neo4j.core_repository import CoreRepository
        
        # Setup mocks
        person_data = {
            "id": "user_1", "name": "John Doe",
            "first_seen": "2023-01-01T10:00:00", 
            "last_seen": "2023-01-02T15:30:00",
            "message_count": 5
        }
        
        mock_write.return_value = [{"p": person_data}]
        mock_read.return_value = [{"p": person_data}]
        
        # Initialize client and repository
        client = Neo4jClient("bolt://localhost:7687", "neo4j", "password")
        repository = CoreRepository(client)
        
        # Test person creation
        person = PersonNode(
            id="user_1",
            name="John Doe",
            first_seen=datetime(2023, 1, 1, 10, 0, 0),
            last_seen=datetime(2023, 1, 2, 15, 30, 0),
            message_count=5
        )
        
        created_person = repository.create_person(person)
        assert created_person is not None
        assert created_person.name == "John Doe"
        
        # Test person retrieval
        retrieved_person = repository.get_person_by_id("user_1")
        assert retrieved_person is not None
        assert retrieved_person.name == "John Doe"
        
        # Verify MCP calls
        mock_write.assert_called()
        mock_read.assert_called()

    def test_error_handling_integration(self):
        """Test error handling across components."""
        from src.infrastructure.databases.neo4j.neo4j_client import Neo4jConnectionError
        from src.infrastructure.databases.neo4j.schema_manager import ConstraintError
        from src.infrastructure.databases.neo4j.core_repository import RepositoryError
        
        # Test client error handling
        with pytest.raises(ValueError):
            Neo4jClient("invalid_uri", "neo4j", "password")
        
        # Test exception creation
        conn_error = Neo4jConnectionError("Connection failed")
        assert str(conn_error) == "Connection failed"
        
        constraint_error = ConstraintError("Constraint failed")
        assert str(constraint_error) == "Constraint failed"
        
        repo_error = RepositoryError("Repository failed")
        assert str(repo_error) == "Repository failed"

    def test_data_models_validation(self):
        """Test data model validation and creation."""
        now = datetime.now(timezone.utc)
        
        # Test PersonNode
        person = PersonNode(
            id="user_1",
            name="John Doe",
            first_seen=now,
            last_seen=now,
            message_count=10
        )
        assert person.id == "user_1"
        assert person.name == "John Doe"
        assert person.message_count == 10
        
        # Test MessageNode
        message = MessageNode(
            id="msg_1",
            content="Hello world",
            timestamp=now,
            type="regular",
            language="en"
        )
        assert message.id == "msg_1"
        assert message.content == "Hello world"
        assert message.type == "regular"
        
        # Test ThreadNode
        thread = ThreadNode(
            id="thread_1",
            started_at=now,
            last_activity=now,
            participant_count=5,
            message_count=20
        )
        assert thread.id == "thread_1"
        assert thread.participant_count == 5
        assert thread.message_count == 20