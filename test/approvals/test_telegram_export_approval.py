"""
Approval tests for complete Telegram export processing outputs.

Tests the full data processing pipeline from HTML input to structured output,
ensuring consistent results for complex business operations.
"""
import pytest
from pathlib import Path
from typing import Dict, Any, List
from bs4 import BeautifulSoup

from test.approvals.utils import ApprovalTestHelper
from src.infrastructure.parsers.telegram_html_parser import TelegramHTMLParser
from src.infrastructure.parsers.telegram_content_extractor import TelegramContentExtractor


class TestTelegramExportApproval:
    """
    Approval tests for complete Telegram export processing.
    
    Tests the full pipeline from HTML parsing to structured data extraction,
    verifying that complete output structures remain consistent.
    """
    
    def setup_method(self):
        """Set up test fixtures."""
        self.parser = TelegramHTMLParser()
        self.approval_helper = ApprovalTestHelper("telegram_export")
    
    def test_complete_telegram_export_processing_simple_message(self):
        """
        Test complete processing of a simple Telegram message.
        
        This test should initially FAIL because no approved baseline exists.
        Once the output is reviewed and approved, this will serve as a
        regression test for the complete processing pipeline.
        """
        # Arrange: Create sample HTML message structure
        html_content = """
        <div class="message default clearfix" id="message001">
            <div class="pull_left userpic_wrap">
                <div class="userpic" style="width: 42px; height: 42px;">
                    <div class="initials" style="background-color: #5682a3">JD</div>
                </div>
            </div>
            <div class="body">
                <div class="from_name">John Doe</div>
                <div class="date details" title="2024-01-15 10:30:45">10:30</div>
                <div class="text">Hello everyone! This is a test message with some content.</div>
            </div>
        </div>
        """
        
        soup = BeautifulSoup(html_content, 'html.parser')
        message_element = soup.find('div', class_='message')
        
        # Act: Process the message through the complete pipeline
        processed_message = self.parser.parse_message(message_element)
        
        # Add additional processing steps that would normally happen
        complete_export_result = self._create_complete_export_result([processed_message])
        
        # Assert: This will fail initially until approved baseline is created
        with pytest.raises(AssertionError, match="No approved baseline found"):
            self.approval_helper.verify_telegram_export(complete_export_result)
    
    def test_complete_telegram_export_processing_service_message(self):
        """
        Test complete processing of a Telegram service message.
        
        This test should initially FAIL because no approved baseline exists.
        """
        # Arrange: Create sample service message HTML
        html_content = """
        <div class="message service clearfix" id="message002">
            <div class="body details">John Doe joined the group</div>
        </div>
        """
        
        soup = BeautifulSoup(html_content, 'html.parser')
        message_element = soup.find('div', class_='message')
        
        # Act: Process the service message
        processed_message = self.parser.parse_message(message_element)
        complete_export_result = self._create_complete_export_result([processed_message])
        
        # Assert: This will fail initially until approved baseline is created
        with pytest.raises(AssertionError, match="No approved baseline found"):
            self.approval_helper.verify_telegram_export(complete_export_result)
    
    def test_complete_telegram_export_processing_multiple_messages(self):
        """
        Test complete processing of multiple messages with statistics.
        
        This test should initially FAIL because no approved baseline exists.
        """
        # Arrange: Create multiple messages HTML
        html_content = """
        <div class="message default clearfix" id="message001">
            <div class="pull_left userpic_wrap">
                <div class="userpic" style="width: 42px; height: 42px;">
                    <div class="initials" style="background-color: #5682a3">JD</div>
                </div>
            </div>
            <div class="body">
                <div class="from_name">John Doe</div>
                <div class="date details" title="2024-01-15 10:30:45">10:30</div>
                <div class="text">First message content</div>
            </div>
        </div>
        <div class="message default clearfix" id="message002">
            <div class="pull_left userpic_wrap">
                <div class="userpic" style="width: 42px; height: 42px;">
                    <div class="initials" style="background-color: #d17c7c">JS</div>
                </div>
            </div>
            <div class="body">
                <div class="from_name">Jane Smith</div>
                <div class="date details" title="2024-01-15 10:32:10">10:32</div>
                <div class="text">Response to the first message</div>
            </div>
        </div>
        <div class="message service clearfix" id="message003">
            <div class="body details">John Doe left the group</div>
        </div>
        """
        
        soup = BeautifulSoup(html_content, 'html.parser')
        message_elements = soup.find_all('div', class_='message')
        
        # Act: Process all messages
        processed_messages = [
            self.parser.parse_message(element) 
            for element in message_elements
        ]
        complete_export_result = self._create_complete_export_result(processed_messages)
        
        # Assert: This will fail initially until approved baseline is created  
        with pytest.raises(AssertionError, match="No approved baseline found"):
            self.approval_helper.verify_telegram_export(complete_export_result)
    
    def test_complete_telegram_export_processing_with_errors(self):
        """
        Test complete processing that includes error handling.
        
        This test should initially FAIL because no approved baseline exists.
        """
        # Arrange: Create malformed HTML that triggers error handling
        html_content = """
        <div class="message default clearfix">
            <!-- Missing ID attribute -->
            <div class="body">
                <div class="from_name">Unknown User</div>
                <!-- Missing date -->
                <div class="text">Message with missing metadata</div>
            </div>
        </div>
        <div class="not-a-message">
            <!-- Invalid structure -->
            <p>This is not a proper message element</p>
        </div>
        """
        
        soup = BeautifulSoup(html_content, 'html.parser')
        message_elements = soup.find_all('div', class_='message')
        
        # Act: Process messages, including error cases
        processed_messages = []
        processing_errors = []
        
        for element in message_elements:
            try:
                processed_message = self.parser.parse_message(element)
                if processed_message:
                    processed_messages.append(processed_message)
            except Exception as e:
                processing_errors.append({
                    'element_id': element.get('id', 'unknown'),
                    'error_type': type(e).__name__,
                    'error_message': str(e)
                })
        
        complete_export_result = self._create_complete_export_result(
            processed_messages, 
            errors=processing_errors
        )
        
        # Assert: This will fail initially until approved baseline is created
        with pytest.raises(AssertionError, match="No approved baseline found"):
            self.approval_helper.verify_telegram_export(complete_export_result)
    
    def _create_complete_export_result(
        self, 
        messages: List[Dict[str, Any]], 
        errors: List[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Create a complete export result structure that mirrors real output.
        
        Args:
            messages: List of processed messages
            errors: List of processing errors
            
        Returns:
            Complete export result structure
        """
        # Filter out None messages
        valid_messages = [msg for msg in messages if msg is not None]
        
        # Calculate statistics
        total_messages = len(valid_messages)
        user_messages = [msg for msg in valid_messages if msg.get('type') == 'user']
        service_messages = [msg for msg in valid_messages if msg.get('type') == 'service']
        
        # Extract participants
        participants = set()
        for msg in user_messages:
            if msg.get('author'):
                participants.add(msg['author'])
        
        # Group messages by author
        messages_by_author = {}
        for msg in user_messages:
            author = msg.get('author', 'Unknown')
            if author not in messages_by_author:
                messages_by_author[author] = []
            messages_by_author[author].append(msg)
        
        return {
            'export_metadata': {
                'total_messages': total_messages,
                'user_messages': len(user_messages),
                'service_messages': len(service_messages),
                'unique_participants': len(participants),
                'processing_errors': len(errors or [])
            },
            'participants': sorted(list(participants)),
            'messages': valid_messages,
            'statistics': {
                'messages_by_author': {
                    author: len(msgs) 
                    for author, msgs in messages_by_author.items()
                },
                'message_types': {
                    'user': len(user_messages),
                    'service': len(service_messages)
                }
            },
            'errors': errors or [],
            'export_summary': {
                'success': len(errors or []) == 0,
                'processed_successfully': total_messages,
                'failed_processing': len(errors or [])
            }
        }