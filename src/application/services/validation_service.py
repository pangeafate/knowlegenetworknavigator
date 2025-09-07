"""
ValidationService for Telegram message extraction validation.

This service validates extraction accuracy and data quality,
ensuring 98% accuracy target is met according to GL-ERROR-LOGGING.md principles.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import List

from src.domain.entities.message import Message
from src.domain.entities.person import Person  
from src.domain.entities.chat_session import ChatSession


class ValidationError(Exception):
    """Custom exception for validation errors."""
    pass


@dataclass
class QualityMetrics:
    """Data class for extraction quality metrics."""
    extraction_accuracy: float
    message_count: int
    person_count: int
    thread_integrity: float
    timestamp_accuracy: float
    data_consistency: float = 1.0
    

@dataclass
class ValidationReport:
    """Comprehensive validation report."""
    is_valid: bool
    quality_metrics: QualityMetrics
    validation_errors: List[str]
    timestamp: datetime
    summary: str = ""
    

class ValidationService:
    """
    Service for validating Telegram extraction results.
    
    Validates data quality, extraction accuracy, and generates 
    comprehensive quality reports with 98% accuracy target.
    """
    
    def __init__(self, accuracy_threshold: float = 0.98):
        """Initialize ValidationService with accuracy threshold."""
        if not 0.0 <= accuracy_threshold <= 1.0:
            raise ValidationError(
                f"Accuracy threshold must be between 0.0 and 1.0, got {accuracy_threshold}"
            )
        self.accuracy_threshold = accuracy_threshold
    
    def validate_extraction_results(
        self,
        messages: List[Message],
        persons: List[Person],
        chat_session: ChatSession,
        raw_html_size: int
    ) -> ValidationReport:
        """Validate complete extraction results."""
        if any(param is None for param in [messages, persons, chat_session]):
            raise ValidationError("All parameters must be non-None")
            
        from .validation_service_helpers import ValidationHelpers
        
        validation_errors = []
        
        # Validate message integrity
        if not self.validate_message_integrity(messages):
            validation_errors.append("Message integrity validation failed")
            
        # Validate person-message count consistency
        if not ValidationHelpers.validate_person_message_counts(messages, persons):
            validation_errors.append("Person message count inconsistency")
            
        # Validate reply chains
        if not ValidationHelpers.validate_reply_chains(messages):
            validation_errors.append("Reply chain integrity validation failed")
            
        # Calculate quality metrics
        quality_metrics = ValidationHelpers.calculate_quality_metrics(
            messages, persons, chat_session
        )
        
        is_valid = (
            quality_metrics.extraction_accuracy >= self.accuracy_threshold and
            len(validation_errors) == 0
        )
        
        return ValidationReport(
            is_valid=is_valid,
            quality_metrics=quality_metrics,
            validation_errors=validation_errors,
            timestamp=datetime.now(timezone.utc),
            summary=f"Validation {'PASSED' if is_valid else 'FAILED'} "
                   f"with {quality_metrics.extraction_accuracy:.2%} accuracy"
        )
    
    def calculate_extraction_accuracy(
        self, extracted_count: int, expected_count: int
    ) -> float:
        """Calculate extraction accuracy percentage."""
        if expected_count == 0:
            return 1.0 if extracted_count == 0 else 0.0
        return min(extracted_count / expected_count, 1.0)
    
    def validate_message_integrity(self, messages: List[Message]) -> bool:
        """Validate message integrity (unique IDs, valid data)."""
        if not messages:
            return True
        # Check for unique message IDs
        message_ids = [msg.id for msg in messages]
        if len(set(message_ids)) != len(message_ids):
            return False
        # Check for valid message data
        for msg in messages:
            if not msg.id or not msg.author or not msg.content:
                return False
        return True
    
    # Delegate methods to helpers to keep file under 150 lines
    def validate_person_message_counts(self, messages, persons) -> bool:
        from .validation_service_helpers import ValidationHelpers
        return ValidationHelpers.validate_person_message_counts(messages, persons)
    
    def validate_reply_chains(self, messages) -> bool:
        from .validation_service_helpers import ValidationHelpers
        return ValidationHelpers.validate_reply_chains(messages)
    
    def calculate_quality_metrics(self, messages, persons, chat_session):
        from .validation_service_helpers import ValidationHelpers
        return ValidationHelpers.calculate_quality_metrics(messages, persons, chat_session)
        
    def create_validation_report(self, messages, persons, chat_session, quality_metrics, validation_errors):
        from .validation_service_helpers import ValidationHelpers
        return ValidationHelpers.create_validation_report(
            messages, persons, chat_session, quality_metrics, validation_errors
        )
    
    def generate_quality_report(self, messages, persons, chat_session):
        from .validation_service_helpers import ValidationHelpers
        quality_metrics = ValidationHelpers.calculate_quality_metrics(messages, persons, chat_session)
        return ValidationHelpers.create_validation_report(
            messages, persons, chat_session, quality_metrics, []
        )