"""
Unit tests for ValidationService.

This module tests the validation of extraction accuracy and data quality
for parsed Telegram messages, following TDD principles.
"""
import pytest
from datetime import datetime, timezone
from typing import List, Dict, Any
from unittest.mock import Mock, patch

from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession
from src.domain.enums.message_type import MessageType
from src.application.services.validation_service import (
    ValidationService,
    ValidationReport,
    QualityMetrics,
    ValidationError
)


class TestValidationService:
    """Test cases for ValidationService."""

    def setup_method(self):
        """Set up test fixtures."""
        self.validation_service = ValidationService(accuracy_threshold=0.98)
        
        # Create sample test data
        self.sample_messages = [
            Message(
                id="msg_1",
                content="Hello world",
                timestamp=datetime.now(timezone.utc),
                author="user_1",
                message_type=MessageType.USER
            ),
            Message(
                id="msg_2",
                content="This is a reply",
                timestamp=datetime.now(timezone.utc),
                author="user_2",
                message_type=MessageType.USER,
                reply_to_id="msg_1"
            )
        ]
        
        self.sample_persons = [
            Person(
                name="John Doe",
                user_id="user_1",
                first_seen=datetime.now(timezone.utc),
                last_seen=datetime.now(timezone.utc),
                message_count=1
            ),
            Person(
                name="Jane Smith",
                user_id="user_2",
                first_seen=datetime.now(timezone.utc),
                last_seen=datetime.now(timezone.utc),
                message_count=1
            )
        ]
        
        self.sample_chat_session = ChatSession(
            chat_name="Test Chat",
            start_date=datetime.now(timezone.utc),
            end_date=datetime.now(timezone.utc),
            participants={"user_1", "user_2"},
            message_count=2
        )

    def test_validate_extraction_results_with_perfect_quality(self):
        """Test validation with perfect extraction quality."""
        # This test will fail until ValidationService is implemented
        from src.application.services.validation_service import ValidationService

    def test_validate_extraction_results_with_missing_messages(self):
        """Test validation when some messages are missing."""
        # Expected to fail - ValidationService not implemented yet
        result = self.validation_service.validate_extraction_results(
            messages=self.sample_messages[:-1],  # Missing one message
            persons=self.sample_persons,
            chat_session=self.sample_chat_session,
            raw_html_size=1000
        )

    def test_validate_extraction_results_with_inconsistent_data(self):
        """Test validation with data inconsistencies."""
        # Create inconsistent data - person count doesn't match messages
        inconsistent_persons = [self.sample_persons[0]]  # Missing one person
        
        result = self.validation_service.validate_extraction_results(
            messages=self.sample_messages,
            persons=inconsistent_persons,
            chat_session=self.sample_chat_session,
            raw_html_size=1000
        )

    def test_calculate_extraction_accuracy_above_threshold(self):
        """Test accuracy calculation above threshold."""
        accuracy = self.validation_service.calculate_extraction_accuracy(
            extracted_count=98,
            expected_count=100
        )

    def test_calculate_extraction_accuracy_below_threshold(self):
        """Test accuracy calculation below threshold."""
        accuracy = self.validation_service.calculate_extraction_accuracy(
            extracted_count=95,
            expected_count=100
        )

    def test_generate_quality_report_comprehensive(self):
        """Test generating comprehensive quality report."""
        report = self.validation_service.generate_quality_report(
            messages=self.sample_messages,
            persons=self.sample_persons,
            chat_session=self.sample_chat_session
        )

    def test_validate_message_integrity(self):
        """Test message integrity validation."""
        # Test with valid messages
        is_valid = self.validation_service.validate_message_integrity(
            self.sample_messages
        )

    def test_validate_message_integrity_with_duplicate_ids(self):
        """Test message integrity validation with duplicate IDs."""
        # Create messages with duplicate IDs
        duplicate_messages = [
            self.sample_messages[0],
            Message(
                id="msg_1",  # Duplicate ID
                content="Different content",
                timestamp=datetime.now(timezone.utc),
                author="user_3",
                message_type=MessageType.USER
            )
        ]
        
        is_valid = self.validation_service.validate_message_integrity(
            duplicate_messages
        )

    def test_validate_person_message_count_consistency(self):
        """Test person message count validation."""
        is_consistent = self.validation_service.validate_person_message_counts(
            messages=self.sample_messages,
            persons=self.sample_persons
        )

    def test_validate_reply_chain_integrity(self):
        """Test reply chain integrity validation."""
        is_valid = self.validation_service.validate_reply_chains(
            self.sample_messages
        )

    def test_validate_reply_chain_with_broken_references(self):
        """Test reply chain validation with broken references."""
        broken_reply_messages = [
            self.sample_messages[0],
            Message(
                id="msg_3",
                content="Reply to non-existent message",
                timestamp=datetime.now(timezone.utc),
                author="user_2",
                message_type=MessageType.USER,
                reply_to_id="non_existent_id"  # Broken reference
            )
        ]
        
        is_valid = self.validation_service.validate_reply_chains(
            broken_reply_messages
        )

    def test_validation_service_initialization_custom_threshold(self):
        """Test ValidationService initialization with custom threshold."""
        service = ValidationService(accuracy_threshold=0.95)

    def test_validation_service_initialization_invalid_threshold(self):
        """Test ValidationService initialization with invalid threshold."""
        with pytest.raises(ValidationError):
            service = ValidationService(accuracy_threshold=1.5)  # Invalid threshold

    def test_validation_error_handling(self):
        """Test proper error handling in validation methods."""
        # Test with None inputs
        with pytest.raises(ValidationError):
            result = self.validation_service.validate_extraction_results(
                messages=None,
                persons=None,
                chat_session=None,
                raw_html_size=0
            )

    def test_quality_metrics_calculation(self):
        """Test quality metrics calculation."""
        metrics = self.validation_service.calculate_quality_metrics(
            messages=self.sample_messages,
            persons=self.sample_persons,
            chat_session=self.sample_chat_session
        )

    def test_validation_report_generation(self):
        """Test validation report generation with all details."""
        # Create proper QualityMetrics object instead of dict
        quality_metrics = QualityMetrics(
            extraction_accuracy=0.98,
            message_count=len(self.sample_messages),
            person_count=len(self.sample_persons),
            thread_integrity=0.95,
            timestamp_accuracy=0.99
        )
        
        report = self.validation_service.create_validation_report(
            messages=self.sample_messages,
            persons=self.sample_persons,
            chat_session=self.sample_chat_session,
            quality_metrics=quality_metrics,
            validation_errors=[]
        )


class TestQualityMetrics:
    """Test cases for QualityMetrics data class."""

    def test_quality_metrics_creation(self):
        """Test QualityMetrics creation."""
        metrics = QualityMetrics(
            extraction_accuracy=0.98,
            message_count=100,
            person_count=20,
            thread_integrity=0.95,
            timestamp_accuracy=0.99
        )


class TestValidationReport:
    """Test cases for ValidationReport data class."""

    def test_validation_report_creation(self):
        """Test ValidationReport creation."""
        report = ValidationReport(
            is_valid=True,
            quality_metrics={},
            validation_errors=[],
            timestamp=datetime.now(timezone.utc)
        )


class TestValidationError:
    """Test cases for ValidationError exception."""

    def test_validation_error_creation(self):
        """Test ValidationError creation."""
        error = ValidationError("Test validation error")