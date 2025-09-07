"""
Message Converter - Converts parsed HTML data to domain entities.

This module handles the conversion of raw parsed HTML data to proper
domain entities with validation and error handling.
"""
from typing import List, Dict, Any, Optional
from datetime import datetime

from src.domain.entities.message import Message
from src.domain.entities.chat_session import ChatSession
from src.domain.enums.message_type import MessageType
from .parsing_models import ParsingStats


class MessageConverter:
    """Converts parsed message data to domain entities."""
    
    def convert_to_domain_messages(
        self, 
        parsed_data: List[Dict[str, Any]], 
        errors: List[str]
    ) -> List[Message]:
        """Convert parsed message data to domain entities."""
        messages = []
        
        for data in parsed_data:
            try:
                # Parse timestamp
                timestamp = self._parse_timestamp(data.get('timestamp'))
                if not timestamp:
                    errors.append(f"Invalid timestamp for message {data.get('id')}")
                    continue
                
                # Determine message type
                message_type = MessageType.SERVICE if data.get('type') == 'service' else MessageType.USER
                
                # Create message entity
                message = Message(
                    id=data['id'],
                    content=data.get('content', ''),
                    timestamp=timestamp,
                    author=data.get('author', 'System'),
                    message_type=message_type
                )
                messages.append(message)
                
            except Exception as e:
                errors.append(f"Failed to create message entity: {str(e)}")
        
        return messages
    
    def _parse_timestamp(self, timestamp_str: Optional[str]) -> Optional[datetime]:
        """Parse timestamp string to datetime object."""
        if not timestamp_str:
            return None
        
        try:
            # Handle various timestamp formats
            formats = [
                # Telegram format: "17.02.2019 16:28:12 +0200" (after cleaning)
                "%d.%m.%Y %H:%M:%S %z",
                "%d.%m.%Y %H:%M:%S",
                # Other common formats
                "%Y-%m-%d %H:%M:%S",
                "%m/%d/%Y %H:%M:%S"
            ]
            
            for fmt in formats:
                try:
                    # Handle timezone format issues
                    cleaned_timestamp = timestamp_str
                    if "UTC+" in timestamp_str or "UTC-" in timestamp_str:
                        # Convert "UTC+02:00" to "+0200" format for Python
                        import re
                        # Replace "UTC+02:00" with "+0200"
                        cleaned_timestamp = re.sub(r'UTC([+-]\d{2}):(\d{2})', r'\1\2', timestamp_str)
                    
                    return datetime.strptime(cleaned_timestamp, fmt)
                except ValueError:
                    continue
            
            return None
        except Exception:
            return None
    
    def create_chat_session(
        self, 
        chat_name: str, 
        messages: List[Message]
    ) -> Optional[ChatSession]:
        """Create a chat session from parsed messages."""
        if not messages:
            return None
        
        try:
            participants = set(msg.author for msg in messages if msg.message_type == MessageType.USER)
            timestamps = [msg.timestamp for msg in messages]
            
            return ChatSession(
                chat_name=chat_name,
                start_date=min(timestamps),
                end_date=max(timestamps),
                participants=participants,
                message_count=len(messages)
            )
        except Exception:
            return None
    
    def generate_parsing_stats(
        self,
        total_elements: int,
        successfully_parsed: int,
        failed_count: int,
        messages: List[Message]
    ) -> ParsingStats:
        """Generate parsing statistics."""
        service_msgs = sum(1 for msg in messages if msg.message_type == MessageType.SERVICE)
        user_msgs = len(messages) - service_msgs
        
        unique_authors = len(set(
            msg.author for msg in messages 
            if msg.message_type == MessageType.USER
        ))
        
        date_range = None
        if messages:
            timestamps = [msg.timestamp for msg in messages]
            date_range = (min(timestamps), max(timestamps))
        
        accuracy = (successfully_parsed / total_elements * 100) if total_elements > 0 else 0.0
        
        return ParsingStats(
            total_elements=total_elements,
            successfully_parsed=successfully_parsed,
            failed_to_parse=failed_count,
            service_messages=service_msgs,
            user_messages=user_msgs,
            unique_authors=unique_authors,
            date_range=date_range,
            accuracy_percentage=round(accuracy, 2)
        )