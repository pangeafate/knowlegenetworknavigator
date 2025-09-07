"""
Unit tests for Neo4j Node Repository error handling and edge cases.

This module tests error conditions, exception handling, and edge cases
for the Knowledge Network Navigator Neo4j repository operations.

Test Coverage:
- Database connection errors
- Query execution errors
- Data validation errors
- Repository exception hierarchy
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


class TestRepositoryError:
    """Test cases for RepositoryError exception."""

    def test_repository_error_creation(self):
        """Test RepositoryError creation and inheritance."""
        error = RepositoryError("Repository operation failed")
        assert str(error) == "Repository operation failed"
        assert isinstance(error, Exception)

    def test_repository_error_edge_cases(self):
        """Test RepositoryError with edge cases."""
        # Empty message
        empty_error = RepositoryError("")
        assert str(empty_error) == ""
        
        # None message
        none_error = RepositoryError(None)
        assert str(none_error) == "None"


class TestNodeRepositoryErrorHandling:
    """Test cases for Node Repository error handling scenarios."""

    def setup_method(self):
        """Set up test fixtures."""
        mock_client = Mock()
        self.repository = NodeRepository(mock_client)

    def test_create_operations_errors(self):
        """Test error handling during create operations."""
        mock_client = Mock()
        mock_client.write_query.side_effect = Exception("Database connection failed")
        repository = NodeRepository(mock_client)
        
        person_data = PersonNode(
            id="user_1", name="John", first_seen=datetime.now(timezone.utc),
            last_seen=datetime.now(timezone.utc), message_count=1
        )
        message_data = MessageNode(
            id="msg_1", content="Hello", timestamp=datetime.now(timezone.utc),
            type="regular", language="en"
        )
        thread_data = ThreadNode(
            id="thread_1", started_at=datetime.now(timezone.utc),
            last_activity=datetime.now(timezone.utc),
            participant_count=3, message_count=10
        )
        
        # Test all create operations fail with RepositoryError
        with pytest.raises(RepositoryError):
            repository.create_person(person_data)
        
        with pytest.raises(RepositoryError):
            repository.create_message(message_data)
        
        with pytest.raises(RepositoryError):
            repository.create_thread(thread_data)

    def test_read_operations_errors(self):
        """Test error handling during read operations."""
        mock_client = Mock()
        mock_client.read_query.side_effect = ConnectionError("Network unavailable")
        repository = NodeRepository(mock_client)
        
        with pytest.raises(RepositoryError):
            repository.get_person_by_id("user_1")
        
        with pytest.raises(RepositoryError):
            repository.find_persons_by_name("John")
        
        with pytest.raises(RepositoryError):
            repository.find_messages_by_content("search term")

    def test_update_and_delete_errors(self):
        """Test error handling during update and delete operations."""
        mock_client = Mock()
        mock_client.write_query.side_effect = PermissionError("Insufficient privileges")
        repository = NodeRepository(mock_client)
        
        with pytest.raises(RepositoryError):
            repository.update_person("user_1", {"name": "Updated"})
        
        with pytest.raises(RepositoryError):
            repository.delete_message("msg_1")

    def test_batch_operations_errors(self):
        """Test error handling during batch operations."""
        mock_client = Mock()
        mock_client.write_query.side_effect = Exception("Duplicate key violation")
        repository = NodeRepository(mock_client)
        
        persons = [
            PersonNode(id="user_1", name="John", first_seen=datetime.now(timezone.utc),
                      last_seen=datetime.now(timezone.utc), message_count=1)
        ]
        messages = [
            MessageNode(id="msg_1", content="Hello", timestamp=datetime.now(timezone.utc),
                       type="regular", language="en")
        ]
        
        with pytest.raises(RepositoryError):
            repository.batch_create_persons(persons)
        
        with pytest.raises(RepositoryError):
            repository.batch_create_messages(messages)





