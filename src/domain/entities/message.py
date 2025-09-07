"""
Message domain entity for representing Telegram messages.

This entity encapsulates all attributes and behaviors of a message
within the Telegram conversation context, including content, metadata,
and relationships to other messages and users.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

from src.domain.enums.message_type import MessageType


@dataclass(frozen=True)
class Message:
    """
    Domain entity representing a Telegram message.
    
    This is a core entity in the domain model, representing individual
    messages with their metadata, content, and relationships.
    """
    
    id: str
    content: str
    timestamp: datetime
    author: str
    message_type: MessageType
    reply_to_id: Optional[str] = None
    thread_id: Optional[str] = None
    
    def __post_init__(self) -> None:
        """Validate entity state after initialization."""
        if not self.id.strip():
            raise ValueError("Message ID cannot be empty")
        
        if not self.author.strip():
            raise ValueError("Author cannot be empty")
        
        # Ensure timestamp is timezone-aware
        if self.timestamp.tzinfo is None:
            # Convert naive timestamp to UTC
            object.__setattr__(self, 'timestamp', 
                             self.timestamp.replace(tzinfo=timezone.utc))
    
    def __eq__(self, other: object) -> bool:
        """Compare messages by ID for equality."""
        if not isinstance(other, Message):
            return NotImplemented
        return self.id == other.id
    
    def __hash__(self) -> int:
        """Hash based on ID for use in sets and dictionaries."""
        return hash(self.id)
    
    def __str__(self) -> str:
        """Return human-readable string representation."""
        content_preview = (self.content[:50] + "..." 
                         if len(self.content) > 50 
                         else self.content)
        
        return (f"Message(id={self.id}, "
                f"author={self.author}, "
                f"content='{content_preview}')")
    
    def __repr__(self) -> str:
        """Return detailed string representation for debugging."""
        return (f"Message(id='{self.id}', "
                f"content='{self.content}', "
                f"timestamp={self.timestamp.isoformat()}, "
                f"author='{self.author}', "
                f"message_type={self.message_type}, "
                f"reply_to_id={self.reply_to_id}, "
                f"thread_id={self.thread_id})")