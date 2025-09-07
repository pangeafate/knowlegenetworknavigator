"""
Unit tests for Neo4j Node Repository CRUD operations.

This module tests create, read, update, and delete operations for Person, Message, 
and Thread nodes using the Knowledge Network Navigator schema.

Test Coverage:
- Node creation operations
- Node retrieval by ID
- Node update operations  
- Node deletion operations
- Basic error handling for CRUD operations
"""
import pytest
from datetime import datetime, timezone
from unittest.mock import Mock

from src.infrastructure.databases.neo4j.node_repository import (
    NodeRepository,
    PersonNode,
    MessageNode,
    ThreadNode,
    RepositoryError
)


class TestNodeRepositoryCRUD:
    """Test cases for Neo4j Node Repository CRUD operations."""

    def setup_method(self):
        """Set up test fixtures."""
        mock_client = Mock()
        self.repository = NodeRepository(mock_client)

    def test_node_repository_initialization(self):
        """Test NodeRepository initialization with Neo4j client."""
        mock_client = Mock()
        repository = NodeRepository(mock_client)
        assert repository.client == mock_client

    def test_create_nodes(self):
        """Test creation of Person, Message, and Thread nodes."""
        mock_client = Mock()
        repository = NodeRepository(mock_client)
        now = datetime.now(timezone.utc)
        
        # Test person creation
        mock_client.write_query.return_value = [{"p": {
            "id": "user_1", "name": "John Doe", "message_count": 5,
            "first_seen": now.isoformat(), "last_seen": now.isoformat()
        }}]
        person_data = PersonNode(id="user_1", name="John Doe", first_seen=now,
                               last_seen=now, message_count=5)
        person_result = repository.create_person(person_data)
        assert person_result is not None
        assert person_result.id == "user_1"
        
        # Test message creation
        mock_client.write_query.return_value = [{"m": {
            "id": "msg_1", "content": "Hello world", "type": "regular",
            "timestamp": now.isoformat(), "language": "en"
        }}]
        message_data = MessageNode(id="msg_1", content="Hello world", timestamp=now,
                                 type="regular", language="en")
        message_result = repository.create_message(message_data)
        assert message_result is not None
        assert message_result.id == "msg_1"
        
        # Test thread creation
        mock_client.write_query.return_value = [{"t": {
            "id": "thread_1", "participant_count": 3, "message_count": 10,
            "started_at": now.isoformat(), "last_activity": now.isoformat()
        }}]
        thread_data = ThreadNode(id="thread_1", started_at=now, last_activity=now,
                               participant_count=3, message_count=10)
        thread_result = repository.create_thread(thread_data)
        assert thread_result is not None
        assert thread_result.id == "thread_1"

    def test_get_nodes_by_id(self):
        """Test retrieving Person, Message, and Thread nodes by ID."""
        mock_client = Mock()
        repository = NodeRepository(mock_client)
        
        # Test person retrieval
        mock_client.read_query.return_value = [{
            "p": {"id": "user_1", "name": "John Doe", "message_count": 5,
                  "first_seen": "2023-01-01T10:00:00Z", "last_seen": "2023-01-02T15:30:00Z"}
        }]
        person = repository.get_person_by_id("user_1")
        assert person is not None
        assert person.id == "user_1"
        
        # Test message retrieval
        mock_client.read_query.return_value = [{
            "m": {"id": "msg_1", "content": "Hello world", "type": "regular",
                  "timestamp": "2023-01-01T10:00:00Z", "language": "en"}
        }]
        message = repository.get_message_by_id("msg_1")
        assert message is not None
        assert message.id == "msg_1"
        
        # Test thread retrieval
        mock_client.read_query.return_value = [{
            "t": {"id": "thread_1", "participant_count": 3, "message_count": 10,
                  "started_at": "2023-01-01T10:00:00Z", "last_activity": "2023-01-02T15:30:00Z"}
        }]
        thread = repository.get_thread_by_id("thread_1")
        assert thread is not None
        assert thread.id == "thread_1"

    def test_update_operations(self):
        """Test updating Person and Message nodes."""
        mock_client = Mock()
        repository = NodeRepository(mock_client)
        now = datetime.now(timezone.utc)
        
        # Test person update
        mock_client.write_query.return_value = [{"p": {
            "id": "user_1", "name": "John Updated", "message_count": 5,
            "first_seen": now.isoformat(), "last_seen": now.isoformat()
        }}]
        result_person = repository.update_person("user_1", {"name": "John Updated"})
        assert result_person is not None
        assert result_person.name == "John Updated"
        
        # Test message update
        mock_client.write_query.return_value = [{"m": {
            "id": "msg_1", "type": "edited", "content": "Hello world",
            "timestamp": now.isoformat(), "language": "en"
        }}]
        result_message = repository.update_message("msg_1", {"type": "edited"})
        assert result_message is not None
        assert result_message.type == "edited"

    def test_delete_operations(self):
        """Test deleting Person and Message nodes."""
        mock_client = Mock()
        mock_client.write_query.return_value = []
        repository = NodeRepository(mock_client)
        
        # Test person deletion
        result_person = repository.delete_person("user_1")
        assert result_person is True
        
        # Test message deletion
        result_message = repository.delete_message("msg_1")
        assert result_message is True

    def test_node_not_found(self):
        """Test handling when node is not found."""
        mock_client = Mock()
        mock_client.read_query.return_value = []
        repository = NodeRepository(mock_client)
        
        person = repository.get_person_by_id("nonexistent")
        
        assert person is None