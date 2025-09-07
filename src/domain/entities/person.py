"""
Person domain entity for representing chat participants.

This entity encapsulates all attributes and behaviors of a person
who participates in Telegram conversations, including their activity
timeline and message statistics.
"""
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from typing import Optional


@dataclass(frozen=True)
class Person:
    """
    Domain entity representing a chat participant.
    
    This entity tracks user identity, activity timeline, and participation
    statistics within the chat conversations.
    """
    
    name: str
    user_id: str
    first_seen: datetime
    last_seen: datetime
    message_count: int = 0
    
    def __post_init__(self) -> None:
        """Validate entity state after initialization."""
        if not self.name.strip():
            raise ValueError("Name cannot be empty")
        
        if not self.user_id.strip():
            raise ValueError("User ID cannot be empty")
        
        if self.message_count < 0:
            raise ValueError("Message count cannot be negative")
        
        # Ensure timestamps are timezone-aware
        if self.first_seen.tzinfo is None:
            object.__setattr__(self, 'first_seen', 
                             self.first_seen.replace(tzinfo=timezone.utc))
        
        if self.last_seen.tzinfo is None:
            object.__setattr__(self, 'last_seen', 
                             self.last_seen.replace(tzinfo=timezone.utc))
        
        # Validate timeline consistency
        if self.first_seen > self.last_seen:
            raise ValueError("first_seen cannot be after last_seen")
    
    def __eq__(self, other: object) -> bool:
        """Compare persons by user_id for equality."""
        if not isinstance(other, Person):
            return NotImplemented
        return self.user_id == other.user_id
    
    def __hash__(self) -> int:
        """Hash based on user_id for use in sets and dictionaries."""
        return hash(self.user_id)
    
    def __str__(self) -> str:
        """Return human-readable string representation."""
        return (f"Person(name={self.name}, "
                f"user_id={self.user_id}, "
                f"messages={self.message_count})")
    
    def __repr__(self) -> str:
        """Return detailed string representation for debugging."""
        return (f"Person(name='{self.name}', "
                f"user_id='{self.user_id}', "
                f"first_seen={self.first_seen.isoformat()}, "
                f"last_seen={self.last_seen.isoformat()}, "
                f"message_count={self.message_count})")
    
    @property
    def activity_duration(self) -> timedelta:
        """Calculate the duration of person's activity in the chat."""
        return self.last_seen - self.first_seen
    
    def is_active(self, days_threshold: int = 30) -> bool:
        """
        Check if person has been active within the specified threshold.
        
        Args:
            days_threshold: Number of days to consider as "recent activity"
            
        Returns:
            True if last_seen is within the threshold, False otherwise
        """
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_threshold)
        return self.last_seen >= cutoff_date