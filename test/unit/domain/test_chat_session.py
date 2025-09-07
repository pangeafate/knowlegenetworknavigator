"""
Test cases for ChatSession domain entity.

Following Test-Driven Development principles, these tests define the expected
behavior of the ChatSession entity before implementation.
"""
import pytest
from datetime import datetime, timezone, timedelta
from typing import Set

from src.domain.entities.chat_session import ChatSession


class TestChatSession:
    """Test cases for ChatSession entity creation and validation."""
    
    def test_chat_session_creation_with_required_fields(self):
        """Test that a ChatSession can be created with required fields."""
        # Arrange
        chat_name = "Developer Chat"
        start_date = datetime(2025, 1, 1, tzinfo=timezone.utc)
        end_date = datetime(2025, 9, 6, tzinfo=timezone.utc)
        participants = {"user_123", "user_456", "user_789"}
        
        # Act
        session = ChatSession(
            chat_name=chat_name,
            start_date=start_date,
            end_date=end_date,
            participants=participants
        )
        
        # Assert
        assert session.chat_name == chat_name
        assert session.start_date == start_date
        assert session.end_date == end_date
        assert session.participants == participants
        assert session.message_count == 0  # Default value
    
    def test_chat_session_creation_with_optional_fields(self):
        """Test that a ChatSession can be created with optional fields."""
        # Arrange
        chat_name = "Gaming Group"
        start_date = datetime(2025, 1, 1, tzinfo=timezone.utc)
        end_date = datetime(2025, 9, 6, tzinfo=timezone.utc)
        participants = {"user_123", "user_456"}
        message_count = 1500
        description = "A group for gaming discussions"
        
        # Act
        session = ChatSession(
            chat_name=chat_name,
            start_date=start_date,
            end_date=end_date,
            participants=participants,
            message_count=message_count,
            description=description
        )
        
        # Assert
        assert session.message_count == message_count
        assert session.description == description
    
    def test_chat_session_equality_comparison(self):
        """Test that two ChatSessions with same name and dates are equal."""
        # Arrange
        start_date = datetime(2025, 1, 1, tzinfo=timezone.utc)
        end_date = datetime(2025, 9, 6, tzinfo=timezone.utc)
        
        session1 = ChatSession(
            chat_name="Developer Chat",
            start_date=start_date,
            end_date=end_date,
            participants={"user_123", "user_456"}
        )
        
        session2 = ChatSession(
            chat_name="Developer Chat",
            start_date=start_date,
            end_date=end_date,
            participants={"user_789"},  # Different participants
            message_count=100  # Different count
        )
        
        # Act & Assert
        assert session1 == session2  # Same name and dates should be equal
    
    def test_chat_session_hash_consistency(self):
        """Test that ChatSession can be used in sets and as dict keys."""
        # Arrange
        start_date = datetime(2025, 1, 1, tzinfo=timezone.utc)
        end_date = datetime(2025, 9, 6, tzinfo=timezone.utc)
        
        session = ChatSession(
            chat_name="Developer Chat",
            start_date=start_date,
            end_date=end_date,
            participants={"user_123"}
        )
        
        # Act & Assert
        session_set = {session, session}  # Should deduplicate
        assert len(session_set) == 1
        
        # Should be usable as dict key
        session_dict = {session: "value"}
        assert session_dict[session] == "value"
    
    def test_chat_session_string_representation(self):
        """Test that ChatSession has meaningful string representation."""
        # Arrange
        session = ChatSession(
            chat_name="Developer Chat",
            start_date=datetime(2025, 1, 1, tzinfo=timezone.utc),
            end_date=datetime(2025, 9, 6, tzinfo=timezone.utc),
            participants={"user_123", "user_456", "user_789"},
            message_count=1500
        )
        
        # Act
        str_repr = str(session)
        
        # Assert
        assert "Developer Chat" in str_repr
        assert "3 participants" in str_repr
        assert "1500 messages" in str_repr
    
    def test_chat_session_validation_empty_chat_name(self):
        """Test that ChatSession raises error for empty chat name."""
        # Arrange & Act & Assert
        with pytest.raises(ValueError, match="Chat name cannot be empty"):
            ChatSession(
                chat_name="",
                start_date=datetime.now(timezone.utc),
                end_date=datetime.now(timezone.utc),
                participants={"user_123"}
            )
    
    def test_chat_session_validation_empty_participants(self):
        """Test that ChatSession raises error for empty participants."""
        # Arrange & Act & Assert
        with pytest.raises(ValueError, match="Participants cannot be empty"):
            ChatSession(
                chat_name="Test Chat",
                start_date=datetime.now(timezone.utc),
                end_date=datetime.now(timezone.utc),
                participants=set()
            )
    
    def test_chat_session_validation_start_after_end(self):
        """Test that ChatSession raises error when start_date is after end_date."""
        # Arrange
        start_date = datetime(2025, 9, 6, tzinfo=timezone.utc)
        end_date = datetime(2025, 1, 1, tzinfo=timezone.utc)  # Before start_date
        
        # Act & Assert
        with pytest.raises(ValueError, match="start_date cannot be after end_date"):
            ChatSession(
                chat_name="Test Chat",
                start_date=start_date,
                end_date=end_date,
                participants={"user_123"}
            )
    
    def test_chat_session_validation_negative_message_count(self):
        """Test that ChatSession raises error for negative message count."""
        # Arrange & Act & Assert
        with pytest.raises(ValueError, match="Message count cannot be negative"):
            ChatSession(
                chat_name="Test Chat",
                start_date=datetime.now(timezone.utc),
                end_date=datetime.now(timezone.utc),
                participants={"user_123"},
                message_count=-1
            )
    
    def test_chat_session_timezone_handling(self):
        """Test that ChatSession properly handles timezone-aware timestamps."""
        # Arrange
        naive_start = datetime(2025, 1, 1, 12, 0, 0)  # No timezone
        naive_end = datetime(2025, 9, 6, 12, 0, 0)    # No timezone
        
        # Act
        session = ChatSession(
            chat_name="Test Chat",
            start_date=naive_start,
            end_date=naive_end,
            participants={"user_123"}
        )
        
        # Assert - should convert to UTC if naive
        assert session.start_date.tzinfo is not None
        assert session.end_date.tzinfo is not None
    
    def test_chat_session_duration_property(self):
        """Test that ChatSession can calculate session duration."""
        # Arrange
        start_date = datetime(2025, 1, 1, tzinfo=timezone.utc)
        end_date = datetime(2025, 9, 6, tzinfo=timezone.utc)
        
        session = ChatSession(
            chat_name="Test Chat",
            start_date=start_date,
            end_date=end_date,
            participants={"user_123"}
        )
        
        # Act
        duration = session.duration
        
        # Assert
        expected_days = (end_date - start_date).days
        assert duration.days == expected_days
    
    def test_chat_session_participant_count_property(self):
        """Test that ChatSession can count participants."""
        # Arrange
        participants = {"user_123", "user_456", "user_789", "user_000"}
        
        session = ChatSession(
            chat_name="Test Chat",
            start_date=datetime.now(timezone.utc),
            end_date=datetime.now(timezone.utc),
            participants=participants
        )
        
        # Act
        count = session.participant_count
        
        # Assert
        assert count == 4
    
    def test_chat_session_has_participant_method(self):
        """Test that ChatSession can check if user is participant."""
        # Arrange
        participants = {"user_123", "user_456", "user_789"}
        
        session = ChatSession(
            chat_name="Test Chat",
            start_date=datetime.now(timezone.utc),
            end_date=datetime.now(timezone.utc),
            participants=participants
        )
        
        # Act & Assert
        assert session.has_participant("user_123") is True
        assert session.has_participant("user_456") is True
        assert session.has_participant("user_999") is False
    
    def test_chat_session_add_participant_method(self):
        """Test that ChatSession can add new participants."""
        # Arrange
        participants = {"user_123", "user_456"}
        
        session = ChatSession(
            chat_name="Test Chat",
            start_date=datetime.now(timezone.utc),
            end_date=datetime.now(timezone.utc),
            participants=participants
        )
        
        # Act
        updated_session = session.add_participant("user_789")
        
        # Assert
        assert updated_session.has_participant("user_789") is True
        assert updated_session.participant_count == 3
        # Original session should remain unchanged (immutable)
        assert session.participant_count == 2