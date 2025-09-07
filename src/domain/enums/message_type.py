"""
MessageType enumeration for categorizing different types of messages.

Defines the core message types found in Telegram chat parsing:
- USER: Regular user messages
- SERVICE: System/service messages (joins, leaves, etc.)
- DATE_MARKER: Date divider messages
"""
from enum import Enum, auto


class MessageType(Enum):
    """Enumeration of message types in Telegram conversations."""
    
    USER = auto()
    SERVICE = auto()
    DATE_MARKER = auto()
    
    def __str__(self) -> str:
        """Return a human-readable string representation."""
        return self.name.lower().replace('_', ' ')
    
    def __repr__(self) -> str:
        """Return a detailed string representation."""
        return f"MessageType.{self.name}"