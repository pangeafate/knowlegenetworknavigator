"""
Test suite for StatsWorkflow domain component.

Tests statistics calculation business rules and validation logic.
"""
import pytest
from datetime import datetime
from unittest.mock import Mock
from dataclasses import dataclass
from typing import List, Dict, Any

from src.application.workflows.stats_workflow import (
    StatsWorkflow,
    StatsPlan,
    StatsValidationResult,
    StatsCalculationResult
)
from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.enums.message_type import MessageType


@dataclass
class MockStatsPlan:
    """Mock stats plan for testing."""
    messages: List[Message]
    persons: List[Person]
    enable_accuracy_calculation: bool = True
    enable_participant_deduplication: bool = False
    accuracy_threshold: float = 0.85


class TestStatsWorkflow:
    """Test suite for statistics workflow business logic."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.workflow = StatsWorkflow()
        
        # Create test entities
        self.test_person = Person(
            name="Test User",
            user_id="person_1", 
            first_seen=datetime(2023, 1, 1),
            last_seen=datetime(2023, 1, 2),
            message_count=2
        )
        
        self.test_message = Message(
            id="msg_1",
            content="Test message for stats",
            timestamp=datetime(2023, 1, 1, 12, 0),
            author="person_1",
            message_type=MessageType.USER,
            thread_id="Test Chat"
        )
    
    def test_validates_empty_stats_plan(self):
        """Test validation fails for empty stats plan."""
        empty_plan = MockStatsPlan(
            messages=[],
            persons=[]
        )
        
        result = self.workflow.validate_stats_plan(empty_plan)
        
        assert not result.is_valid
        assert "empty dataset" in result.error_message.lower()
    
    def test_validates_stats_plan_with_data(self):
        """Test validation passes for plan with valid data."""
        valid_plan = MockStatsPlan(
            messages=[self.test_message],
            persons=[self.test_person]
        )
        
        result = self.workflow.validate_stats_plan(valid_plan)
        
        assert result.is_valid
        assert result.error_message is None
    
    def test_calculates_basic_statistics(self):
        """Test calculation of basic message and participant statistics."""
        messages = [self.test_message]
        persons = [self.test_person]
        
        stats = self.workflow.calculate_basic_statistics(messages, persons)
        
        assert stats.total_messages == 1
        assert stats.total_participants == 1
        assert stats.message_to_participant_ratio == 1.0
    
    def test_calculates_estimated_accuracy(self):
        """Test estimated accuracy calculation based on parsing metrics."""
        # High message count with reasonable participants
        accuracy = self.workflow.calculate_estimated_accuracy(
            message_count=100,
            person_count=5
        )
        
        # Should be base 95% + 2% bonus for reasonable ratio = 97%
        assert accuracy == 97.0
    
    def test_calculates_estimated_accuracy_no_persons(self):
        """Test accuracy calculation with no persons found."""
        accuracy = self.workflow.calculate_estimated_accuracy(
            message_count=50,
            person_count=0
        )
        
        # Should be base 95% only
        assert accuracy == 95.0
    
    def test_calculates_estimated_accuracy_poor_ratio(self):
        """Test accuracy calculation with poor person-to-message ratio."""
        accuracy = self.workflow.calculate_estimated_accuracy(
            message_count=100,
            person_count=100  # Too many persons (1:1 ratio is unrealistic)
        )
        
        # Should be base 95% only (ratio bonus not applied)
        assert accuracy == 95.0
    
    def test_handles_zero_messages(self):
        """Test handling of zero message count."""
        accuracy = self.workflow.calculate_estimated_accuracy(
            message_count=0,
            person_count=5
        )
        
        assert accuracy == 0.0
    
    def test_deduplicates_participants_when_enabled(self):
        """Test participant deduplication across multiple sources."""
        # Create duplicate persons (same user_id)
        person1 = Person(
            name="User One",
            user_id="person_1",
            first_seen=datetime(2023, 1, 1),
            last_seen=datetime(2023, 1, 2),
            message_count=3
        )
        
        person2 = Person(
            name="User One",  # Same person, different instance
            user_id="person_1",
            first_seen=datetime(2023, 1, 3),
            last_seen=datetime(2023, 1, 4),
            message_count=2
        )
        
        deduplicated = self.workflow.deduplicate_participants([person1, person2])
        
        assert len(deduplicated) == 1
        assert deduplicated[0].user_id == "person_1"
        # Should merge message counts
        assert deduplicated[0].message_count == 5
    
    def test_validates_accuracy_threshold(self):
        """Test validation of accuracy threshold requirements."""
        plan = MockStatsPlan(
            messages=[self.test_message],
            persons=[self.test_person],
            accuracy_threshold=0.99  # Very high threshold
        )
        
        result = self.workflow.validate_stats_plan(plan)
        
        # Should still be valid, threshold just affects processing
        assert result.is_valid
    
    def test_groups_messages_by_author(self):
        """Test grouping messages by author for analysis."""
        message1 = Message(
            id="msg_1",
            content="First message",
            timestamp=datetime(2023, 1, 1, 12, 0),
            author="person_1",
            message_type=MessageType.USER,
            thread_id="Chat"
        )
        
        message2 = Message(
            id="msg_2", 
            content="Second message",
            timestamp=datetime(2023, 1, 1, 12, 5),
            author="person_1",
            message_type=MessageType.USER,
            thread_id="Chat"
        )
        
        grouped = self.workflow.group_messages_by_author([message1, message2])
        
        assert "person_1" in grouped
        assert len(grouped["person_1"]) == 2
    
    def test_calculates_comprehensive_statistics(self):
        """Test comprehensive statistics calculation."""
        messages = [self.test_message] * 10  # 10 messages
        persons = [self.test_person]
        
        plan = MockStatsPlan(
            messages=messages,
            persons=persons,
            enable_accuracy_calculation=True
        )
        
        result = self.workflow.calculate_comprehensive_statistics(plan)
        
        assert result.success is True
        assert result.total_messages == 10
        assert result.total_participants == 1
        assert result.estimated_accuracy > 0.0
        assert result.message_to_participant_ratio == 10.0