"""
Unit tests for Neo4j Node Repository query operations.

This module tests complex query operations for Person, Message, and Thread nodes
including search patterns, relationship traversals, and batch operations.

Test Coverage:
- Pattern-based searches (name, content)
- Relationship-based queries (messages by person, messages in thread)
- Batch operations for creating multiple nodes
- Query result handling and data transformation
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


class TestNodeRepositoryQueries:
    """Test cases for Neo4j Node Repository query operations."""

    def setup_method(self):
        """Set up test fixtures."""
        mock_client = Mock()
        self.repository = NodeRepository(mock_client)

    def test_find_persons_by_name(self):
        """Test finding persons by name pattern."""
        mock_client = Mock()
        now = datetime.now(timezone.utc)
        mock_client.read_query.return_value = [
            {"p": {"id": "user_1", "name": "John Doe", "message_count": 5,
                   "first_seen": now.isoformat(), "last_seen": now.isoformat()}},
            {"p": {"id": "user_2", "name": "John Smith", "message_count": 3,
                   "first_seen": now.isoformat(), "last_seen": now.isoformat()}}
        ]
        repository = NodeRepository(mock_client)
        
        persons = repository.find_persons_by_name("John")
        
        assert len(persons) == 2
        assert all(person.name.startswith("John") for person in persons)
        
        # Verify read_query was called once with correct parameters
        mock_client.read_query.assert_called_once()
        call_args = mock_client.read_query.call_args
        
        # Validate Cypher query structure
        cypher_query = call_args[0][0]
        query_params = call_args[0][1] if len(call_args[0]) > 1 else {}
        
        assert "MATCH (p:Person)" in cypher_query
        assert "name" in cypher_query.lower()
        assert "john" in str(query_params).lower() or "John" in cypher_query
        
        # Verify query is efficient (uses appropriate WHERE clause)
        assert "WHERE" in cypher_query
        
        # Verify results have expected structure
        for person in persons:
            assert hasattr(person, 'name')
            assert hasattr(person, 'id')
            assert person.name is not None
            assert person.id is not None


    def test_find_messages_by_content(self):
        """Test finding messages by content pattern."""
        mock_client = Mock()
        now = datetime.now(timezone.utc)
        mock_client.read_query.return_value = [
            {"m": {"id": "msg_1", "content": "Hello world", "type": "regular",
                   "timestamp": now.isoformat(), "language": "en"}},
            {"m": {"id": "msg_2", "content": "Hello there", "type": "regular",
                   "timestamp": now.isoformat(), "language": "en"}}
        ]
        repository = NodeRepository(mock_client)
        
        messages = repository.find_messages_by_content("Hello")
        
        assert len(messages) == 2
        assert all("Hello" in message.content for message in messages)
        mock_client.read_query.assert_called_once()


    def test_get_messages_by_person(self):
        """Test retrieving messages by person ID."""
        mock_client = Mock()
        now = datetime.now(timezone.utc)
        mock_client.read_query.return_value = [
            {"m": {"id": "msg_1", "content": "First message", "type": "regular",
                   "timestamp": now.isoformat(), "language": "en"}},
            {"m": {"id": "msg_2", "content": "Second message", "type": "regular",
                   "timestamp": now.isoformat(), "language": "en"}}
        ]
        repository = NodeRepository(mock_client)
        
        messages = repository.get_messages_by_person("user_1")
        
        assert len(messages) == 2
        mock_client.read_query.assert_called_once()


    def test_get_messages_in_thread(self):
        """Test retrieving messages in a thread."""
        mock_client = Mock()
        mock_client.read_query.return_value = [
            {"m": {"id": "msg_1", "content": "Thread start", "timestamp": "2023-01-01T10:00:00Z",
                   "type": "regular", "language": "en"}},
            {"m": {"id": "msg_2", "content": "Thread reply", "timestamp": "2023-01-01T10:05:00Z",
                   "type": "regular", "language": "en"}}
        ]
        repository = NodeRepository(mock_client)
        
        messages = repository.get_messages_in_thread("thread_1")
        
        assert len(messages) == 2
        mock_client.read_query.assert_called_once()


    def test_batch_create_persons(self):
        """Test batch creation of Person nodes."""
        mock_client = Mock()
        mock_client.write_query.return_value = []
        repository = NodeRepository(mock_client)
        
        persons = [
            PersonNode(id="user_1", name="John", first_seen=datetime.now(timezone.utc), 
                      last_seen=datetime.now(timezone.utc), message_count=1),
            PersonNode(id="user_2", name="Jane", first_seen=datetime.now(timezone.utc),
                      last_seen=datetime.now(timezone.utc), message_count=2)
        ]
        
        result = repository.batch_create_persons(persons)
        
        assert result is True
        mock_client.write_query.assert_called_once()

    def test_batch_create_messages(self):
        """Test batch creation of Message nodes."""
        mock_client = Mock()
        mock_client.write_query.return_value = []
        repository = NodeRepository(mock_client)
        
        messages = [
            MessageNode(id="msg_1", content="First", timestamp=datetime.now(timezone.utc),
                       type="regular", language="en"),
            MessageNode(id="msg_2", content="Second", timestamp=datetime.now(timezone.utc),
                       type="regular", language="en")
        ]
        
        result = repository.batch_create_messages(messages)
        
        assert result is True
        mock_client.write_query.assert_called_once()


