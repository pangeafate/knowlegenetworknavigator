"""
Test cases for MessageType enumeration.

Following Test-Driven Development principles, these tests define the expected
behavior of the MessageType enum before/after implementation.
"""
import pytest

from src.domain.enums.message_type import MessageType


class TestMessageType:
    """Test cases for MessageType enum functionality."""
    
    def test_message_type_enum_values(self):
        """Test that MessageType has expected enum values."""
        # Act & Assert
        assert MessageType.USER
        assert MessageType.SERVICE
        assert MessageType.DATE_MARKER
    
    def test_message_type_unique_values(self):
        """Test that all MessageType values are unique."""
        # Arrange
        values = [MessageType.USER, MessageType.SERVICE, MessageType.DATE_MARKER]
        
        # Act
        unique_values = set(values)
        
        # Assert
        assert len(unique_values) == len(values)
    
    def test_message_type_string_representation(self):
        """Test string representation of MessageType values."""
        # Act & Assert
        assert str(MessageType.USER) == "user"
        assert str(MessageType.SERVICE) == "service"
        assert str(MessageType.DATE_MARKER) == "date marker"
    
    def test_message_type_repr_representation(self):
        """Test repr representation of MessageType values."""
        # Act & Assert
        assert repr(MessageType.USER) == "MessageType.USER"
        assert repr(MessageType.SERVICE) == "MessageType.SERVICE"
        assert repr(MessageType.DATE_MARKER) == "MessageType.DATE_MARKER"
    
    def test_message_type_equality_comparison(self):
        """Test equality comparison between MessageType values."""
        # Act & Assert
        assert MessageType.USER == MessageType.USER
        assert MessageType.SERVICE == MessageType.SERVICE
        assert MessageType.DATE_MARKER == MessageType.DATE_MARKER
        
        # Test inequality
        assert MessageType.USER != MessageType.SERVICE
        assert MessageType.USER != MessageType.DATE_MARKER
        assert MessageType.SERVICE != MessageType.DATE_MARKER
    
    def test_message_type_hashable(self):
        """Test that MessageType values can be used as dict keys."""
        # Arrange
        type_dict = {
            MessageType.USER: "user_messages",
            MessageType.SERVICE: "service_messages",
            MessageType.DATE_MARKER: "date_markers"
        }
        
        # Act & Assert
        assert type_dict[MessageType.USER] == "user_messages"
        assert type_dict[MessageType.SERVICE] == "service_messages"
        assert type_dict[MessageType.DATE_MARKER] == "date_markers"
    
    def test_message_type_in_set(self):
        """Test that MessageType values work correctly in sets."""
        # Arrange
        type_set = {MessageType.USER, MessageType.SERVICE, MessageType.USER}
        
        # Act & Assert
        assert len(type_set) == 2  # USER should be deduplicated
        assert MessageType.USER in type_set
        assert MessageType.SERVICE in type_set
        assert MessageType.DATE_MARKER not in type_set
    
    def test_message_type_iteration(self):
        """Test that MessageType enum can be iterated."""
        # Act
        all_types = list(MessageType)
        
        # Assert
        assert len(all_types) == 3
        assert MessageType.USER in all_types
        assert MessageType.SERVICE in all_types
        assert MessageType.DATE_MARKER in all_types
    
    def test_message_type_name_attribute(self):
        """Test that MessageType values have correct name attributes."""
        # Act & Assert
        assert MessageType.USER.name == "USER"
        assert MessageType.SERVICE.name == "SERVICE"
        assert MessageType.DATE_MARKER.name == "DATE_MARKER"
    
    def test_message_type_value_attribute(self):
        """Test that MessageType values have auto-generated values."""
        # Act & Assert
        # Values should be auto-generated and unique
        assert MessageType.USER.value != MessageType.SERVICE.value
        assert MessageType.USER.value != MessageType.DATE_MARKER.value
        assert MessageType.SERVICE.value != MessageType.DATE_MARKER.value
        
        # Values should be integers (from auto())
        assert isinstance(MessageType.USER.value, int)
        assert isinstance(MessageType.SERVICE.value, int)
        assert isinstance(MessageType.DATE_MARKER.value, int)