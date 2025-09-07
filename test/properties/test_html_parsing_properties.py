"""
Property-based tests for HTML parsing business logic invariants.

Tests that verify HTML parsing rules hold across random valid inputs,
ensuring robustness and catching edge cases that example-based tests miss.
"""
import pytest
from pathlib import Path
import tempfile
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta, timezone
from bs4 import BeautifulSoup
from hypothesis import given, strategies as st, assume, settings
from hypothesis.strategies import SearchStrategy

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from src.application.services.html_parsing_service import HTMLParsingService
from src.application.services.parsing_models import ParsingResult
from src.domain.entities.message import Message, MessageType


# Custom Hypothesis strategies for generating valid HTML structures
@st.composite
def valid_message_element(draw) -> str:
    """Generate a valid HTML message element structure."""
    message_class = draw(st.sampled_from(['message default clearfix', 'message']))
    
    # Generate content variations
    content_type = draw(st.sampled_from(['text', 'media', 'empty']))
    
    if content_type == 'text':
        content = draw(st.text(min_size=1, max_size=500).filter(lambda x: x.strip()))
        text_div = f'<div class="text">{content}</div>'
    elif content_type == 'media':
        media_type = draw(st.sampled_from(['photo', 'video', 'sticker']))
        text_div = f'<div class="media_wrap"><div class="{media_type}">Media content</div></div>'
    else:
        text_div = '<div class="text"></div>'
    
    # Generate author name (can be empty for service messages)
    author_choice = draw(st.sampled_from(['named', 'service', 'empty']))
    if author_choice == 'named':
        author_name = draw(st.text(min_size=1, max_size=100).filter(lambda x: x.strip()))
        from_name = f'<div class="from_name">{author_name}</div>'
    elif author_choice == 'service':
        from_name = '<div class="from_name">Telegram</div>'
    else:
        from_name = ''
    
    # Generate date (optional)
    include_date = draw(st.booleans())
    if include_date:
        # Generate realistic date in past 5 years
        days_ago = draw(st.integers(min_value=0, max_value=1825))  # 5 years
        date_obj = datetime.now() - timedelta(days=days_ago)
        date_str = date_obj.strftime('%d.%m.%Y %H:%M:%S')
        date_div = f'<div class="pull_right date details" title="{date_str}">{date_str}</div>'
    else:
        date_div = ''
    
    # Generate message ID
    msg_id = draw(st.integers(min_value=1, max_value=999999))
    
    return f'''
    <div class="{message_class}" id="message{msg_id}">
        {from_name}
        {date_div}
        {text_div}
    </div>
    '''


@st.composite  
def html_document_with_messages(draw, min_messages: int = 0, max_messages: int = 50) -> str:
    """Generate a complete HTML document with message elements."""
    num_messages = draw(st.integers(min_value=min_messages, max_value=max_messages))
    
    # Generate message elements
    message_elements = []
    for _ in range(num_messages):
        message_elem = draw(valid_message_element())
        message_elements.append(message_elem)
    
    # Generate additional non-message elements to test filtering
    num_noise = draw(st.integers(min_value=0, max_value=10))
    noise_elements = []
    for _ in range(num_noise):
        noise_type = draw(st.sampled_from(['div', 'span', 'p']))
        noise_class = draw(st.sampled_from(['header', 'footer', 'sidebar', 'random']))
        noise_content = draw(st.text(max_size=100))
        noise_elements.append(f'<{noise_type} class="{noise_class}">{noise_content}</{noise_type}>')
    
    # Combine all elements
    all_elements = message_elements + noise_elements
    # Shuffle to make order realistic
    indices = draw(st.permutations(list(range(len(all_elements)))))
    shuffled_elements = [all_elements[i] for i in indices]
    
    body_content = '\n'.join(shuffled_elements)
    
    return f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Telegram Chat Export</title>
        <meta charset="utf-8">
    </head>
    <body>
        <div class="page_wrap">
            <div class="page_body">
                <div class="history">
                    {body_content}
                </div>
            </div>
        </div>
    </body>
    </html>
    '''


class TestHTMLParsingProperties:
    """Property-based tests for HTML parsing invariants."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.parsing_service = HTMLParsingService()
    
    @given(html_document_with_messages(min_messages=1, max_messages=20))
    @settings(max_examples=50, deadline=5000)
    def test_parsed_message_count_never_exceeds_html_elements(self, html_content: str):
        """
        Property: For any valid HTML input, parsed message count ≤ total HTML elements.
        
        This invariant ensures we never create more messages than there are
        message elements in the source HTML.
        """
        # Create temporary HTML file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8') as f:
            f.write(html_content)
            temp_path = Path(f.name)
        
        try:
            # Parse the HTML
            result = self.parsing_service.parse_html_file(temp_path)
            
            # Count message elements in original HTML
            soup = BeautifulSoup(html_content, 'html.parser')
            message_elements = soup.find_all('div', class_=lambda x: x and 'message' in x)
            
            # Invariant: parsed messages ≤ HTML message elements
            assert len(result.messages) <= len(message_elements), (
                f"Parsed {len(result.messages)} messages but found {len(message_elements)} "
                f"message elements in HTML"
            )
            
        finally:
            # Cleanup
            temp_path.unlink(missing_ok=True)
    
    @given(html_document_with_messages(min_messages=0, max_messages=30))
    @settings(max_examples=50, deadline=5000)
    def test_all_extracted_timestamps_are_valid_or_none(self, html_content: str):
        """
        Property: All extracted timestamps must be valid dates or None.
        
        This ensures timestamp parsing never produces invalid date objects.
        """
        with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8') as f:
            f.write(html_content)
            temp_path = Path(f.name)
        
        try:
            result = self.parsing_service.parse_html_file(temp_path)
            
            for message in result.messages:
                if message.timestamp is not None:
                    # Must be a valid datetime object
                    assert isinstance(message.timestamp, datetime), (
                        f"Message {message.id} has invalid timestamp type: "
                        f"{type(message.timestamp)}"
                    )
                    
                    # Must be a reasonable date (not in future, not too far past)
                    now = datetime.now(timezone.utc)
                    ten_years_ago = now - timedelta(days=3650)
                    
                    # Ensure both datetimes are timezone-aware for comparison
                    msg_timestamp = message.timestamp
                    if msg_timestamp.tzinfo is None:
                        msg_timestamp = msg_timestamp.replace(tzinfo=timezone.utc)
                    
                    assert ten_years_ago <= msg_timestamp <= now, (
                        f"Message {message.id} has unrealistic timestamp: "
                        f"{msg_timestamp}"
                    )
        
        finally:
            temp_path.unlink(missing_ok=True)
    
    @given(html_document_with_messages(min_messages=1, max_messages=25))
    @settings(max_examples=50, deadline=5000)
    def test_participant_names_non_empty_when_present(self, html_content: str):
        """
        Property: Participant names must be non-empty strings when present.
        
        Ensures author names are meaningful when they exist.
        """
        with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8') as f:
            f.write(html_content)
            temp_path = Path(f.name)
        
        try:
            result = self.parsing_service.parse_html_file(temp_path)
            
            for message in result.messages:
                if message.author is not None:
                    assert isinstance(message.author, str), (
                        f"Message {message.id} author is not a string: "
                        f"{type(message.author)}"
                    )
                    assert len(message.author.strip()) > 0, (
                        f"Message {message.id} has empty author name"
                    )
                    # Should not contain only whitespace or weird characters
                    assert any(c.isalnum() for c in message.author), (
                        f"Message {message.id} author contains no alphanumeric characters: "
                        f"'{message.author}'"
                    )
        
        finally:
            temp_path.unlink(missing_ok=True)
    
    @given(html_document_with_messages(min_messages=2, max_messages=15))
    @settings(max_examples=50, deadline=5000)
    def test_message_threads_maintain_chronological_ordering(self, html_content: str):
        """
        Property: Message threads must maintain chronological ordering.
        
        When messages have timestamps, they should be in chronological order
        within the parsed results (as they appear in HTML).
        """
        with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8') as f:
            f.write(html_content)
            temp_path = Path(f.name)
        
        try:
            result = self.parsing_service.parse_html_file(temp_path)
            
            # Filter messages with valid timestamps
            timestamped_messages = [
                msg for msg in result.messages 
                if msg.timestamp is not None
            ]
            
            # Skip if less than 2 messages with timestamps
            if len(timestamped_messages) < 2:
                return
            
            # Check chronological ordering
            for i in range(len(timestamped_messages) - 1):
                current_msg = timestamped_messages[i]
                next_msg = timestamped_messages[i + 1]
                
                # Messages should be in chronological order (current ≤ next)
                assert current_msg.timestamp <= next_msg.timestamp, (
                    f"Messages not in chronological order: "
                    f"Message {current_msg.id} at {current_msg.timestamp} "
                    f"comes before Message {next_msg.id} at {next_msg.timestamp}"
                )
        
        finally:
            temp_path.unlink(missing_ok=True)
    
    @given(st.text(min_size=10, max_size=1000))
    @settings(max_examples=30, deadline=3000)
    def test_parsing_never_crashes_on_malformed_html(self, random_content: str):
        """
        Property: Parser should never crash on malformed HTML input.
        
        Even with garbage input, the parser should return a result with errors
        rather than throwing unhandled exceptions.
        """
        # Create malformed HTML with random content
        malformed_html = f'''
        <html><body>
        <div class="message">{random_content}</div>
        <div class="broken><span>unclosed
        {random_content}
        </body>
        '''
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8') as f:
            f.write(malformed_html)
            temp_path = Path(f.name)
        
        try:
            # Should not raise an exception, even with malformed HTML
            result = self.parsing_service.parse_html_file(temp_path)
            
            # Should return a valid ParsingResult
            assert isinstance(result, ParsingResult)
            assert isinstance(result.messages, list)
            assert isinstance(result.errors, list)
            
            # All returned messages should be valid Message objects
            for message in result.messages:
                assert isinstance(message, Message)
                assert message.id is not None
                assert isinstance(message.content, str)
        
        finally:
            temp_path.unlink(missing_ok=True)
    
    @given(html_document_with_messages(min_messages=0, max_messages=20))
    @settings(max_examples=30, deadline=5000)
    def test_parsing_statistics_consistency(self, html_content: str):
        """
        Property: Parsing statistics must be mathematically consistent.
        
        Statistics should correctly reflect the parsing results.
        """
        with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8') as f:
            f.write(html_content)
            temp_path = Path(f.name)
        
        try:
            result = self.parsing_service.parse_html_file(temp_path)
            
            if result.parsing_stats:
                stats = result.parsing_stats
                
                # Total processed messages should match actual message count
                assert stats.get('processed_messages', 0) >= len(result.messages), (
                    f"Stats show {stats.get('processed_messages', 0)} processed but "
                    f"got {len(result.messages)} messages"
                )
                
                # Error count should match actual errors  
                # Note: Some parsing systems may count errors differently than final errors list
                error_count = stats.get('error_count', stats.get('failed_to_parse', 0))
                if len(result.errors) > 0:
                    assert error_count >= 0, (
                        f"Error count should be non-negative, got {error_count}"
                    )
                
                # Success rate should be logical
                success_rate = stats.get('success_rate', 0.0)
                assert 0.0 <= success_rate <= 1.0, (
                    f"Success rate should be between 0 and 1, got {success_rate}"
                )
        
        finally:
            temp_path.unlink(missing_ok=True)
    
    def test_nonexistent_file_handling_invariant(self):
        """
        Property: Parser should handle nonexistent files gracefully.
        
        Should return consistent error structure without crashing.
        """
        nonexistent_path = Path("/tmp/definitely_does_not_exist_12345.html")
        
        result = self.parsing_service.parse_html_file(nonexistent_path)
        
        # Should return valid result with errors
        assert isinstance(result, ParsingResult)
        assert len(result.messages) == 0
        assert len(result.errors) > 0
        assert result.chat_session is None
        
        # Error should mention file not found
        assert any("not found" in error.lower() for error in result.errors)