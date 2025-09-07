"""
Stats format utilities presentation component.

Contains message formatting, content truncation, and display utilities.
Pure presentation logic with no I/O operations or domain logic.
"""
from typing import List, Dict, Any, Optional
from datetime import datetime


class MessageFormatter:
    """Utility for formatting individual messages."""
    
    def format_message_for_display(self, message) -> Dict[str, str]:
        """Format a single message for display."""
        return {
            'author': message.author if message.author else 'Unknown',
            'content': message.content or '',
            'timestamp': self._format_timestamp(message.timestamp)
        }
    
    def _format_timestamp(self, timestamp) -> str:
        """Format timestamp for display."""
        if timestamp and isinstance(timestamp, datetime):
            return timestamp.strftime('%Y-%m-%d %H:%M:%S')
        return 'Unknown'


class ContentTruncator:
    """Utility for truncating content."""
    
    def __init__(self, limit: int = 200):
        """Initialize truncator with character limit."""
        self.limit = limit
    
    def truncate_content(self, content: str) -> str:
        """Truncate content if it exceeds the limit."""
        if len(content) > self.limit:
            return content[:self.limit] + '...'
        return content


class TimestampFormatter:
    """Utility for formatting timestamps."""
    
    def format_timestamp(self, timestamp) -> str:
        """Format timestamp for display."""
        if timestamp and isinstance(timestamp, datetime):
            return timestamp.strftime('%Y-%m-%d %H:%M:%S')
        return 'Unknown'


class StatsFormatUtils:
    """
    Presentation component for statistics formatting operations.
    
    Handles message formatting, content truncation, and display utilities
    without any I/O operations or domain logic.
    """
    
    def __init__(self):
        """Initialize format utils with helper components."""
        self.message_formatter = MessageFormatter()
        self.content_truncator = ContentTruncator()
        self.timestamp_formatter = TimestampFormatter()
    
    def format_sample_messages(
        self, 
        messages: List, 
        limit: Optional[int] = None
    ) -> List[Dict[str, str]]:
        """
        Format messages for web display sample.
        
        Args:
            messages: List of message objects to format
            limit: Optional limit on number of messages to format
            
        Returns:
            List of formatted message dictionaries
        """
        if limit:
            messages = messages[:limit]
            
        sample_messages = []
        for msg in messages:
            formatted = {
                'author': msg.author if msg.author else 'Unknown',
                'content': self._truncate_content(msg.content),
                'timestamp': self._format_timestamp(msg.timestamp)
            }
            sample_messages.append(formatted)
        
        return sample_messages
    
    def _truncate_content(self, content: str) -> str:
        """Truncate content if too long."""
        return self.content_truncator.truncate_content(content or '')
    
    def _format_timestamp(self, timestamp) -> str:
        """Format timestamp for display."""
        return self.timestamp_formatter.format_timestamp(timestamp)
    
    def format_statistics_display(self, stats_data: Dict[str, Any]) -> Dict[str, str]:
        """
        Format statistics data for web display.
        
        Args:
            stats_data: Raw statistics data
            
        Returns:
            Formatted statistics for display
        """
        return {
            'total_messages': self.format_number_with_commas(
                stats_data.get('total_messages', 0)
            ),
            'total_participants': str(stats_data.get('total_participants', 0)),
            'accuracy': self.format_accuracy_percentage(
                stats_data.get('estimated_accuracy', 0.0)
            ),
            'files_processed': str(stats_data.get('files_processed', 0))
        }
    
    def format_error_statistics(self, error_message: str) -> Dict[str, Any]:
        """
        Format error statistics for display.
        
        Args:
            error_message: Error message to include
            
        Returns:
            Error statistics dictionary
        """
        return {
            'total_messages': 0,
            'participants': 0,
            'accuracy': 0.0,
            'sample_messages': [],
            'error': error_message
        }
    
    def create_statistics_summary(
        self,
        messages: List,
        participants: List,
        accuracy: float,
        sample_messages: List,
        error_message: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create comprehensive statistics summary for display.
        
        Args:
            messages: List of all messages
            participants: List of participants
            accuracy: Calculated accuracy
            sample_messages: Sample messages to display
            error_message: Optional error message
            
        Returns:
            Complete statistics summary
        """
        formatted_samples = self.format_sample_messages(sample_messages)
        
        summary = {
            'total_messages': len(messages),
            'participants': len(participants),
            'accuracy': accuracy,
            'sample_messages': formatted_samples
        }
        
        if error_message:
            summary['error'] = error_message
        
        return summary
    
    def format_accuracy_percentage(self, accuracy: float) -> str:
        """
        Format accuracy as percentage string.
        
        Args:
            accuracy: Accuracy value (0-100)
            
        Returns:
            Formatted percentage string
        """
        return f"{accuracy:.1f}%"
    
    def format_number_with_commas(self, number: int) -> str:
        """
        Format large numbers with comma separators.
        
        Args:
            number: Number to format
            
        Returns:
            Formatted number string
        """
        return f"{number:,}"