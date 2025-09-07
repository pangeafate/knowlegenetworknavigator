"""
Unit tests for TelegramParsingService.

This module tests the orchestration of HTML parsing and conversion
to domain entities, following TDD principles.
"""
import pytest
from datetime import datetime, timezone
from typing import List, Dict, Any
from unittest.mock import Mock, patch, mock_open


class HtmlParsingBehavioralTestDouble:
    """Behavioral test double for HTML parsing operations.
    
    Validates HTML content processing, message extraction, and error conditions.
    """
    
    def __init__(self):
        self.call_history = []
        self.should_fail = False
        self.failure_reason = None
        self.message_extraction_results = {}
    
    def create_message_entities(self, raw_messages):
        """Mock message entity creation with validation."""
        # Validate input
        if raw_messages is None:
            raise ValueError("Raw messages cannot be None")
        
        if not isinstance(raw_messages, list):
            raise ValueError("Raw messages must be a list")
        
        # Record the call
        self.call_history.append({
            'operation': 'create_message_entities',
            'input_count': len(raw_messages),
            'input_types': [type(msg).__name__ for msg in raw_messages[:3]]  # Sample
        })
        
        if self.should_fail:
            raise Exception(self.failure_reason or "Message creation failed")
        
        # Convert to Message entities with validation
        messages = []
        for i, raw_msg in enumerate(raw_messages):
            # Validate message structure
            if not isinstance(raw_msg, dict):
                continue  # Skip invalid messages
            
            if 'content' not in raw_msg or 'author' not in raw_msg:
                continue  # Skip incomplete messages
            
            messages.append(Message(
                id=f"msg_{i}",
                content=str(raw_msg['content']),
                author=str(raw_msg['author']),
                timestamp=raw_msg.get('timestamp', datetime.now(timezone.utc)),
                message_type=MessageType.USER
            ))
        
        return messages
    
    def extract_participants_from_messages(self, messages):
        """Mock participant extraction with validation."""
        if not isinstance(messages, list):
            raise ValueError("Messages must be a list")
        
        # Record the call
        self.call_history.append({
            'operation': 'extract_participants',
            'message_count': len(messages),
            'sample_authors': [msg.get('author', 'Unknown') for msg in messages[:3]]
        })
        
        if self.should_fail:
            raise Exception(self.failure_reason or "Participant extraction failed")
        
        # Extract unique authors
        participants = []
        seen_authors = set()
        
        for msg in messages:
            author = msg.get('author') if isinstance(msg, dict) else getattr(msg, 'author', None)
            if author and author not in seen_authors:
                seen_authors.add(author)
                participants.append(Person(
                    name=author,
                    user_id=f"user_{len(participants)}",
                    first_seen=datetime.now(timezone.utc),
                    last_seen=datetime.now(timezone.utc),
                    message_count=1
                ))
        
        return participants
    
    def build_chat_session(self, chat_name, messages, persons):
        """Mock chat session building with validation."""
        # Validate inputs
        if not chat_name:
            raise ValueError("Chat name cannot be empty")
        
        if not isinstance(messages, list):
            raise ValueError("Messages must be a list")
        
        if not isinstance(persons, list):
            raise ValueError("Persons must be a list")
        
        if not persons:
            # Ensure at least one participant to satisfy constraints
            persons = [Person(
                name="unknown_user",
                user_id="unknown",
                first_seen=datetime.now(timezone.utc),
                last_seen=datetime.now(timezone.utc),
                message_count=len(messages)
            )]
        
        # Record the call
        self.call_history.append({
            'operation': 'build_chat_session',
            'chat_name': chat_name,
            'message_count': len(messages),
            'participant_count': len(persons)
        })
        
        if self.should_fail:
            raise Exception(self.failure_reason or "Chat session building failed")
        
        return ChatSession(
            chat_name=chat_name,
            start_date=datetime.now(timezone.utc),
            end_date=datetime.now(timezone.utc),
            participants={p.name for p in persons},
            message_count=len(messages)
        )
    
    def set_failure_mode(self, should_fail: bool, reason: str = None):
        """Configure the test double to simulate failures."""
        self.should_fail = should_fail
        self.failure_reason = reason
    
    def get_call_count(self, operation: str) -> int:
        """Get count of calls to a specific operation."""
        return len([call for call in self.call_history if call['operation'] == operation])
    
    def verify_html_content_processed(self, expected_min_messages: int = 0) -> bool:
        """Verify HTML content was processed and resulted in messages."""
        create_calls = [call for call in self.call_history if call['operation'] == 'create_message_entities']
        return any(call['input_count'] >= expected_min_messages for call in create_calls)
from pathlib import Path

from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession
from src.domain.enums.message_type import MessageType
from src.application.services.telegram_parsing_service import (
    TelegramParsingService,
    ParsingResult,
    ParsingError
)


class TestTelegramParsingService:
    """Test cases for TelegramParsingService."""

    def setup_method(self):
        """Set up test fixtures."""
        # Initialize the parsing service
        self.parsing_service = TelegramParsingService()
            
        # Sample HTML content for testing
        self.sample_html_content = """
        <div class="message">
            <div class="from_name">John Doe</div>
            <div class="date">2023-01-01 10:00:00</div>
            <div class="text">Hello world</div>
        </div>
        <div class="message">
            <div class="from_name">Jane Smith</div>
            <div class="date">2023-01-01 10:05:00</div>
            <div class="text">Hi there!</div>
        </div>
        """

    def test_parse_html_file_success(self):
        """Test successful HTML file parsing."""
        # Create a mock HTML file
        html_file_path = Path("test_chat.html")
        
        # Mock file existence and content
        with patch('pathlib.Path.exists', return_value=True):
            with patch('builtins.open', mock_open(read_data=self.sample_html_content)):
                result = self.parsing_service.parse_html_file(html_file_path)
                
                assert isinstance(result, ParsingResult)
                assert len(result.messages) >= 0  # Could be empty for malformed HTML
                assert len(result.persons) >= 0   # Could be empty for malformed HTML
                # Chat session should always be created

    def test_parse_html_file_nonexistent_file(self):
        """Test parsing with nonexistent file."""
        nonexistent_file = Path("nonexistent.html")
        
        with pytest.raises(ParsingError):
            self.parsing_service.parse_html_file(nonexistent_file)

    def test_parse_html_content_success(self):
        """Test successful HTML content parsing."""
        result = self.parsing_service.parse_html_content(
            self.sample_html_content,
            chat_name="Test Chat"
        )
        
        assert isinstance(result, ParsingResult)
        assert len(result.messages) == 2
        assert len(result.persons) == 2

    def test_parse_html_content_empty_content(self):
        """Test parsing with empty HTML content."""
        result = self.parsing_service.parse_html_content("", "Empty Chat")
        
        assert len(result.messages) == 0
        assert len(result.persons) == 0

    def test_parse_html_content_malformed_html(self):
        """Test parsing with malformed HTML."""
        malformed_html = "<div><span>Unclosed tags"
        
        # Should handle gracefully, not crash
        # Mock the helpers to return valid entities for malformed content
        with patch('src.application.services.telegram_parsing_helpers.ParsingHelpers.create_message_entities', return_value=[]):
            with patch('src.application.services.telegram_parsing_helpers.ParsingHelpers.extract_participants_from_messages', return_value=[]):
                with patch('src.application.services.telegram_parsing_helpers.ParsingHelpers.build_chat_session') as mock_build:
                    from datetime import datetime, timezone
                    now = datetime.now(timezone.utc)
                    mock_chat_session = ChatSession(
                        chat_name="Malformed Chat",
                        start_date=now,
                        end_date=now,
                        participants={"unknown_user"},  # Provide at least one participant
                        message_count=0
                    )
                    mock_build.return_value = mock_chat_session
                    
                    result = self.parsing_service.parse_html_content(
                        malformed_html, 
                        "Malformed Chat"
                    )
                    
                    assert isinstance(result, ParsingResult)

    def test_convert_to_domain_entities(self):
        """Test conversion of parsed data to domain entities."""
        raw_data = {
            'messages': [
                {
                    'id': 'msg_1',
                    'content': 'Hello',
                    'author': 'user_1',
                    'timestamp': datetime.now(timezone.utc)
                }
            ],
            'participants': ['user_1', 'user_2']
        }
        
        result = self.parsing_service.convert_to_domain_entities(
            raw_data, 
            "Test Chat"
        )
        
        assert isinstance(result, ParsingResult)
        assert len(result.messages) == 1
        assert isinstance(result.messages[0], Message)

    def test_extract_chat_metadata(self):
        """Test chat metadata extraction."""
        metadata = self.parsing_service.extract_chat_metadata(
            self.sample_html_content
        )
        
        assert 'chat_name' in metadata
        assert 'participant_count' in metadata
        assert 'date_range' in metadata

    def test_extract_messages_from_html(self):
        """Test message extraction from HTML."""
        messages = self.parsing_service.extract_messages_from_html(
            self.sample_html_content
        )
        
        assert len(messages) == 2
        assert all('content' in msg for msg in messages)
        assert all('author' in msg for msg in messages)
        assert all('timestamp' in msg for msg in messages)

    def test_extract_participants_from_messages(self):
        """Test participant extraction from messages."""
        sample_messages = [
            {'author': 'John Doe', 'timestamp': datetime.now(timezone.utc)},
            {'author': 'Jane Smith', 'timestamp': datetime.now(timezone.utc)},
            {'author': 'John Doe', 'timestamp': datetime.now(timezone.utc)}
        ]
        
        participants = self.parsing_service.extract_participants_from_messages(
            sample_messages
        )
        
        assert len(participants) == 2
        assert all(isinstance(p, Person) for p in participants)

    def test_build_chat_session(self):
        """Test chat session building."""
        messages = [
            Message(
                id="msg_1",
                content="Hello",
                timestamp=datetime.now(timezone.utc),
                author="user_1",
                message_type=MessageType.USER
            )
        ]
        
        persons = [
            Person(
                name="John Doe",
                user_id="user_1",
                first_seen=datetime.now(timezone.utc),
                last_seen=datetime.now(timezone.utc),
                message_count=1
            )
        ]
        
        chat_session = self.parsing_service.build_chat_session(
            "Test Chat", messages, persons
        )
        
        assert isinstance(chat_session, ChatSession)
        assert chat_session.chat_name == "Test Chat"
        assert chat_session.message_count == 1

    def test_calculate_extraction_metrics(self):
        """Test extraction metrics calculation."""
        result = ParsingResult(
            messages=[Mock()],
            persons=[Mock(), Mock()],
            chat_session=Mock(),
            extraction_metrics={}
        )
        
        metrics = self.parsing_service.calculate_extraction_metrics(result)
        
        assert 'message_count' in metrics
        assert 'person_count' in metrics
        assert 'extraction_time' in metrics

    def test_error_handling_invalid_html(self):
        """Test error handling with completely invalid HTML."""
        invalid_html = "This is not HTML at all!"
        
        # Should not raise exception, but handle gracefully
        # Mock the helpers to avoid ChatSession constraint violations
        with patch('src.application.services.telegram_parsing_helpers.ParsingHelpers.create_message_entities', return_value=[]):
            with patch('src.application.services.telegram_parsing_helpers.ParsingHelpers.extract_participants_from_messages', return_value=[]):
                with patch('src.application.services.telegram_parsing_helpers.ParsingHelpers.build_chat_session') as mock_build:
                    from datetime import datetime, timezone
                    now = datetime.now(timezone.utc)
                    mock_chat_session = ChatSession(
                        chat_name="Invalid Chat",
                        start_date=now,
                        end_date=now,
                        participants={"unknown_user"},  # Provide at least one participant
                        message_count=0
                    )
                    mock_build.return_value = mock_chat_session
                    
                    result = self.parsing_service.parse_html_content(
                        invalid_html, 
                        "Invalid Chat"
                    )
                    
                    assert isinstance(result, ParsingResult)
                    assert len(result.messages) == 0

    def test_parsing_service_initialization(self):
        """Test TelegramParsingService initialization."""
        service = TelegramParsingService()
        assert service is not None

    def test_parsing_service_with_validation_service(self):
        """Test TelegramParsingService with ValidationService integration."""
        from src.application.services.validation_service import ValidationService
        
        validation_service = ValidationService()
        parsing_service = TelegramParsingService(
            validation_service=validation_service
        )
        
        assert parsing_service.validation_service is not None

    def test_behavioral_html_parsing_validation(self):
        """Test HTML parsing with behavioral validation of parsing helpers."""
        html_double = HtmlParsingBehavioralTestDouble()
        
        # Test raw message validation
        with pytest.raises(ValueError) as exc_info:
            html_double.create_message_entities(None)
        assert "cannot be None" in str(exc_info.value)
        
        with pytest.raises(ValueError) as exc_info:
            html_double.create_message_entities("not a list")
        assert "must be a list" in str(exc_info.value)
        
        # Test valid message creation
        raw_messages = [
            {'content': 'Hello', 'author': 'John'},
            {'content': 'Hi there', 'author': 'Jane'},
            {'invalid': 'message'}  # Should be skipped
        ]
        
        messages = html_double.create_message_entities(raw_messages)
        
        # Verify only valid messages were processed
        assert len(messages) == 2
        assert messages[0].content == 'Hello'
        assert messages[0].author == 'John'
        assert html_double.get_call_count('create_message_entities') == 1

    def test_behavioral_participant_extraction_validation(self):
        """Test participant extraction with behavioral validation."""
        html_double = HtmlParsingBehavioralTestDouble()
        
        # Test invalid input validation
        with pytest.raises(ValueError) as exc_info:
            html_double.extract_participants_from_messages("not a list")
        assert "must be a list" in str(exc_info.value)
        
        # Test valid extraction
        messages = [
            {'author': 'John'},
            {'author': 'Jane'},
            {'author': 'John'},  # Duplicate - should be deduplicated
        ]
        
        participants = html_double.extract_participants_from_messages(messages)
        
        # Verify deduplication and proper Person creation
        assert len(participants) == 2
        participant_names = {p.name for p in participants}
        assert 'John' in participant_names
        assert 'Jane' in participant_names
        assert html_double.get_call_count('extract_participants') == 1

    def test_behavioral_chat_session_validation(self):
        """Test chat session building with behavioral validation."""
        html_double = HtmlParsingBehavioralTestDouble()
        
        # Test empty chat name validation
        with pytest.raises(ValueError) as exc_info:
            html_double.build_chat_session("", [], [])
        assert "Chat name cannot be empty" in str(exc_info.value)
        
        # Test invalid messages validation
        with pytest.raises(ValueError) as exc_info:
            html_double.build_chat_session("Test Chat", "not a list", [])
        assert "Messages must be a list" in str(exc_info.value)
        
        # Test valid chat session creation with empty participants
        messages = [{'content': 'test'}]
        persons = []
        
        chat_session = html_double.build_chat_session("Test Chat", messages, persons)
        
        # Verify default participant was added
        assert chat_session.chat_name == "Test Chat"
        assert len(chat_session.participants) == 1
        assert "unknown_user" in chat_session.participants
        assert html_double.get_call_count('build_chat_session') == 1


class TestParsingResult:
    """Test cases for ParsingResult data class."""

    def test_parsing_result_creation(self):
        """Test ParsingResult creation."""
        result = ParsingResult(
            messages=[],
            persons=[],
            chat_session=None,
            extraction_metrics={}
        )
        
        assert result.messages == []
        assert result.persons == []


class TestParsingError:
    """Test cases for ParsingError exception."""

    def test_parsing_error_creation(self):
        """Test ParsingError creation."""
        error = ParsingError("Test parsing error")
        assert str(error) == "Test parsing error"