"""
ChatSession domain entity for representing chat conversation sessions.

This entity encapsulates all attributes and behaviors of a chat session,
including participants, timeline, and conversation metadata.
"""
from dataclasses import dataclass, replace
from datetime import datetime, timezone, timedelta
from typing import Set, Optional


@dataclass(frozen=True)
class ChatSession:
    """
    Domain entity representing a chat conversation session.
    
    This entity tracks the overall conversation context including
    participants, time boundaries, and session statistics.
    """
    
    chat_name: str
    start_date: datetime
    end_date: datetime
    participants: Set[str]
    message_count: int = 0
    description: Optional[str] = None
    
    def __post_init__(self) -> None:
        """Validate entity state after initialization."""
        if not self.chat_name.strip():
            raise ValueError("Chat name cannot be empty")
        
        if not self.participants:
            raise ValueError("Participants cannot be empty")
        
        if self.message_count < 0:
            raise ValueError("Message count cannot be negative")
        
        # Ensure timestamps are timezone-aware
        if self.start_date.tzinfo is None:
            object.__setattr__(self, 'start_date', 
                             self.start_date.replace(tzinfo=timezone.utc))
        
        if self.end_date.tzinfo is None:
            object.__setattr__(self, 'end_date', 
                             self.end_date.replace(tzinfo=timezone.utc))
        
        # Validate timeline consistency
        if self.start_date > self.end_date:
            raise ValueError("start_date cannot be after end_date")
        
        # Convert participants to frozenset for immutability
        if not isinstance(self.participants, frozenset):
            object.__setattr__(self, 'participants', 
                             frozenset(self.participants))
    
    def __eq__(self, other: object) -> bool:
        """Compare sessions by name and date range for equality."""
        if not isinstance(other, ChatSession):
            return NotImplemented
        return (self.chat_name == other.chat_name and 
                self.start_date == other.start_date and
                self.end_date == other.end_date)
    
    def __hash__(self) -> int:
        """Hash based on name and dates for use in sets and dictionaries."""
        return hash((self.chat_name, self.start_date, self.end_date))
    
    def __str__(self) -> str:
        """Return human-readable string representation."""
        return (f"ChatSession(name={self.chat_name}, "
                f"{self.participant_count} participants, "
                f"{self.message_count} messages)")
    
    def __repr__(self) -> str:
        """Return detailed string representation for debugging."""
        return (f"ChatSession(chat_name='{self.chat_name}', "
                f"start_date={self.start_date.isoformat()}, "
                f"end_date={self.end_date.isoformat()}, "
                f"participants={self.participants}, "
                f"message_count={self.message_count}, "
                f"description='{self.description}')")
    
    @property
    def duration(self) -> timedelta:
        """Calculate the duration of the chat session."""
        return self.end_date - self.start_date
    
    @property
    def participant_count(self) -> int:
        """Get the number of participants in this session."""
        return len(self.participants)
    
    def has_participant(self, user_id: str) -> bool:
        """
        Check if a user is a participant in this chat session.
        
        Args:
            user_id: The user ID to check
            
        Returns:
            True if user is a participant, False otherwise
        """
        return user_id in self.participants
    
    def add_participant(self, user_id: str) -> 'ChatSession':
        """
        Create a new ChatSession with an additional participant.
        
        Since the entity is immutable, this returns a new instance
        with the updated participant list.
        
        Args:
            user_id: The user ID to add
            
        Returns:
            New ChatSession instance with the additional participant
        """
        if user_id in self.participants:
            return self  # User already exists, return unchanged
        
        new_participants = self.participants | {user_id}
        
        return replace(self, participants=new_participants)