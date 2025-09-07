"""
Test cases for Message domain entity.

Following Test-Driven Development principles, these tests define the expected
behavior of the Message entity before implementation.
"""
import pytest
from datetime import datetime, timezone
from uuid import UUID

from src.domain.entities.message import Message
from src.domain.enums.message_type import MessageType


class TestMessage:
    """Test cases for Message entity creation and validation."""
    
    def test_message_creation_with_required_fields(self):
        """Test that a Message can be created with required fields."""
        # Arrange
        message_id = "msg_123"
        content = "Hello world!"
        timestamp = datetime.now(timezone.utc)
        author = "user123"
        message_type = MessageType.USER
        
        # Act
        message = Message(
            id=message_id,
            content=content,
            timestamp=timestamp,
            author=author,
            message_type=message_type
        )
        
        # Assert
        assert message.id == message_id
        assert message.content == content
        assert message.timestamp == timestamp
        assert message.author == author
        assert message.message_type == message_type
    
    def test_message_creation_with_optional_fields(self):
        """Test that a Message can be created with optional fields."""
        # Arrange
        message_id = "msg_456"
        content = "Reply message"
        timestamp = datetime.now(timezone.utc)
        author = "user456"
        message_type = MessageType.USER
        reply_to_id = "msg_123"
        thread_id = "thread_789"
        
        # Act
        message = Message(
            id=message_id,
            content=content,
            timestamp=timestamp,
            author=author,
            message_type=message_type,
            reply_to_id=reply_to_id,
            thread_id=thread_id
        )
        
        # Assert
        assert message.reply_to_id == reply_to_id
        assert message.thread_id == thread_id
    
    def test_message_equality_comparison(self):
        """Test that two Messages with same ID are considered equal."""
        # Arrange
        timestamp = datetime.now(timezone.utc)
        
        message1 = Message(
            id="msg_123",
            content="Test",
            timestamp=timestamp,
            author="user1",
            message_type=MessageType.USER
        )
        
        message2 = Message(
            id="msg_123",
            content="Different content",
            timestamp=timestamp,
            author="user2",
            message_type=MessageType.SERVICE
        )
        
        # Act & Assert
        assert message1 == message2  # Same ID should be equal
    
    def test_message_hash_consistency(self):
        """Test that Message can be used in sets and as dict keys."""
        # Arrange
        timestamp = datetime.now(timezone.utc)
        
        message = Message(
            id="msg_123",
            content="Test",
            timestamp=timestamp,
            author="user1",
            message_type=MessageType.USER
        )
        
        # Act & Assert
        message_set = {message, message}  # Should deduplicate
        assert len(message_set) == 1
        
        # Should be usable as dict key
        message_dict = {message: "value"}
        assert message_dict[message] == "value"
    
    def test_message_string_representation(self):
        """Test that Message has meaningful string representation."""
        # Arrange
        timestamp = datetime(2025, 9, 6, 12, 0, 0, tzinfo=timezone.utc)
        
        message = Message(
            id="msg_123",
            content="Hello world!",
            timestamp=timestamp,
            author="john_doe",
            message_type=MessageType.USER
        )
        
        # Act
        str_repr = str(message)
        
        # Assert
        assert "msg_123" in str_repr
        assert "john_doe" in str_repr
        assert "Hello world!" in str_repr
    
    def test_message_validation_empty_id(self):
        """Test that Message raises error for empty ID."""
        # Arrange & Act & Assert
        with pytest.raises(ValueError, match="Message ID cannot be empty"):
            Message(
                id="",
                content="Test",
                timestamp=datetime.now(timezone.utc),
                author="user1",
                message_type=MessageType.USER
            )
    
    def test_message_validation_empty_author(self):
        """Test that Message raises error for empty author."""
        # Arrange & Act & Assert
        with pytest.raises(ValueError, match="Author cannot be empty"):
            Message(
                id="msg_123",
                content="Test",
                timestamp=datetime.now(timezone.utc),
                author="",
                message_type=MessageType.USER
            )
    
    def test_message_timestamp_immutability(self):
        """Test that timestamp is properly handled for timezone awareness."""
        # Arrange
        naive_timestamp = datetime(2025, 9, 6, 12, 0, 0)  # No timezone
        
        # Act
        message = Message(
            id="msg_123",
            content="Test",
            timestamp=naive_timestamp,
            author="user1",
            message_type=MessageType.USER
        )
        
        # Assert - should convert to UTC if naive
        assert message.timestamp.tzinfo is not None
    
    def test_message_content_can_be_empty(self):
        """Test that Message allows empty content for service messages."""
        # Arrange & Act
        message = Message(
            id="msg_123",
            content="",
            timestamp=datetime.now(timezone.utc),
            author="system",
            message_type=MessageType.SERVICE
        )
        
        # Assert
        assert message.content == ""
        assert message.message_type == MessageType.SERVICE