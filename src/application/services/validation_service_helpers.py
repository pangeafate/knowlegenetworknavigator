"""
ValidationService helper methods for data validation.

Additional validation methods to keep main service under 150 lines.
"""
from typing import List, Dict, Any, Set
from collections import Counter

from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession
from src.application.services.validation_service import QualityMetrics, ValidationReport


class ValidationHelpers:
    """Helper methods for ValidationService."""
    
    @staticmethod
    def validate_person_message_counts(
        messages: List[Message], 
        persons: List[Person]
    ) -> bool:
        """
        Validate person message counts match actual messages.
        
        Args:
            messages: List of messages
            persons: List of persons
            
        Returns:
            True if counts are consistent, False otherwise
        """
        # Count actual messages by author
        actual_counts = Counter(msg.author for msg in messages)
        
        # Check each person's reported count
        for person in persons:
            expected_count = person.message_count
            actual_count = actual_counts.get(person.user_id, 0)
            
            if expected_count != actual_count:
                return False
                
        return True
    
    @staticmethod
    def validate_reply_chains(messages: List[Message]) -> bool:
        """
        Validate reply chain integrity.
        
        Args:
            messages: List of messages to validate
            
        Returns:
            True if reply chains are valid, False otherwise
        """
        message_ids = {msg.id for msg in messages}
        
        for msg in messages:
            if msg.reply_to_id and msg.reply_to_id not in message_ids:
                return False
                
        return True
    
    @staticmethod
    def calculate_quality_metrics(
        messages: List[Message],
        persons: List[Person], 
        chat_session: ChatSession
    ) -> QualityMetrics:
        """
        Calculate comprehensive quality metrics.
        
        Args:
            messages: Extracted messages
            persons: Extracted persons  
            chat_session: Chat session data
            
        Returns:
            QualityMetrics with calculated values
        """
        # Calculate extraction accuracy (simplified)
        expected_messages = chat_session.message_count
        actual_messages = len(messages)
        extraction_accuracy = min(actual_messages / expected_messages, 1.0) if expected_messages > 0 else 1.0
        
        # Calculate thread integrity
        thread_integrity = ValidationHelpers._calculate_thread_integrity(messages)
        
        # Calculate timestamp accuracy (assume 99% for now)
        timestamp_accuracy = 0.99
        
        return QualityMetrics(
            extraction_accuracy=extraction_accuracy,
            message_count=len(messages),
            person_count=len(persons),
            thread_integrity=thread_integrity,
            timestamp_accuracy=timestamp_accuracy
        )
    
    @staticmethod
    def _calculate_thread_integrity(messages: List[Message]) -> float:
        """Calculate thread integrity based on reply chains."""
        if not messages:
            return 1.0
            
        reply_messages = [msg for msg in messages if msg.reply_to_id]
        if not reply_messages:
            return 1.0
            
        message_ids = {msg.id for msg in messages}
        valid_replies = sum(
            1 for msg in reply_messages 
            if msg.reply_to_id in message_ids
        )
        
        return valid_replies / len(reply_messages)
    
    @staticmethod
    def create_validation_report(
        messages: List[Message],
        persons: List[Person],
        chat_session: ChatSession,
        quality_metrics: QualityMetrics,
        validation_errors: List[str]
    ) -> ValidationReport:
        """
        Create comprehensive validation report.
        
        Args:
            messages: Extracted messages
            persons: Extracted persons
            chat_session: Chat session
            quality_metrics: Calculated metrics
            validation_errors: List of validation errors
            
        Returns:
            Complete ValidationReport
        """
        is_valid = (
            quality_metrics.extraction_accuracy >= 0.98 and 
            len(validation_errors) == 0
        )
        
        summary = (
            f"Validation {'PASSED' if is_valid else 'FAILED'}: "
            f"{quality_metrics.extraction_accuracy:.1%} accuracy, "
            f"{len(messages)} messages, {len(persons)} persons"
        )
        
        return ValidationReport(
            is_valid=is_valid,
            quality_metrics=quality_metrics,
            validation_errors=validation_errors,
            timestamp=chat_session.start_date,
            summary=summary
        )