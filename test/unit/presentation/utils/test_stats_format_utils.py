"""
Test suite for StatsFormatUtils presentation component.

Tests message formatting, content truncation, and display utilities.
"""
import pytest
from datetime import datetime
from unittest.mock import Mock
from typing import List, Dict, Any

from src.presentation.utils.stats_format_utils import (
    StatsFormatUtils,
    MessageFormatter,
    ContentTruncator,
    TimestampFormatter
)
from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.enums.message_type import MessageType


class TestStatsFormatUtils:
    """Test suite for statistics format utilities."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.format_utils = StatsFormatUtils()
        
        # Create test data
        self.test_message = Message(
            id="msg_1",
            content="This is a test message for formatting",
            timestamp=datetime(2023, 5, 15, 14, 30, 45),
            author="test_user",
            message_type=MessageType.USER,
            thread_id="Test Chat"
        )
    
    def test_formats_sample_messages(self):
        """Test formatting of sample messages for display."""
        messages = [self.test_message]
        
        formatted = self.format_utils.format_sample_messages(messages)
        
        assert len(formatted) == 1
        assert formatted[0]['author'] == 'test_user'
        assert formatted[0]['content'] == 'This is a test message for formatting'
        assert formatted[0]['timestamp'] == '2023-05-15 14:30:45'
    
    def test_handles_unknown_author(self):
        """Test handling of messages with unknown authors."""
        # Use Mock instead of Message to avoid validation issues
        message = Mock()
        message.content = "Message with no author"
        message.timestamp = datetime(2023, 5, 15, 14, 30)
        message.author = None  # No author
        
        formatted = self.format_utils.format_sample_messages([message])
        
        assert formatted[0]['author'] == 'Unknown'
    
    def test_truncates_long_content(self):
        """Test truncation of long message content."""
        long_message = Message(
            id="msg_long",
            content="A" * 250,  # Very long content
            timestamp=datetime(2023, 5, 15, 14, 30),
            author="test_user",
            message_type=MessageType.USER,
            thread_id="Test Chat"
        )
        
        formatted = self.format_utils.format_sample_messages([long_message])
        
        assert len(formatted[0]['content']) == 203  # 200 chars + "..."
        assert formatted[0]['content'].endswith('...')
    
    def test_preserves_short_content(self):
        """Test preservation of short message content."""
        short_message = Message(
            id="msg_short",
            content="Short",
            timestamp=datetime(2023, 5, 15, 14, 30),
            author="test_user", 
            message_type=MessageType.USER,
            thread_id="Test Chat"
        )
        
        formatted = self.format_utils.format_sample_messages([short_message])
        
        assert formatted[0]['content'] == 'Short'
        assert not formatted[0]['content'].endswith('...')
    
    def test_handles_none_timestamp(self):
        """Test handling of messages with None timestamp."""
        # Use Mock to avoid Message validation issues
        message = Mock()
        message.content = "Message with no timestamp"
        message.timestamp = None
        message.author = "test_user"
        
        formatted = self.format_utils.format_sample_messages([message])
        
        assert formatted[0]['timestamp'] == 'Unknown'
    
    def test_formats_empty_message_list(self):
        """Test formatting of empty message list."""
        formatted = self.format_utils.format_sample_messages([])
        
        assert formatted == []
    
    def test_formats_statistics_for_display(self):
        """Test formatting of statistics for web display."""
        stats_data = {
            'total_messages': 1500,
            'total_participants': 25,
            'estimated_accuracy': 96.5,
            'files_processed': 3
        }
        
        formatted = self.format_utils.format_statistics_display(stats_data)
        
        assert formatted['total_messages'] == '1,500'  # Formatted with commas
        assert formatted['total_participants'] == '25'
        assert formatted['accuracy'] == '96.5%'
        assert formatted['files_processed'] == '3'
    
    def test_formats_error_statistics(self):
        """Test formatting of error statistics."""
        error_message = "No HTML files found"
        
        formatted = self.format_utils.format_error_statistics(error_message)
        
        assert formatted['total_messages'] == 0
        assert formatted['participants'] == 0
        assert formatted['accuracy'] == 0.0
        assert formatted['sample_messages'] == []
        assert formatted['error'] == error_message
    
    def test_creates_statistics_summary(self):
        """Test creation of statistics summary for display."""
        messages = [self.test_message] * 10
        participants = [Mock(user_id=f"user_{i}") for i in range(3)]
        accuracy = 94.5
        sample_messages = [self.test_message]
        
        summary = self.format_utils.create_statistics_summary(
            messages, participants, accuracy, sample_messages
        )
        
        assert summary['total_messages'] == 10
        assert summary['participants'] == 3
        assert summary['accuracy'] == 94.5
        assert len(summary['sample_messages']) == 1
        assert 'error' not in summary
    
    def test_limits_sample_messages(self):
        """Test limiting of sample messages to display count."""
        messages = [self.test_message] * 10  # 10 messages
        
        formatted = self.format_utils.format_sample_messages(
            messages, limit=3
        )
        
        assert len(formatted) == 3
    
    def test_formats_accuracy_percentage(self):
        """Test formatting of accuracy as percentage."""
        assert self.format_utils.format_accuracy_percentage(94.5) == "94.5%"  # Input is already percentage
        assert self.format_utils.format_accuracy_percentage(100.0) == "100.0%"
        assert self.format_utils.format_accuracy_percentage(0.0) == "0.0%"
    
    def test_formats_large_numbers(self):
        """Test formatting of large numbers with commas."""
        assert self.format_utils.format_number_with_commas(1234) == "1,234"
        assert self.format_utils.format_number_with_commas(1234567) == "1,234,567"
        assert self.format_utils.format_number_with_commas(0) == "0"


class TestMessageFormatter:
    """Test suite for message formatter utility."""
    
    def test_formats_message_for_display(self):
        """Test formatting single message for display."""
        formatter = MessageFormatter()
        
        message = Message(
            id="msg_1",
            content="Test content",
            timestamp=datetime(2023, 5, 15, 10, 30),
            author="author1",
            message_type=MessageType.USER,
            thread_id="Chat"
        )
        
        formatted = formatter.format_message_for_display(message)
        
        assert formatted['author'] == 'author1'
        assert formatted['content'] == 'Test content'
        assert formatted['timestamp'] == '2023-05-15 10:30:00'


class TestContentTruncator:
    """Test suite for content truncation utility."""
    
    def test_truncates_long_content(self):
        """Test truncation of content exceeding limit."""
        truncator = ContentTruncator(limit=10)
        
        long_content = "This is a very long piece of content"
        truncated = truncator.truncate_content(long_content)
        
        assert len(truncated) == 13  # 10 chars + "..."
        assert truncated == "This is a ..."
    
    def test_preserves_short_content(self):
        """Test preservation of content under limit."""
        truncator = ContentTruncator(limit=50)
        
        short_content = "Short content"
        result = truncator.truncate_content(short_content)
        
        assert result == "Short content"


class TestTimestampFormatter:
    """Test suite for timestamp formatter utility."""
    
    def test_formats_datetime_timestamp(self):
        """Test formatting of datetime timestamp."""
        formatter = TimestampFormatter()
        
        timestamp = datetime(2023, 5, 15, 14, 30, 45)
        formatted = formatter.format_timestamp(timestamp)
        
        assert formatted == '2023-05-15 14:30:45'
    
    def test_handles_none_timestamp(self):
        """Test handling of None timestamp."""
        formatter = TimestampFormatter()
        
        formatted = formatter.format_timestamp(None)
        
        assert formatted == 'Unknown'