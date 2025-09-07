"""
Integration tests for TelegramHTMLParser with real HTML files.
Tests the parser against actual Telegram HTML export files.
"""
import pytest
from bs4 import BeautifulSoup
from pathlib import Path
from src.infrastructure.parsers.telegram_html_parser import TelegramHTMLParser


class TestTelegramHTMLParserIntegration:
    """Integration test suite for TelegramHTMLParser with real HTML files."""
    
    @pytest.fixture
    def parser(self):
        """Create parser instance for tests."""
        return TelegramHTMLParser()
    
    @pytest.fixture
    def messages_html_path(self):
        """Path to messages.html file."""
        return Path(__file__).parent.parent.parent / "HTML_DATA" / "messages.html"
    
    @pytest.fixture
    def messages2_html_path(self):
        """Path to messages2.html file."""
        return Path(__file__).parent.parent.parent / "HTML_DATA" / "messages2.html"
    
    @pytest.fixture
    def messages_soup(self, messages_html_path):
        """Parse messages.html into BeautifulSoup object."""
        with open(messages_html_path, 'r', encoding='utf-8') as f:
            return BeautifulSoup(f.read(), 'html.parser')
    
    @pytest.fixture
    def messages2_soup(self, messages2_html_path):
        """Parse messages2.html into BeautifulSoup object.""" 
        with open(messages2_html_path, 'r', encoding='utf-8') as f:
            return BeautifulSoup(f.read(), 'html.parser')
    
    def test_can_find_message_elements_in_messages_html(self, messages_soup):
        """Test that message elements can be found in messages.html."""
        message_elements = messages_soup.find_all('div', class_='message')
        assert len(message_elements) > 0
        
    def test_can_find_message_elements_in_messages2_html(self, messages2_soup):
        """Test that message elements can be found in messages2.html."""
        message_elements = messages2_soup.find_all('div', class_='message')
        assert len(message_elements) > 0
        
    def test_parse_first_service_message_from_messages_html(self, parser, messages_soup):
        """Test parsing the first service message from messages.html."""
        message_elements = messages_soup.find_all('div', class_='message')
        first_message = message_elements[0]
        
        result = parser.parse_message(first_message)
        
        assert result is not None
        assert result['type'] == 'service'
        assert 'February 2019' in result['content'] or '17 February 2019' in result['content']
        
    def test_parse_user_message_from_messages_html(self, parser, messages_soup):
        """Test parsing a user message from messages.html."""
        message_elements = messages_soup.find_all('div', class_='message')
        
        # Find first user message (not service message)
        user_message = None
        for msg in message_elements:
            if 'default' in msg.get('class', []):
                user_message = msg
                break
                
        assert user_message is not None, "Should find at least one user message"
        
        result = parser.parse_message(user_message)
        
        assert result is not None
        assert result['type'] == 'user'
        assert 'author' in result
        assert result['author'] is not None
        assert len(result['author']) > 0
        
    def test_parse_russian_text_message(self, parser, messages_soup):
        """Test parsing message with Russian text."""
        message_elements = messages_soup.find_all('div', class_='message')
        
        # Look for a message containing Russian text
        russian_message = None
        for msg in message_elements:
            content = parser.extract_content(msg)
            if content and ('Сергей' in content or 'joined' in content):
                russian_message = msg
                break
                
        if russian_message is not None:
            result = parser.parse_message(russian_message)
            
            assert result is not None
            assert 'Сергей' in result['content'] or 'joined' in result['content']
            
    def test_parse_all_messages_from_messages_html(self, parser, messages_soup):
        """Test parsing all messages from messages.html."""
        message_elements = messages_soup.find_all('div', class_='message')
        results = []
        
        for msg_element in message_elements:
            result = parser.parse_message(msg_element)
            if result:
                results.append(result)
                
        assert len(results) > 0
        assert len(results) == len(message_elements)  # Should parse all messages
        
        # Check that we have both service and user messages
        service_messages = [r for r in results if r['type'] == 'service']
        user_messages = [r for r in results if r['type'] == 'user']
        
        assert len(service_messages) > 0, "Should have service messages"
        assert len(user_messages) > 0, "Should have user messages"
        
    def test_parse_all_messages_from_messages2_html(self, parser, messages2_soup):
        """Test parsing all messages from messages2.html."""
        message_elements = messages2_soup.find_all('div', class_='message')
        results = []
        
        for msg_element in message_elements:
            result = parser.parse_message(msg_element)
            if result:
                results.append(result)
                
        assert len(results) > 0
        assert len(results) == len(message_elements)  # Should parse all messages
        
    def test_message_ids_are_unique_in_messages_html(self, parser, messages_soup):
        """Test that all message IDs are unique within the document."""
        message_elements = messages_soup.find_all('div', class_='message')
        message_ids = []
        
        for msg_element in message_elements:
            msg_id = parser.extract_message_id(msg_element)
            if msg_id:
                message_ids.append(msg_id)
                
        # All IDs should be unique
        assert len(message_ids) == len(set(message_ids)), "Message IDs should be unique"
        
    def test_content_extraction_handles_links_and_formatting(self, parser, messages_soup):
        """Test that content extraction works with links and HTML formatting."""
        message_elements = messages_soup.find_all('div', class_='message')
        
        # Look for message with links (should contain http or https)
        link_message = None
        for msg in message_elements:
            content = parser.extract_content(msg)
            if content and ('http' in content or 'https' in content):
                link_message = msg
                break
                
        if link_message is not None:
            result = parser.parse_message(link_message)
            
            assert result is not None
            assert 'http' in result['content'] or 'https' in result['content']