"""
Contract tests for HTML Parser → Database Services interface.

Tests ensure that parsed message data from TelegramHTMLParser matches
the format expected by Neo4j database services, preventing integration
breaks through explicit schema validation.

Following TDD principles with failing tests first.
"""
import json
import pytest
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any

from jsonschema import validate, ValidationError, Draft202012Validator
from bs4 import BeautifulSoup

from src.infrastructure.parsers.telegram_html_parser import TelegramHTMLParser
from src.domain.entities.message import Message
from src.domain.enums.message_type import MessageType
from test.utils.assertions import assert_message_structure
from test.utils.builders import MessageBuilder


class TestParserDatabaseContract:
    """Contract tests between HTML Parser and Database Services."""
    
    @pytest.fixture
    def parser(self) -> TelegramHTMLParser:
        """Create parser instance for testing."""
        return TelegramHTMLParser()
    
    @pytest.fixture
    def parsed_message_schema(self) -> Dict[str, Any]:
        """Load parsed message JSON schema."""
        schema_path = Path(__file__).parent / "schemas" / "parsed_message_schema.json"
        with open(schema_path, 'r') as f:
            return json.load(f)
    
    @pytest.fixture
    def sample_message_html(self) -> str:
        """Sample HTML message element for testing."""
        return '''
        <div class="message default clearfix joined" id="message123">
            <div class="body">
                <div class="from_name">
                    John Doe
                </div>
                <div class="date" title="2024-01-15 10:30:00">
                    10:30
                </div>
                <div class="text">
                    Hello, this is a test message with some content.
                </div>
            </div>
        </div>
        '''
    
    def test_parsed_message_complies_with_schema(self, parser, parsed_message_schema, sample_message_html):
        """FAILING TEST: Ensure parsed message matches database contract schema."""
        # Arrange
        soup = BeautifulSoup(sample_message_html, 'html.parser')
        message_element = soup.find('div', {'class': 'message'})
        
        # Act  
        parsed_data = parser.parse_message(message_element)
        
        # Assert
        # This will initially fail because we need to adapt parser output format
        validate(instance=parsed_data, schema=parsed_message_schema)
        
    def test_parsed_message_has_required_database_fields(self, parser, sample_message_html):
        """FAILING TEST: Verify parsed message contains all fields needed by database."""
        # Arrange
        soup = BeautifulSoup(sample_message_html, 'html.parser')
        message_element = soup.find('div', {'class': 'message'})
        
        # Act
        parsed_data = parser.parse_message(message_element)
        
        # Assert
        # These assertions will fail until parser provides correct format
        required_fields = ['id', 'content', 'timestamp', 'author', 'type']
        for field in required_fields:
            assert field in parsed_data, f"Missing required field: {field}"
            assert parsed_data[field] is not None, f"Field {field} cannot be None"
            assert str(parsed_data[field]).strip(), f"Field {field} cannot be empty"
    
    def test_message_entity_creation_from_parsed_data(self, parser, sample_message_html):
        """FAILING TEST: Ensure parsed data can create valid Message entity."""
        # Arrange
        soup = BeautifulSoup(sample_message_html, 'html.parser')
        message_element = soup.find('div', {'class': 'message'})
        
        # Act
        parsed_data = parser.parse_message(message_element)
        
        # Assert - this will fail until data format matches Message entity requirements
        try:
            # Convert timestamp if needed
            timestamp_str = parsed_data.get('timestamp')
            if isinstance(timestamp_str, str):
                timestamp = datetime.fromisoformat(timestamp_str)
                if timestamp.tzinfo is None:
                    timestamp = timestamp.replace(tzinfo=timezone.utc)
            
            # Map message type
            msg_type = MessageType.USER if parsed_data.get('type') == 'user' else MessageType.SERVICE
            
            # Create Message entity
            message = Message(
                id=parsed_data['id'],
                content=parsed_data['content'],
                timestamp=timestamp,
                author=parsed_data['author'],
                message_type=msg_type
            )
            
            assert message.id == parsed_data['id']
            assert message.content == parsed_data['content']
            assert message.author == parsed_data['author']
            
        except (KeyError, ValueError, TypeError) as e:
            pytest.fail(f"Cannot create Message entity from parsed data: {e}")
    
    def test_bidirectional_contract_compliance(self, parser, sample_message_html):
        """FAILING TEST: Test both parser→database and database→parser data flows."""
        # Arrange
        soup = BeautifulSoup(sample_message_html, 'html.parser')
        message_element = soup.find('div', {'class': 'message'})
        
        # Act - Parse HTML → Database format
        parsed_data = parser.parse_message(message_element)
        
        # Create Message entity (database format)
        timestamp = datetime.fromisoformat(parsed_data['timestamp'])
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
            
        message = Message(
            id=parsed_data['id'],
            content=parsed_data['content'], 
            timestamp=timestamp,
            author=parsed_data['author'],
            message_type=MessageType.USER if parsed_data['type'] == 'user' else MessageType.SERVICE
        )
        
        # Convert back to dict (database → consumer format)
        message_dict = {
            'id': message.id,
            'content': message.content,
            'timestamp': message.timestamp.isoformat(),
            'author': message.author,
            'type': 'user' if message.message_type == MessageType.USER else 'service'
        }
        
        # Assert - bidirectional consistency
        assert parsed_data['id'] == message_dict['id']
        assert parsed_data['content'] == message_dict['content']
        assert parsed_data['author'] == message_dict['author']
        assert parsed_data['type'] == message_dict['type']

    def test_contract_violation_detection(self, parser):
        """Test that contract violations are detected with clear error messages."""
        # Arrange - malformed HTML that should cause contract violation
        malformed_html = '<div class="message" id=""><!-- empty message --></div>'
        soup = BeautifulSoup(malformed_html, 'html.parser')
        message_element = soup.find('div', {'class': 'message'})
        
        # Act & Assert
        with pytest.raises((ValidationError, ValueError)) as exc_info:
            parsed_data = parser.parse_message(message_element)
            
            # Try to create Message entity - should fail with clear error
            Message(
                id=parsed_data.get('id', ''),
                content=parsed_data.get('content', ''),
                timestamp=datetime.now(timezone.utc),
                author=parsed_data.get('author', ''),
                message_type=MessageType.USER
            )
        
        # Verify error message is actionable
        assert "cannot be empty" in str(exc_info.value).lower()