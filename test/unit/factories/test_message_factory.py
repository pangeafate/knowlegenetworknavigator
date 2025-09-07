"""
Test module for MessageFactory following TDD principles.

This test module verifies that MessageFactory can create realistic message
data with proper validation, relationships, and constraints.
"""
import pytest
from datetime import datetime, timezone
from typing import List
from unittest.mock import patch

from test.factories.message_factory import MessageFactory
from src.domain.entities.message import Message
from src.domain.enums.message_type import MessageType


class TestMessageFactory:
    """Test cases for MessageFactory data generation."""
    
    def test_create_single_message(self):
        """Test creating a single message with default parameters."""
        message = MessageFactory.create()
        
        assert isinstance(message, Message)
        assert message.id.startswith("msg_")
        assert len(message.id) >= 8  # Minimum ID length
        assert len(message.content) > 0
        assert len(message.author) > 0
        assert isinstance(message.timestamp, datetime)
        assert message.timestamp.tzinfo is not None
        assert isinstance(message.message_type, MessageType)
    
    def test_create_message_with_custom_attributes(self):
        """Test creating a message with custom attributes."""
        custom_content = "This is a custom test message"
        custom_author = "test_user_123"
        custom_timestamp = datetime(2023, 6, 15, 10, 30, 0, tzinfo=timezone.utc)
        
        message = MessageFactory.create(
            content=custom_content,
            author=custom_author,
            timestamp=custom_timestamp,
            message_type=MessageType.USER
        )
        
        assert message.content == custom_content
        assert message.author == custom_author
        assert message.timestamp == custom_timestamp
        assert message.message_type == MessageType.USER
    
    def test_create_batch_messages(self):
        """Test creating multiple messages in a batch."""
        batch_size = 10
        messages = MessageFactory.create_batch(batch_size)
        
        assert len(messages) == batch_size
        assert all(isinstance(msg, Message) for msg in messages)
        
        # Check that messages have unique IDs
        message_ids = [msg.id for msg in messages]
        assert len(set(message_ids)) == batch_size
        
        # Check that authors vary realistically
        authors = [msg.author for msg in messages]
        assert len(set(authors)) >= 2  # Should have at least 2 different authors
    
    def test_create_conversation_messages(self):
        """Test creating messages that form a realistic conversation."""
        conversation_size = 15
        messages = MessageFactory.create_conversation(conversation_size)
        
        assert len(messages) == conversation_size
        
        # Messages should have increasing timestamps
        timestamps = [msg.timestamp for msg in messages]
        assert timestamps == sorted(timestamps)
        
        # Some messages should be replies
        reply_messages = [msg for msg in messages if msg.reply_to_id is not None]
        assert len(reply_messages) > 0
        
        # Reply relationships should be valid
        all_ids = {msg.id for msg in messages}
        for msg in reply_messages:
            assert msg.reply_to_id in all_ids
    
    def test_create_thread_messages(self):
        """Test creating messages for a specific thread."""
        thread_id = "thread_test_123"
        message_count = 20
        
        messages = MessageFactory.create_thread_messages(
            thread_id=thread_id,
            count=message_count
        )
        
        assert len(messages) == message_count
        assert all(msg.thread_id == thread_id for msg in messages)
        
        # Messages should have realistic content related to the thread
        contents = [msg.content for msg in messages]
        assert all(len(content) > 10 for content in contents)  # Meaningful content
    
    def test_create_realistic_author_names(self):
        """Test that factory generates realistic author names."""
        messages = MessageFactory.create_batch(50)
        authors = [msg.author for msg in messages]
        
        # Should have a mix of different author patterns
        # Some with underscores, some without
        underscore_authors = [a for a in authors if "_" in a]
        regular_authors = [a for a in authors if "_" not in a and "@" not in a]
        
        assert len(underscore_authors) > 0
        assert len(regular_authors) > 0
        
        # Authors should not be too short or too long
        assert all(3 <= len(author) <= 30 for author in authors)
    
    def test_create_diverse_message_types(self):
        """Test that factory creates diverse message types."""
        messages = MessageFactory.create_batch(100)
        message_types = [msg.message_type for msg in messages]
        unique_types = set(message_types)
        
        # Should have at least USER and some other types
        assert MessageType.USER in unique_types
        assert len(unique_types) >= 2  # Should have variety
    
    def test_create_with_constraints(self):
        """Test creating messages with specific constraints."""
        # Messages for a specific time period
        start_date = datetime(2023, 1, 1, tzinfo=timezone.utc)
        end_date = datetime(2023, 1, 31, tzinfo=timezone.utc)
        
        messages = MessageFactory.create_batch(
            count=20,
            date_range=(start_date, end_date)
        )
        
        for msg in messages:
            assert start_date <= msg.timestamp <= end_date
    
    def test_create_with_realistic_content_patterns(self):
        """Test that factory creates realistic content patterns."""
        messages = MessageFactory.create_batch(50)
        contents = [msg.content for msg in messages]
        
        # Should have variety in content length
        short_messages = [c for c in contents if len(c) < 50]
        medium_messages = [c for c in contents if 50 <= len(c) < 200]
        long_messages = [c for c in contents if len(c) >= 200]
        
        assert len(short_messages) > 0
        assert len(medium_messages) > 0
        # Long messages might be rare but should exist
        
        # Some content should look like questions
        question_messages = [c for c in contents if "?" in c]
        assert len(question_messages) > 0
    
    def test_create_edge_case_messages(self):
        """Test creating messages for edge cases."""
        # Very short content
        short_msg = MessageFactory.create(content_type="short")
        assert len(short_msg.content) < 20
        
        # Empty-like content (but valid)
        minimal_msg = MessageFactory.create(content_type="minimal")
        assert len(minimal_msg.content.strip()) > 0  # Should not be empty
        
        # Technical content
        tech_msg = MessageFactory.create(content_type="technical")
        tech_indicators = ["function", "class", "error", "debug", "code", "API"]
        assert any(indicator.lower() in tech_msg.content.lower() 
                  for indicator in tech_indicators)


class TestMessageFactorySequences:
    """Test factory sequence generation for IDs and timestamps."""
    
    def test_id_sequence_uniqueness(self):
        """Test that message IDs follow a unique sequence."""
        with MessageFactory.sequence():
            messages1 = MessageFactory.create_batch(5)
            messages2 = MessageFactory.create_batch(5)
        
        all_ids = [msg.id for msg in messages1 + messages2]
        assert len(set(all_ids)) == len(all_ids)  # All unique
    
    def test_timestamp_sequence_ordering(self):
        """Test that timestamps follow a realistic sequence."""
        with MessageFactory.chronological_sequence():
            messages = MessageFactory.create_batch(10)
        
        timestamps = [msg.timestamp for msg in messages]
        assert timestamps == sorted(timestamps)
        
        # Gaps between messages should be realistic (seconds to minutes)
        for i in range(1, len(timestamps)):
            gap = (timestamps[i] - timestamps[i-1]).total_seconds()
            assert 1 <= gap <= 3600  # 1 second to 1 hour


class TestMessageFactoryRealistic:
    """Test realistic data patterns and relationships."""
    
    def test_conversation_flow_patterns(self):
        """Test that conversations have realistic flow patterns."""
        conversation = MessageFactory.create_conversation_with_flow(
            participant_count=4,
            message_count=30,
            conversation_type="technical_discussion"
        )
        
        # Should have realistic participant engagement
        authors = [msg.author for msg in conversation]
        author_counts = {author: authors.count(author) for author in set(authors)}
        
        # No single author should dominate completely
        max_ratio = max(author_counts.values()) / len(conversation)
        assert max_ratio < 0.8  # No more than 80% from one person
        
        # Should have some back-and-forth
        author_changes = sum(1 for i in range(1, len(conversation))
                           if conversation[i].author != conversation[i-1].author)
        assert author_changes >= len(conversation) * 0.3  # At least 30% author changes
    
    def test_realistic_timing_patterns(self):
        """Test that message timing follows realistic patterns."""
        messages = MessageFactory.create_with_realistic_timing(
            count=50,
            pattern="business_hours"
        )
        
        # Most messages should be during business hours
        business_hour_messages = [
            msg for msg in messages
            if 9 <= msg.timestamp.hour <= 17
        ]
        assert len(business_hour_messages) > len(messages) * 0.6  # 60%+ during business hours
    
    @patch('test.factories.message_factory.MessageFactory._content_generator')
    def test_content_coherence_in_threads(self, mock_generator):
        """Test that thread messages maintain content coherence."""
        mock_generator.return_value = "Python programming discussion content"
        
        thread_messages = MessageFactory.create_coherent_thread(
            topic="Python programming",
            participant_count=3,
            message_count=15
        )
        
        # Verify that content is related to the topic
        contents = [msg.content for msg in thread_messages]
        python_related = [c for c in contents if "python" in c.lower()]
        assert len(python_related) > len(thread_messages) * 0.7  # 70%+ related