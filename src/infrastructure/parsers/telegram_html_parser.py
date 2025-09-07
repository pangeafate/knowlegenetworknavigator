"""
TelegramHTMLParser - Infrastructure layer component for parsing Telegram HTML exports.

This module provides functionality to parse HTML-exported Telegram chat data,
extracting message information, timestamps, authors, and content while handling
both service messages and user messages.

Following clean architecture principles, this parser focuses solely on 
HTML parsing concerns and delegates business logic to higher layers.
"""
from typing import Optional, Dict, Any
from bs4 import Tag
from .telegram_content_extractor import TelegramContentExtractor


class TelegramHTMLParser:
    """
    Parser for Telegram HTML export files.
    
    Handles parsing of div.message elements with IDs, extracting:
    - Message IDs
    - Message types (service vs user)
    - Timestamps
    - Message content
    - Author information (for user messages)
    
    Supports Russian/English text content.
    Delegates content extraction to TelegramContentExtractor.
    """
    
    def __init__(self):
        """Initialize the parser."""
        self.extractor = TelegramContentExtractor()
    
    def parse_message(self, message_element: Optional[Tag]) -> Optional[Dict[str, Any]]:
        """
        Parse a single message element and extract all relevant information.
        
        Args:
            message_element: BeautifulSoup Tag representing a message div
            
        Returns:
            Dictionary with message data or None if invalid input
        """
        if message_element is None:
            return None
            
        message_data = {
            'id': self.extract_message_id(message_element),
            'type': self.determine_message_type(message_element),
            'content': self.extract_content(message_element)
        }
        
        # Add timestamp if available
        timestamp = self.extract_timestamp(message_element)
        if timestamp:
            message_data['timestamp'] = timestamp
            
        # Add author for user messages
        if message_data['type'] == 'user':
            author = self.extract_author(message_element)
            if author:
                message_data['author'] = author
                
        return message_data
    
    def extract_message_id(self, message_element: Optional[Tag]) -> Optional[str]:
        """
        Extract message ID from message element.
        
        Args:
            message_element: BeautifulSoup Tag representing a message div
            
        Returns:
            Message ID string or None if not found
        """
        if message_element is None:
            return None
            
        return message_element.get('id')
    
    def extract_timestamp(self, message_element: Optional[Tag]) -> Optional[str]:
        """Extract timestamp using the extractor."""
        return self.extractor.extract_timestamp(message_element)
    
    def extract_content(self, message_element: Optional[Tag]) -> Optional[str]:
        """Extract content using the extractor."""
        return self.extractor.extract_content(message_element)
    
    def determine_message_type(self, message_element: Optional[Tag]) -> Optional[str]:
        """Determine message type using the extractor."""
        return self.extractor.determine_message_type(message_element)
    
    def extract_author(self, message_element: Optional[Tag]) -> Optional[str]:
        """Extract author using the extractor."""
        return self.extractor.extract_author(message_element)