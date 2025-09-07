"""
Test module for PersonFactory following TDD principles.

This test module verifies that PersonFactory can create realistic person
data with proper validation, activity patterns, and relationships.
"""
import pytest
from datetime import datetime, timezone, timedelta
from typing import List

from test.factories.person_factory import PersonFactory
from src.domain.entities.person import Person


class TestPersonFactory:
    """Test cases for PersonFactory data generation."""
    
    def test_create_single_person(self):
        """Test creating a single person with default parameters."""
        person = PersonFactory.create()
        
        assert isinstance(person, Person)
        assert len(person.name) > 0
        assert len(person.user_id) > 0
        assert isinstance(person.first_seen, datetime)
        assert isinstance(person.last_seen, datetime)
        assert person.first_seen.tzinfo is not None
        assert person.last_seen.tzinfo is not None
        assert person.first_seen <= person.last_seen
        assert person.message_count >= 0
    
    def test_create_person_with_custom_attributes(self):
        """Test creating a person with custom attributes."""
        custom_name = "Test User"
        custom_user_id = "test_user_123"
        custom_first_seen = datetime(2023, 1, 1, tzinfo=timezone.utc)
        custom_last_seen = datetime(2023, 6, 15, tzinfo=timezone.utc)
        custom_message_count = 50
        
        person = PersonFactory.create(
            name=custom_name,
            user_id=custom_user_id,
            first_seen=custom_first_seen,
            last_seen=custom_last_seen,
            message_count=custom_message_count
        )
        
        assert person.name == custom_name
        assert person.user_id == custom_user_id
        assert person.first_seen == custom_first_seen
        assert person.last_seen == custom_last_seen
        assert person.message_count == custom_message_count
    
    def test_create_batch_persons(self):
        """Test creating multiple persons in a batch."""
        batch_size = 10
        persons = PersonFactory.create_batch(batch_size)
        
        assert len(persons) == batch_size
        assert all(isinstance(person, Person) for person in persons)
        
        # Check that persons have unique user IDs
        user_ids = [person.user_id for person in persons]
        assert len(set(user_ids)) == batch_size
        
        # Check that names vary realistically
        names = [person.name for person in persons]
        assert len(set(names)) >= batch_size * 0.8  # At least 80% should be unique
    
    def test_create_active_users(self):
        """Test creating persons with recent activity patterns."""
        persons = PersonFactory.create_active_users(count=5)
        
        assert len(persons) == 5
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=30)
        
        # All should be recently active
        for person in persons:
            assert person.last_seen >= cutoff_date
            assert person.is_active(days_threshold=30)
    
    def test_create_with_activity_patterns(self):
        """Test creating persons with different activity patterns."""
        # Heavy users
        heavy_users = PersonFactory.create_with_activity_pattern(
            count=3,
            pattern="heavy_user"
        )
        
        for person in heavy_users:
            assert person.message_count >= 100
            assert person.activity_duration.days >= 30
        
        # Occasional users
        occasional_users = PersonFactory.create_with_activity_pattern(
            count=3,
            pattern="occasional"
        )
        
        for person in occasional_users:
            assert person.message_count < 50
        
        # New users
        new_users = PersonFactory.create_with_activity_pattern(
            count=3,
            pattern="new_user"
        )
        
        recent_threshold = datetime.now(timezone.utc) - timedelta(days=7)
        for person in new_users:
            assert person.first_seen >= recent_threshold
            assert person.message_count < 20
    
    def test_create_conversation_participants(self):
        """Test creating persons who participate in conversations together."""
        participants = PersonFactory.create_conversation_participants(
            count=5,
            conversation_duration_days=60
        )
        
        assert len(participants) == 5
        
        # All should have overlapping activity periods
        earliest_last_seen = min(p.last_seen for p in participants)
        latest_first_seen = max(p.first_seen for p in participants)
        
        # There should be overlap in their active periods
        assert earliest_last_seen >= latest_first_seen
    
    def test_create_with_expertise_indicators(self):
        """Test creating persons with names indicating expertise areas."""
        # Tech-oriented names
        tech_persons = PersonFactory.create_with_expertise(
            count=5,
            expertise_area="technology"
        )
        
        tech_indicators = ["dev", "tech", "code", "admin", "eng", "api"]
        for person in tech_persons:
            name_lower = person.name.lower()
            # At least some should have tech-related indicators
        
        assert any(
            any(indicator in person.name.lower() or indicator in person.user_id.lower()
                for indicator in tech_indicators)
            for person in tech_persons
        )
    
    def test_create_realistic_activity_timeline(self):
        """Test that persons have realistic activity timelines."""
        persons = PersonFactory.create_batch(20)
        
        for person in persons:
            # Activity duration should be realistic
            duration = person.activity_duration
            assert duration.total_seconds() >= 0
            
            # Message count should be reasonable for activity duration
            if duration.days > 0:
                messages_per_day = person.message_count / max(duration.days, 1)
                assert messages_per_day <= 100  # No more than 100 messages per day average
    
    def test_create_with_consistent_naming(self):
        """Test that person names follow consistent patterns."""
        persons = PersonFactory.create_batch(30)
        
        # Should have variety in naming patterns
        full_names = [p for p in persons if " " in p.name]
        single_names = [p for p in persons if " " not in p.name]
        
        assert len(full_names) > 0
        assert len(single_names) > 0
        
        # Names should not be too long or too short
        for person in persons:
            assert 2 <= len(person.name) <= 50
            assert 3 <= len(person.user_id) <= 30
    
    def test_create_user_id_patterns(self):
        """Test that user IDs follow realistic patterns."""
        persons = PersonFactory.create_batch(50)
        user_ids = [person.user_id for person in persons]
        
        # Should have variety in user ID patterns
        numeric_ids = [uid for uid in user_ids if any(char.isdigit() for char in uid)]
        underscore_ids = [uid for uid in user_ids if "_" in uid]
        
        assert len(numeric_ids) > len(user_ids) * 0.3  # At least 30% with numbers
        assert len(underscore_ids) > len(user_ids) * 0.2  # At least 20% with underscores


class TestPersonFactoryRelationships:
    """Test person factory relationship and constraint handling."""
    
    def test_create_message_count_consistency(self):
        """Test that message counts are consistent with activity patterns."""
        persons = PersonFactory.create_batch(10)
        
        for person in persons:
            # More active persons should generally have more messages
            if person.activity_duration.days > 90:  # Long-term users
                assert person.message_count >= 10  # Should have some messages
    
    def test_create_temporal_constraints(self):
        """Test that temporal constraints are respected."""
        start_date = datetime(2023, 1, 1, tzinfo=timezone.utc)
        end_date = datetime(2023, 12, 31, tzinfo=timezone.utc)
        
        persons = PersonFactory.create_batch(
            count=10,
            activity_period=(start_date, end_date)
        )
        
        for person in persons:
            assert start_date <= person.first_seen <= end_date
            assert start_date <= person.last_seen <= end_date
    
    def test_create_group_dynamics(self):
        """Test creating persons with group interaction patterns."""
        group = PersonFactory.create_group_with_dynamics(
            size=8,
            group_type="study_group"
        )
        
        assert len(group) == 8
        
        # Should have realistic distribution of activity levels
        message_counts = [person.message_count for person in group]
        assert max(message_counts) > min(message_counts)  # Some variety
        
        # Most should have overlapping active periods (study group timeline)
        first_seen_dates = [person.first_seen for person in group]
        last_seen_dates = [person.last_seen for person in group]
        
        # Group should have formed within a reasonable timeframe
        group_formation_span = max(first_seen_dates) - min(first_seen_dates)
        assert group_formation_span <= timedelta(days=30)


class TestPersonFactoryEdgeCases:
    """Test edge cases and boundary conditions."""
    
    def test_create_minimal_activity_person(self):
        """Test creating person with minimal activity."""
        person = PersonFactory.create_minimal_activity()
        
        assert person.message_count <= 5
        assert person.activity_duration <= timedelta(days=7)
    
    def test_create_maximum_activity_person(self):
        """Test creating person with high activity."""
        person = PersonFactory.create_high_activity()
        
        assert person.message_count >= 500
        assert person.activity_duration >= timedelta(days=180)
    
    def test_create_inactive_person(self):
        """Test creating person who has been inactive recently."""
        person = PersonFactory.create_inactive_user()
        
        assert not person.is_active(days_threshold=30)
        cutoff = datetime.now(timezone.utc) - timedelta(days=30)
        assert person.last_seen < cutoff
    
    def test_create_with_edge_timestamps(self):
        """Test creating persons with edge case timestamps."""
        # Person with very short activity period
        person = PersonFactory.create(
            activity_duration=timedelta(hours=1)
        )
        
        assert person.activity_duration <= timedelta(hours=2)
        
        # Person with activity starting recently
        recent_start = PersonFactory.create(
            first_seen=datetime.now(timezone.utc) - timedelta(hours=1)
        )
        
        assert recent_start.first_seen >= datetime.now(timezone.utc) - timedelta(hours=2)