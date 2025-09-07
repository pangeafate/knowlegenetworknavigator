"""
Helper methods for TelegramParsingService.

Additional parsing methods to keep main service under 150 lines.
"""
from datetime import datetime, timezone
from typing import List, Dict, Any
from collections import defaultdict
import re
from bs4 import BeautifulSoup

from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession
from src.domain.enums.message_type import MessageType


class ParsingHelpers:
    """Helper methods for TelegramParsingService."""
    
    @staticmethod
    def extract_chat_metadata(html_content: str) -> Dict[str, Any]:
        """
        Extract chat metadata from HTML content.
        
        Args:
            html_content: Raw HTML content
            
        Returns:
            Dictionary with chat metadata
        """
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Try to extract chat name from title or header
        chat_name = "Unknown Chat"
        title = soup.find('title')
        if title:
            chat_name = title.get_text().strip()
        
        # Count participants and messages
        messages = soup.find_all('div', class_='message')
        participants = set()
        
        for msg in messages:
            from_name = msg.find('div', class_='from_name')
            if from_name:
                participants.add(from_name.get_text().strip())
        
        return {
            'chat_name': chat_name,
            'participant_count': len(participants),
            'message_count': len(messages),
            'date_range': ParsingHelpers._extract_date_range(messages)
        }
    
    @staticmethod
    def extract_messages_from_html(html_content: str) -> List[Dict[str, Any]]:
        """
        Extract messages from HTML content.
        
        Args:
            html_content: Raw HTML content
            
        Returns:
            List of message dictionaries
        """
        soup = BeautifulSoup(html_content, 'html.parser')
        messages = []
        
        message_divs = soup.find_all('div', class_='message')
        
        for idx, msg_div in enumerate(message_divs):
            try:
                # Extract basic message data
                from_name_elem = msg_div.find('div', class_='from_name')
                date_elem = msg_div.find('div', class_='date')
                text_elem = msg_div.find('div', class_='text')
                
                if from_name_elem and text_elem:
                    author = from_name_elem.get_text().strip()
                    content = text_elem.get_text().strip()
                    
                    # Parse timestamp
                    timestamp = datetime.now(timezone.utc)
                    if date_elem:
                        timestamp = ParsingHelpers._parse_timestamp(
                            date_elem.get_text().strip()
                        )
                    
                    message_data = {
                        'id': f"msg_{idx + 1}",
                        'content': content,
                        'author': author,
                        'timestamp': timestamp,
                        'message_type': MessageType.USER
                    }
                    
                    messages.append(message_data)
                    
            except Exception:
                # Skip malformed messages
                continue
        
        return messages
    
    @staticmethod
    def create_message_entities(raw_messages: List[Dict[str, Any]]) -> List[Message]:
        """
        Create Message entities from raw message data.
        
        Args:
            raw_messages: List of raw message dictionaries
            
        Returns:
            List of Message entities
        """
        messages = []
        
        for msg_data in raw_messages:
            try:
                message = Message(
                    id=msg_data['id'],
                    content=msg_data['content'],
                    timestamp=msg_data['timestamp'],
                    author=msg_data['author'],
                    message_type=msg_data.get('message_type', MessageType.USER),
                    reply_to_id=msg_data.get('reply_to_id'),
                    thread_id=msg_data.get('thread_id')
                )
                messages.append(message)
                
            except Exception:
                # Skip invalid messages
                continue
                
        return messages
    
    @staticmethod
    def extract_participants_from_messages(
        raw_messages: List[Dict[str, Any]]
    ) -> List[Person]:
        """
        Extract Person entities from messages.
        
        Args:
            raw_messages: List of raw message dictionaries
            
        Returns:
            List of Person entities
        """
        participant_data = defaultdict(lambda: {
            'first_seen': datetime.max.replace(tzinfo=timezone.utc),
            'last_seen': datetime.min.replace(tzinfo=timezone.utc),
            'message_count': 0
        })
        
        # Aggregate participant statistics
        for msg in raw_messages:
            author = msg.get('author')
            timestamp = msg.get('timestamp', datetime.now(timezone.utc))
            
            if author:
                data = participant_data[author]
                data['first_seen'] = min(data['first_seen'], timestamp)
                data['last_seen'] = max(data['last_seen'], timestamp)
                data['message_count'] += 1
        
        # Create Person entities
        persons = []
        for name, data in participant_data.items():
            try:
                person = Person(
                    name=name,
                    user_id=name.lower().replace(' ', '_'),
                    first_seen=data['first_seen'],
                    last_seen=data['last_seen'],
                    message_count=data['message_count']
                )
                persons.append(person)
            except Exception:
                # Skip invalid persons
                continue
                
        return persons
    
    @staticmethod
    def build_chat_session(
        chat_name: str, 
        messages: List[Message], 
        persons: List[Person]
    ) -> ChatSession:
        """
        Build ChatSession from messages and persons.
        
        Args:
            chat_name: Name of the chat
            messages: List of messages
            persons: List of persons
            
        Returns:
            ChatSession entity
        """
        if not messages:
            now = datetime.now(timezone.utc)
            return ChatSession(
                chat_name=chat_name,
                start_date=now,
                end_date=now,
                participants=set(),
                message_count=0
            )
        
        # Calculate date range
        timestamps = [msg.timestamp for msg in messages]
        start_date = min(timestamps)
        end_date = max(timestamps)
        
        # Get participant IDs
        participants = {person.user_id for person in persons}
        
        return ChatSession(
            chat_name=chat_name,
            start_date=start_date,
            end_date=end_date,
            participants=participants,
            message_count=len(messages)
        )
    
    @staticmethod
    def _parse_timestamp(date_str: str) -> datetime:
        """Parse timestamp from various formats."""
        # Try common formats
        formats = [
            '%Y-%m-%d %H:%M:%S',
            '%d.%m.%Y %H:%M:%S',
            '%Y-%m-%d',
            '%d.%m.%Y'
        ]
        
        for fmt in formats:
            try:
                dt = datetime.strptime(date_str, fmt)
                return dt.replace(tzinfo=timezone.utc)
            except ValueError:
                continue
        
        # Fallback to current time
        return datetime.now(timezone.utc)
    
    @staticmethod
    def _extract_date_range(message_elements) -> Dict[str, Any]:
        """Extract date range from message elements."""
        dates = []
        
        for msg in message_elements:
            date_elem = msg.find('div', class_='date')
            if date_elem:
                try:
                    date_str = date_elem.get_text().strip()
                    parsed_date = ParsingHelpers._parse_timestamp(date_str)
                    dates.append(parsed_date)
                except Exception:
                    continue
        
        if dates:
            return {
                'start_date': min(dates).isoformat(),
                'end_date': max(dates).isoformat()
            }
        
        return {
            'start_date': None,
            'end_date': None
        }