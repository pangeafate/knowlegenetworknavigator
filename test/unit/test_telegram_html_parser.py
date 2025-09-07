"""
Unit tests for TelegramHTMLParser class.
Following strict TDD approach - these tests will fail initially.
"""
import pytest
from bs4 import BeautifulSoup
from src.infrastructure.parsers.telegram_html_parser import TelegramHTMLParser
from typing import List, Dict, Any


class TestTelegramHTMLParser:
    """Test suite for TelegramHTMLParser following TDD principles."""

    @pytest.fixture
    def parser(self):
        """Create parser instance for tests."""
        return TelegramHTMLParser()

    @pytest.fixture
    def sample_service_message_html(self):
        """Sample service message HTML for testing."""
        return '''
        <div class="message service" id="message1">
            <div class="body details">
                BCG CIS Club converted a basic group to this supergroup &laquo;BCG Moscow Alumni Club&raquo;
            </div>
        </div>
        '''

    @pytest.fixture  
    def sample_user_message_html(self):
        """Sample user message HTML for testing."""
        return '''
        <div class="message default clearfix" id="message3">
            <div class="pull_left userpic_wrap">
                <div class="userpic userpic8" style="width: 42px; height: 42px">
                    <div class="initials" style="line-height: 42px">PO</div>
                </div>
            </div>
            <div class="body">
                <div class="pull_right date details" title="17.02.2019 16:28:12 UTC+02:00">16:28</div>
                <div class="from_name">Pavel [on fire] Orlov</div>
                <div class="text">Alumni Club Principles - первая версия</div>
            </div>
        </div>
        '''

    @pytest.fixture
    def sample_date_message_html(self):
        """Sample date message HTML for testing."""
        return '''
        <div class="message service" id="message-1">
            <div class="body details">17 February 2019</div>
        </div>
        '''

    def test_parser_can_be_instantiated(self, parser):
        """Test that parser can be created."""
        assert parser is not None
        assert isinstance(parser, TelegramHTMLParser)

    def test_parse_single_service_message(self, parser, sample_service_message_html):
        """Test parsing a single service message."""
        soup = BeautifulSoup(sample_service_message_html, 'html.parser')
        message_element = soup.find('div', class_='message')
        
        result = parser.parse_message(message_element)
        
        assert result is not None
        assert isinstance(result, dict)
        assert result['type'] == 'service'
        assert result['id'] == 'message1'
        assert 'BCG CIS Club converted' in result['content']

    def test_parse_single_user_message(self, parser, sample_user_message_html):
        """Test parsing a single user message."""
        soup = BeautifulSoup(sample_user_message_html, 'html.parser')
        message_element = soup.find('div', class_='message')
        
        result = parser.parse_message(message_element)
        
        assert result is not None
        assert isinstance(result, dict)
        assert result['type'] == 'user'
        assert result['id'] == 'message3'
        assert result['author'] == 'Pavel [on fire] Orlov'
        assert 'Alumni Club Principles' in result['content']

    def test_extract_message_id_from_service_message(self, parser, sample_service_message_html):
        """Test extracting message ID from service message."""
        soup = BeautifulSoup(sample_service_message_html, 'html.parser')
        message_element = soup.find('div', class_='message')
        
        message_id = parser.extract_message_id(message_element)
        
        assert message_id == 'message1'

    def test_extract_message_id_from_user_message(self, parser, sample_user_message_html):
        """Test extracting message ID from user message."""
        soup = BeautifulSoup(sample_user_message_html, 'html.parser')
        message_element = soup.find('div', class_='message')
        
        message_id = parser.extract_message_id(message_element)
        
        assert message_id == 'message3'

    def test_extract_timestamp_from_user_message(self, parser, sample_user_message_html):
        """Test extracting timestamp from user message."""
        soup = BeautifulSoup(sample_user_message_html, 'html.parser')
        message_element = soup.find('div', class_='message')
        
        timestamp = parser.extract_timestamp(message_element)
        
        assert timestamp is not None
        assert '16:28' in timestamp

    def test_extract_content_from_service_message(self, parser, sample_service_message_html):
        """Test extracting content from service message."""
        soup = BeautifulSoup(sample_service_message_html, 'html.parser')
        message_element = soup.find('div', class_='message')
        
        content = parser.extract_content(message_element)
        
        assert content is not None
        assert 'BCG CIS Club converted' in content

    def test_extract_content_from_user_message(self, parser, sample_user_message_html):
        """Test extracting content from user message."""
        soup = BeautifulSoup(sample_user_message_html, 'html.parser')
        message_element = soup.find('div', class_='message')
        
        content = parser.extract_content(message_element)
        
        assert content is not None
        assert 'Alumni Club Principles' in content

    def test_distinguish_service_message_type(self, parser, sample_service_message_html):
        """Test identifying service message type."""
        soup = BeautifulSoup(sample_service_message_html, 'html.parser')
        message_element = soup.find('div', class_='message')
        
        message_type = parser.determine_message_type(message_element)
        
        assert message_type == 'service'

    def test_distinguish_user_message_type(self, parser, sample_user_message_html):
        """Test identifying user message type."""
        soup = BeautifulSoup(sample_user_message_html, 'html.parser')
        message_element = soup.find('div', class_='message')
        
        message_type = parser.determine_message_type(message_element)
        
        assert message_type == 'user'

    def test_extract_author_from_user_message(self, parser, sample_user_message_html):
        """Test extracting author from user message."""
        soup = BeautifulSoup(sample_user_message_html, 'html.parser')
        message_element = soup.find('div', class_='message')
        
        author = parser.extract_author(message_element)
        
        assert author == 'Pavel [on fire] Orlov'

    def test_extract_author_from_service_message_returns_none(self, parser, sample_service_message_html):
        """Test that service messages don't have authors."""
        soup = BeautifulSoup(sample_service_message_html, 'html.parser')
        message_element = soup.find('div', class_='message')
        
        author = parser.extract_author(message_element)
        
        assert author is None

    def test_parse_date_message(self, parser, sample_date_message_html):
        """Test parsing date separator messages."""
        soup = BeautifulSoup(sample_date_message_html, 'html.parser')
        message_element = soup.find('div', class_='message')
        
        result = parser.parse_message(message_element)
        
        assert result is not None
        assert result['type'] == 'service'
        assert result['id'] == 'message-1'
        assert '17 February 2019' in result['content']

    def test_handles_russian_text(self, parser):
        """Test handling of Russian/Cyrillic text."""
        russian_html = '''
        <div class="message service" id="message2">
            <div class="body details">Сергей Шершень joined group by link from Group</div>
        </div>
        '''
        soup = BeautifulSoup(russian_html, 'html.parser')
        message_element = soup.find('div', class_='message')
        
        result = parser.parse_message(message_element)
        
        assert result is not None
        assert 'Сергей Шершень' in result['content']

    def test_parse_message_handles_none_input(self, parser):
        """Test that parser gracefully handles None input."""
        result = parser.parse_message(None)
        
        assert result is None

    def test_extract_message_id_handles_none_input(self, parser):
        """Test that extract_message_id handles None input."""
        result = parser.extract_message_id(None)
        
        assert result is None