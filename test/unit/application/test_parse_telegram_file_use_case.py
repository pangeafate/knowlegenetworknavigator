"""
Unit tests for ParseTelegramFileUseCase.

This module tests the main use case that ties everything together,
orchestrating parsing workflow with error handling following TDD principles.
"""
import pytest
from datetime import datetime, timezone
from typing import List, Dict, Any
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession
from src.domain.enums.message_type import MessageType
from src.application.use_cases.parse_telegram_file_use_case import (
    ParseTelegramFileUseCase,
    ParseTelegramFileRequest,
    ParseTelegramFileResponse,
    UseCaseError
)


class TestParseTelegramFileUseCase:
    """Test cases for ParseTelegramFileUseCase."""

    def setup_method(self):
        """Set up test fixtures."""
        # Now implemented - create use case instance
        self.use_case = ParseTelegramFileUseCase()
            
        # Sample request data
        self.sample_request = ParseTelegramFileRequest(
            file_path=Path("test_chat.html"),
            validate_results=True,
            accuracy_threshold=0.98
        )
        
    def _create_mock_parsing_result(self):
        """Create a mock ParsingResult for testing."""
        now = datetime.now(timezone.utc)
        messages = [
            Message(
                id="1",
                content="Test message",
                timestamp=now,
                author="Alice",
                message_type=MessageType.USER
            )
        ]
        persons = [
            Person(name="Alice", user_id="alice_1", first_seen=now, last_seen=now, message_count=1),
            Person(name="Bob", user_id="bob_1", first_seen=now, last_seen=now, message_count=0)
        ]
        chat_session = ChatSession(
            chat_name="Test Chat",
            start_date=now,
            end_date=now,
            participants={"alice_1", "bob_1"},
            message_count=1
        )
        
        from src.application.services.telegram_parsing_service import ParsingResult
        return ParsingResult(
            messages=messages,
            persons=persons,
            chat_session=chat_session,
            extraction_metrics={"message_count": len(messages), "participant_count": len(persons)}
        )
    
    def _create_mock_validation_report(self, is_valid=True):
        """Create a mock ValidationReport for testing."""
        from src.application.services.validation_service import ValidationReport, QualityMetrics
        quality_metrics = QualityMetrics(
            extraction_accuracy=0.98 if is_valid else 0.85,
            message_count=1,
            person_count=2,
            thread_integrity=0.95,
            timestamp_accuracy=0.99
        )
        return ValidationReport(
            is_valid=is_valid,
            quality_metrics=quality_metrics,
            validation_errors=[] if is_valid else ["Low accuracy score"],
            timestamp=datetime.now(timezone.utc),
            summary=f"Validation {'PASSED' if is_valid else 'FAILED'}"
        )

    def test_execute_successful_parsing(self):
        """Test successful telegram file parsing execution."""
        # Mock successful parsing
        with patch.object(self.use_case.parsing_service, 'parse_html_file') as mock_parse:
            with patch.object(self.use_case, '_validate_parsing_results') as mock_validate:
                # Set up mocks
                mock_parse.return_value = self._create_mock_parsing_result()
                mock_validate.return_value = self._create_mock_validation_report(True)
                
                result = self.use_case.execute(self.sample_request)
                
                assert isinstance(result, ParseTelegramFileResponse)
                assert result.success is True

    def test_execute_with_nonexistent_file(self):
        """Test execution with nonexistent file."""
        request = ParseTelegramFileRequest(
            file_path=Path("nonexistent.html"),
            validate_results=True
        )
        
        result = self.use_case.execute(request)
        
        assert result.success is False
        assert result.error_message is not None

    def test_execute_with_invalid_html(self):
        """Test execution with invalid HTML content."""
        # Mock file that exists but has invalid content
        with patch('pathlib.Path.exists', return_value=True):
            with patch('pathlib.Path.read_text', return_value="<invalid>html"):
                result = self.use_case.execute(self.sample_request)
                
                # Should handle gracefully
                assert isinstance(result, ParseTelegramFileResponse)

    def test_execute_with_validation_failure(self):
        """Test execution when validation fails."""
        request = ParseTelegramFileRequest(
            file_path=Path("low_quality.html"),
            validate_results=True,
            accuracy_threshold=0.99  # Very high threshold
        )
        
        # Mock the parsing service to return results
        with patch.object(self.use_case.parsing_service, 'parse_html_file') as mock_parse:
            with patch.object(self.use_case, '_validate_parsing_results') as mock_validate:
                mock_parse.return_value = self._create_mock_parsing_result()
                mock_validate.return_value = self._create_mock_validation_report(False)  # Validation failure
                
                result = self.use_case.execute(request)
                
                # Should still return results but mark as validation failure
                assert isinstance(result, ParseTelegramFileResponse)
                assert not result.success
                assert "validation" in result.error_message.lower()

    def test_execute_without_validation(self):
        """Test execution without validation step."""
        request = ParseTelegramFileRequest(
            file_path=Path("test_chat.html"),
            validate_results=False
        )
        
        result = self.use_case.execute(request)
        
        assert isinstance(result, ParseTelegramFileResponse)
        # Validation report should still be None or empty
        assert result.validation_report is None or not result.validation_report.is_valid

    def test_execute_with_custom_services(self):
        """Test execution with custom parsing and validation services."""
        mock_parsing_service = Mock()
        mock_validation_service = Mock()
        
        # Configure mock return values
        mock_parsing_service.parse_html_file.return_value = self._create_mock_parsing_result()
        
        use_case = ParseTelegramFileUseCase(
            parsing_service=mock_parsing_service,
            validation_service=mock_validation_service
        )
        
        # Mock the validation method since the use case creates a new ValidationService internally
        with patch.object(use_case, '_validate_parsing_results') as mock_validate:
            mock_validate.return_value = self._create_mock_validation_report(True)
            
            result = use_case.execute(self.sample_request)
            
            # Parsing service should have been called
            mock_parsing_service.parse_html_file.assert_called_once()
            # Validation should have been called if enabled
            if self.sample_request.validate_results:
                mock_validate.assert_called_once()

    def test_calculate_extraction_metrics(self):
        """Test extraction metrics calculation."""
        now = datetime.now(timezone.utc)
        sample_messages = [
            Message(
                id="msg_1",
                content="Hello",
                timestamp=now,
                author="user_1",
                message_type=MessageType.USER
            )
        ]
        
        sample_persons = [
            Person(
                name="John Doe",
                user_id="user_1",
                first_seen=now,
                last_seen=now,
                message_count=1
            )
        ]
        
        metrics = self.use_case.calculate_extraction_metrics(
            sample_messages, 
            sample_persons
        )
        
        assert 'message_count' in metrics
        assert 'person_count' in metrics
        assert 'extraction_time' in metrics

    def test_generate_quality_report(self):
        """Test quality report generation."""
        now = datetime.now(timezone.utc)
        sample_messages = [
            Message(
                id="msg_1",
                content="Test message",
                timestamp=now,
                author="user_1",
                message_type=MessageType.USER
            )
        ]
        sample_persons = [
            Person(
                name="Test User",
                user_id="user_1",
                first_seen=now,
                last_seen=now,
                message_count=1
            )
        ]
        sample_chat_session = ChatSession(
            chat_name="Test Chat",
            start_date=now,
            end_date=now,
            participants={"user_1"},
            message_count=1
        )
        
        report = self.use_case.generate_quality_report(
            sample_messages,
            sample_persons, 
            sample_chat_session
        )
        
        assert report is not None

    def test_error_handling_parsing_service_error(self):
        """Test error handling when parsing service fails."""
        # Mock parsing service to raise exception
        mock_parsing_service = Mock()
        mock_parsing_service.parse_html_file.side_effect = Exception("Parsing failed")
        
        use_case = ParseTelegramFileUseCase(parsing_service=mock_parsing_service)
        
        result = use_case.execute(self.sample_request)
        
        assert result.success is False
        assert "parsing failed" in result.error_message.lower()

    def test_error_handling_validation_service_error(self):
        """Test error handling when validation service fails."""
        # Mock validation service to raise exception
        mock_validation_service = Mock()
        mock_validation_service.validate_extraction_results.side_effect = Exception("Validation failed")
        
        use_case = ParseTelegramFileUseCase(validation_service=mock_validation_service)
        
        result = use_case.execute(self.sample_request)
        
        # Should handle validation error gracefully
        assert isinstance(result, ParseTelegramFileResponse)

    def test_use_case_initialization_default_services(self):
        """Test use case initialization with default services."""
        use_case = ParseTelegramFileUseCase()
        
        assert use_case.parsing_service is not None
        assert use_case.validation_service is not None

    def test_use_case_initialization_custom_services(self):
        """Test use case initialization with custom services."""
        mock_parsing = Mock()
        mock_validation = Mock()
        
        use_case = ParseTelegramFileUseCase(
            parsing_service=mock_parsing,
            validation_service=mock_validation
        )
        
        assert use_case.parsing_service == mock_parsing
        assert use_case.validation_service == mock_validation


class TestParseTelegramFileRequest:
    """Test cases for ParseTelegramFileRequest data class."""

    def test_request_creation_minimal(self):
        """Test request creation with minimal parameters."""
        request = ParseTelegramFileRequest(
            file_path=Path("test.html")
        )
        
        assert request.file_path == Path("test.html")
        assert request.validate_results is True  # Default
        assert request.accuracy_threshold == 0.98  # Default

    def test_request_creation_full_parameters(self):
        """Test request creation with all parameters."""
        request = ParseTelegramFileRequest(
            file_path=Path("test.html"),
            validate_results=False,
            accuracy_threshold=0.95
        )
        
        assert request.file_path == Path("test.html")
        assert request.validate_results is False
        assert request.accuracy_threshold == 0.95

    def test_request_validation_invalid_threshold(self):
        """Test request validation with invalid accuracy threshold."""
        with pytest.raises(ValueError):
            ParseTelegramFileRequest(
                file_path=Path("test.html"),
                accuracy_threshold=1.5  # Invalid threshold
            )


class TestParseTelegramFileResponse:
    """Test cases for ParseTelegramFileResponse data class."""

    def test_response_creation_success(self):
        """Test successful response creation."""
        response = ParseTelegramFileResponse(
            success=True,
            messages=[],
            persons=[],
            chat_session=None,
            validation_report=None,
            extraction_metrics={},
            error_message=None
        )
        
        assert response.success is True
        assert response.messages == []
        assert response.error_message is None

    def test_response_creation_failure(self):
        """Test failure response creation."""
        response = ParseTelegramFileResponse(
            success=False,
            messages=[],
            persons=[],
            chat_session=None,
            validation_report=None,
            extraction_metrics={},
            error_message="Test error"
        )
        
        assert response.success is False
        assert response.error_message == "Test error"


class TestUseCaseError:
    """Test cases for UseCaseError exception."""

    def test_use_case_error_creation(self):
        """Test UseCaseError creation."""
        error = UseCaseError("Test use case error")
        assert str(error) == "Test use case error"