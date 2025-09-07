"""
ParseTelegramFileUseCase - Main use case for parsing Telegram HTML files.

This use case orchestrates the entire parsing workflow, integrating
TelegramParsingService and ValidationService with comprehensive error handling.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from pathlib import Path

from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession
from src.application.services.telegram_parsing_service import (
    TelegramParsingService, ParsingResult, ParsingError
)
from src.application.services.validation_service import (
    ValidationService, ValidationReport, ValidationError
)


class UseCaseError(Exception):
    """Custom exception for use case errors."""
    pass


@dataclass
class ParseTelegramFileRequest:
    """Request object for ParseTelegramFileUseCase."""
    file_path: Path
    validate_results: bool = True
    accuracy_threshold: float = 0.98
    
    def __post_init__(self):
        """Validate request parameters."""
        if not 0.0 <= self.accuracy_threshold <= 1.0:
            raise ValueError(f"Accuracy threshold must be between 0.0 and 1.0, got {self.accuracy_threshold}")


@dataclass
class ParseTelegramFileResponse:
    """Response object for ParseTelegramFileUseCase."""
    success: bool
    messages: List[Message]
    persons: List[Person]
    chat_session: Optional[ChatSession]
    validation_report: Optional[ValidationReport]
    extraction_metrics: Dict[str, Any]
    error_message: Optional[str]


class ParseTelegramFileUseCase:
    """
    Main use case for parsing Telegram HTML files.
    
    Orchestrates the complete parsing workflow with validation,
    error handling, and metrics generation according to GL-ERROR-LOGGING.md.
    """
    
    def __init__(
        self,
        parsing_service: Optional[TelegramParsingService] = None,
        validation_service: Optional[ValidationService] = None
    ):
        """Initialize use case with services."""
        self.parsing_service = parsing_service or TelegramParsingService()
        self.validation_service = validation_service or ValidationService()
    
    def execute(self, request: ParseTelegramFileRequest) -> ParseTelegramFileResponse:
        """Execute the main parsing workflow."""
        try:
            parsing_result = self.parsing_service.parse_html_file(request.file_path)
            
            validation_report = None
            if request.validate_results:
                validation_report = self._validate_parsing_results(
                    parsing_result, request.accuracy_threshold
                )
            
            extraction_metrics = self.calculate_extraction_metrics(
                parsing_result.messages, parsing_result.persons
            )
            
            success = True
            error_message = None
            
            if validation_report and not validation_report.is_valid:
                success = False
                error_message = f"Validation failed: {validation_report.summary}"
            
            return ParseTelegramFileResponse(
                success=success,
                messages=parsing_result.messages,
                persons=parsing_result.persons,
                chat_session=parsing_result.chat_session,
                validation_report=validation_report,
                extraction_metrics=extraction_metrics,
                error_message=error_message
            )
            
        except (ParsingError, ValidationError) as e:
            return self._create_error_response(str(e))
        except Exception as e:
            return self._create_error_response(f"Unexpected error: {str(e)}")
    
    def calculate_extraction_metrics(self, messages: List[Message], persons: List[Person]) -> Dict[str, Any]:
        """Calculate comprehensive extraction metrics."""
        return {
            'message_count': len(messages),
            'person_count': len(persons),
            'extraction_time': datetime.now(timezone.utc).isoformat(),
            'participants_per_message': len(persons) / len(messages) if messages else 0
        }
    
    def generate_quality_report(self, messages, persons, chat_session) -> ValidationReport:
        """Generate quality report using ValidationService."""
        return self.validation_service.generate_quality_report(messages, persons, chat_session)
    
    def _validate_parsing_results(self, parsing_result, accuracy_threshold) -> ValidationReport:
        """Validate parsing results with custom threshold."""
        validation_service = ValidationService(accuracy_threshold)
        return validation_service.validate_extraction_results(
            parsing_result.messages, parsing_result.persons, 
            parsing_result.chat_session, 1000
        )
    
    def _create_error_response(self, error_message: str) -> ParseTelegramFileResponse:
        """Create standardized error response."""
        return ParseTelegramFileResponse(
            False, [], [], None, None, {}, error_message
        )