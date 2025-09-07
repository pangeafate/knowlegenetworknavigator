"""
Data models for HTML parsing service results and statistics.

Contains dataclasses and value objects used by the HTML parsing service
to return structured parsing results and statistics.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple

from src.domain.entities.message import Message
from src.domain.entities.chat_session import ChatSession


@dataclass(frozen=True)
class ParsingResult:
    """Result of HTML file parsing operation."""
    
    messages: List[Message]
    chat_session: Optional[ChatSession]
    parsing_stats: Dict[str, Any]
    errors: List[str]


@dataclass(frozen=True)
class ParsingStats:
    """Statistics from parsing operation."""
    
    total_elements: int
    successfully_parsed: int
    failed_to_parse: int
    service_messages: int
    user_messages: int
    unique_authors: int
    date_range: Optional[Tuple[datetime, datetime]]
    accuracy_percentage: float
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate as a percentage."""
        return self.accuracy_percentage
    
    @property 
    def has_errors(self) -> bool:
        """Check if parsing had any failures."""
        return self.failed_to_parse > 0
    
    def __str__(self) -> str:
        """Human readable statistics summary."""
        return (f"Parsed {self.successfully_parsed}/{self.total_elements} elements "
                f"({self.accuracy_percentage}% success), "
                f"{self.user_messages} user messages, "
                f"{self.service_messages} service messages, "
                f"{self.unique_authors} unique authors")