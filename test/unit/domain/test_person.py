"""
Test cases for Person domain entity.

Following Test-Driven Development principles, these tests define the expected
behavior of the Person entity before implementation.
"""
import pytest
from datetime import datetime, timezone

from src.domain.entities.person import Person


class TestPerson:
    """Test cases for Person entity creation and validation."""
    
    def test_person_creation_with_required_fields(self):
        """Test that a Person can be created with required fields."""
        # Arrange
        name = "John Doe"
        user_id = "user_123"
        first_seen = datetime.now(timezone.utc)
        last_seen = datetime.now(timezone.utc)
        
        # Act
        person = Person(
            name=name,
            user_id=user_id,
            first_seen=first_seen,
            last_seen=last_seen
        )
        
        # Assert
        assert person.name == name
        assert person.user_id == user_id
        assert person.first_seen == first_seen
        assert person.last_seen == last_seen
        assert person.message_count == 0  # Default value
    
    def test_person_creation_with_message_count(self):
        """Test that a Person can be created with message count."""
        # Arrange
        name = "Jane Doe"
        user_id = "user_456"
        first_seen = datetime.now(timezone.utc)
        last_seen = datetime.now(timezone.utc)
        message_count = 42
        
        # Act
        person = Person(
            name=name,
            user_id=user_id,
            first_seen=first_seen,
            last_seen=last_seen,
            message_count=message_count
        )
        
        # Assert
        assert person.message_count == message_count
    
    def test_person_equality_comparison(self):
        """Test that two Persons with same user_id are considered equal."""
        # Arrange
        timestamp = datetime.now(timezone.utc)
        
        person1 = Person(
            name="John Doe",
            user_id="user_123",
            first_seen=timestamp,
            last_seen=timestamp
        )
        
        person2 = Person(
            name="Johnny Doe",  # Different name
            user_id="user_123",  # Same user_id
            first_seen=timestamp,
            last_seen=timestamp,
            message_count=10
        )
        
        # Act & Assert
        assert person1 == person2  # Same user_id should be equal
    
    def test_person_hash_consistency(self):
        """Test that Person can be used in sets and as dict keys."""
        # Arrange
        timestamp = datetime.now(timezone.utc)
        
        person = Person(
            name="John Doe",
            user_id="user_123",
            first_seen=timestamp,
            last_seen=timestamp
        )
        
        # Act & Assert
        person_set = {person, person}  # Should deduplicate
        assert len(person_set) == 1
        
        # Should be usable as dict key
        person_dict = {person: "value"}
        assert person_dict[person] == "value"
    
    def test_person_string_representation(self):
        """Test that Person has meaningful string representation."""
        # Arrange
        person = Person(
            name="John Doe",
            user_id="user_123",
            first_seen=datetime(2025, 1, 1, tzinfo=timezone.utc),
            last_seen=datetime(2025, 9, 6, tzinfo=timezone.utc),
            message_count=42
        )
        
        # Act
        str_repr = str(person)
        
        # Assert
        assert "John Doe" in str_repr
        assert "user_123" in str_repr
        assert "42" in str_repr
    
    def test_person_validation_empty_name(self):
        """Test that Person raises error for empty name."""
        # Arrange & Act & Assert
        with pytest.raises(ValueError, match="Name cannot be empty"):
            Person(
                name="",
                user_id="user_123",
                first_seen=datetime.now(timezone.utc),
                last_seen=datetime.now(timezone.utc)
            )
    
    def test_person_validation_empty_user_id(self):
        """Test that Person raises error for empty user_id."""
        # Arrange & Act & Assert
        with pytest.raises(ValueError, match="User ID cannot be empty"):
            Person(
                name="John Doe",
                user_id="",
                first_seen=datetime.now(timezone.utc),
                last_seen=datetime.now(timezone.utc)
            )
    
    def test_person_validation_first_seen_after_last_seen(self):
        """Test that Person raises error when first_seen is after last_seen."""
        # Arrange
        first_seen = datetime(2025, 9, 6, tzinfo=timezone.utc)
        last_seen = datetime(2025, 1, 1, tzinfo=timezone.utc)  # Before first_seen
        
        # Act & Assert
        with pytest.raises(ValueError, match="first_seen cannot be after last_seen"):
            Person(
                name="John Doe",
                user_id="user_123",
                first_seen=first_seen,
                last_seen=last_seen
            )
    
    def test_person_validation_negative_message_count(self):
        """Test that Person raises error for negative message count."""
        # Arrange & Act & Assert
        with pytest.raises(ValueError, match="Message count cannot be negative"):
            Person(
                name="John Doe",
                user_id="user_123",
                first_seen=datetime.now(timezone.utc),
                last_seen=datetime.now(timezone.utc),
                message_count=-1
            )
    
    def test_person_timezone_handling(self):
        """Test that Person properly handles timezone-aware timestamps."""
        # Arrange
        naive_timestamp = datetime(2025, 9, 6, 12, 0, 0)  # No timezone
        
        # Act
        person = Person(
            name="John Doe",
            user_id="user_123",
            first_seen=naive_timestamp,
            last_seen=naive_timestamp
        )
        
        # Assert - should convert to UTC if naive
        assert person.first_seen.tzinfo is not None
        assert person.last_seen.tzinfo is not None
    
    def test_person_activity_duration_property(self):
        """Test that Person can calculate activity duration."""
        # Arrange
        first_seen = datetime(2025, 1, 1, tzinfo=timezone.utc)
        last_seen = datetime(2025, 9, 6, tzinfo=timezone.utc)
        
        person = Person(
            name="John Doe",
            user_id="user_123",
            first_seen=first_seen,
            last_seen=last_seen
        )
        
        # Act
        duration = person.activity_duration
        
        # Assert
        expected_days = (last_seen - first_seen).days
        assert duration.days == expected_days
    
    def test_person_is_active_method(self):
        """Test that Person can determine if they are recently active."""
        # Arrange
        now = datetime.now(timezone.utc)
        recent_time = now
        old_time = datetime(2020, 1, 1, tzinfo=timezone.utc)
        
        active_person = Person(
            name="Active User",
            user_id="active_123",
            first_seen=old_time,
            last_seen=recent_time
        )
        
        inactive_person = Person(
            name="Inactive User",
            user_id="inactive_456",
            first_seen=old_time,
            last_seen=old_time
        )
        
        # Act & Assert
        assert active_person.is_active(days_threshold=1) is True
        assert inactive_person.is_active(days_threshold=1) is False