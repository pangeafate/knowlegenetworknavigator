"""
TelegramContentExtractor - Helper class for extracting specific content from Telegram HTML elements.

This module provides focused methods for extracting different types of content
from BeautifulSoup elements representing Telegram messages.
"""
from typing import Optional
from bs4 import Tag


class TelegramContentExtractor:
    """
    Helper class for extracting specific content types from Telegram HTML elements.
    
    Handles extraction of:
    - Message content text
    - Timestamps
    - Author names
    - Message types
    """
    
    @staticmethod
    def extract_content(message_element: Optional[Tag]) -> Optional[str]:
        """
        Extract message content from message element.
        
        Args:
            message_element: BeautifulSoup Tag representing a message div
            
        Returns:
            Message content string or None if not found
        """
        if message_element is None:
            return None
            
        # For service messages, content is in .body.details
        body_details = message_element.find('div', class_='body details')
        if body_details:
            return body_details.get_text(strip=True)
            
        # For user messages, content is in .text
        text_element = message_element.find('div', class_='text')
        if text_element:
            return text_element.get_text(strip=True)
            
        return None
    
    @staticmethod
    def extract_timestamp(message_element: Optional[Tag]) -> Optional[str]:
        """
        Extract timestamp from user message elements.
        
        Args:
            message_element: BeautifulSoup Tag representing a message div
            
        Returns:
            Timestamp string or None if not found
        """
        if message_element is None:
            return None
            
        # Look for timestamp in user messages (in .date element with title attribute)
        date_element = message_element.find('div', class_='date details')
        if date_element and date_element.get('title'):
            return date_element.get('title')
            
        # Fallback to looking for just .date class
        date_element = message_element.find('div', class_='date')
        if date_element:
            # Try title attribute first, then text content
            title = date_element.get('title')
            if title:
                return title
            return date_element.get_text(strip=True)
            
        return None
    
    @staticmethod
    def extract_author(message_element: Optional[Tag]) -> Optional[str]:
        """
        Extract author name from user message elements.
        
        Args:
            message_element: BeautifulSoup Tag representing a message div
            
        Returns:
            Author name string or None if not found (e.g., service messages)
        """
        if message_element is None:
            return None
            
        # Only user messages have authors
        classes = message_element.get('class', [])
        if 'service' in classes:
            return None
            
        from_name_element = message_element.find('div', class_='from_name')
        if from_name_element:
            return from_name_element.get_text(strip=True)
            
        return None
    
    @staticmethod
    def determine_message_type(message_element: Optional[Tag]) -> Optional[str]:
        """
        Determine if message is a service message or user message.
        
        Args:
            message_element: BeautifulSoup Tag representing a message div
            
        Returns:
            'service' or 'user' or None if cannot determine
        """
        if message_element is None:
            return None
            
        classes = message_element.get('class', [])
        
        if 'service' in classes:
            return 'service'
        elif 'default' in classes:
            return 'user'
            
        return None