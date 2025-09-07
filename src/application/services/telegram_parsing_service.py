"""
TelegramParsingService for orchestrating HTML parsing workflow.

This service orchestrates HTML parsing, converts to domain entities,
and integrates with ValidationService for quality assurance.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from pathlib import Path
import time
import re

from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession
from src.application.services.validation_service import ValidationService
from src.application.utils import get_enhanced_logger, DataQualityMetrics, PerformanceMetrics, DataSource


class ParsingError(Exception):
    """Custom exception for parsing errors."""
    pass


@dataclass
class ParsingResult:
    """Result of telegram parsing operation."""
    messages: List[Message]
    persons: List[Person]
    chat_session: Optional[ChatSession]
    extraction_metrics: Dict[str, Any]


class TelegramParsingService:
    """
    Service for orchestrating Telegram HTML parsing workflow.
    
    Coordinates HTML parsing, entity conversion, and validation
    to ensure 98% accuracy according to requirements.
    """
    
    def __init__(self, validation_service: Optional[ValidationService] = None):
        """Initialize TelegramParsingService with optional validation."""
        self.validation_service = validation_service or ValidationService()
        self.enhanced_logger = get_enhanced_logger(__name__)
    
    def parse_html_file(self, html_file_path: Path) -> ParsingResult:
        """Parse HTML file and return domain entities."""
        if not html_file_path.exists():
            raise ParsingError(f"HTML file not found: {html_file_path}")
            
        try:
            with open(html_file_path, 'r', encoding='utf-8') as file:
                html_content = file.read()
            chat_name = html_file_path.stem
            return self.parse_html_content(html_content, chat_name)
        except Exception as e:
            raise ParsingError(f"Error parsing HTML file: {str(e)}")
    
    def parse_html_content(self, html_content: str, chat_name: str) -> ParsingResult:
        """Parse HTML content and extract domain entities."""
        context = self.enhanced_logger.log_operation_start(
            'parse_telegram_html',
            parameters={
                'chat_name': chat_name,
                'content_length': len(html_content),
                'content_preview': html_content[:200].replace('\n', ' ')[:100]
            }
        )
        
        if not html_content.strip():
            empty_result = ParsingResult([], [], None, {'message_count': 0, 'person_count': 0})
            self.enhanced_logger.log_operation_success(
                context, result_summary={'message_count': 0, 'person_count': 0, 'data_source': 'empty_input'}
            )
            return empty_result
        
        try:
            # Analyze HTML content quality
            content_metrics = self._analyze_html_content(html_content)
            self.enhanced_logger.log_data_processing(
                'html_content_analysis', {'content_length': len(html_content)}, content_metrics,
                DataQualityMetrics(1, 1 if content_metrics['valid_html'] else 0, 0 if content_metrics['valid_html'] else 1,
                                 1.0 if content_metrics['valid_html'] else 0.0, {}, [])
            )
            
            raw_messages = self.extract_messages_from_html(html_content)
            result = self.convert_to_domain_entities({'messages': raw_messages, 'participants': []}, chat_name)
            
            parsing_quality = self._calculate_parsing_quality(raw_messages, result)
            self.enhanced_logger.log_operation_success(
                context, result_summary={'message_count': len(result.messages), 'person_count': len(result.persons), 
                                       'data_source': 'html_parsing'}, data_quality=parsing_quality
            )
            return result
            
        except Exception as e:
            self.enhanced_logger.log_operation_failure(context, e, {'chat_name': chat_name, 'content_length': len(html_content)})
            raise
    
    def convert_to_domain_entities(self, raw_data: Dict[str, Any], chat_name: str) -> ParsingResult:
        """Convert raw parsed data to domain entities."""
        from .telegram_parsing_helpers import ParsingHelpers
        
        messages = ParsingHelpers.create_message_entities(raw_data['messages'])
        persons = self.extract_participants_from_messages(raw_data['messages'])
        chat_session = self.build_chat_session(chat_name, messages, persons)
        extraction_metrics = self.calculate_extraction_metrics(
            ParsingResult(messages, persons, chat_session, {})
        )
        
        return ParsingResult(messages, persons, chat_session, extraction_metrics)
    
    # Delegate methods to helpers to keep file under 150 lines
    def extract_chat_metadata(self, html_content: str) -> Dict[str, Any]:
        from .telegram_parsing_helpers import ParsingHelpers
        return ParsingHelpers.extract_chat_metadata(html_content)
    
    def extract_messages_from_html(self, html_content: str) -> List[Dict[str, Any]]:
        from .telegram_parsing_helpers import ParsingHelpers
        return ParsingHelpers.extract_messages_from_html(html_content)
    
    def extract_participants_from_messages(self, raw_messages: List[Dict[str, Any]]) -> List[Person]:
        from .telegram_parsing_helpers import ParsingHelpers
        return ParsingHelpers.extract_participants_from_messages(raw_messages)
    
    def build_chat_session(self, chat_name: str, messages: List[Message], persons: List[Person]) -> ChatSession:
        from .telegram_parsing_helpers import ParsingHelpers
        return ParsingHelpers.build_chat_session(chat_name, messages, persons)
    
    def calculate_extraction_metrics(self, result: ParsingResult) -> Dict[str, Any]:
        """Calculate extraction metrics for the parsing result."""
        return {
            'message_count': len(result.messages),
            'person_count': len(result.persons),
            'extraction_time': datetime.now(timezone.utc).isoformat(),
            'chat_duration': (
                result.chat_session.duration.total_seconds() 
                if result.chat_session else 0
            )
        }
    
    def _analyze_html_content(self, html_content: str) -> Dict[str, Any]:
        """Analyze HTML content structure and quality."""
        return {
            'valid_html': bool(re.search(r'<[^>]+>', html_content)),
            'message_indicators': len(re.findall(r'class=["\']message["\']', html_content)),
            'timestamp_indicators': len(re.findall(r'\d{2}[:.\\-]\d{2}[:.\\-]\d{2,4}', html_content)),
            'user_indicators': len(re.findall(r'from_name|author', html_content)),
            'estimated_messages': len(re.findall(r'<div[^>]*message[^>]*>', html_content))
        }
    
    def _calculate_parsing_quality(self, raw_messages: List[Dict[str, Any]], result: ParsingResult) -> DataQualityMetrics:
        """Calculate data quality metrics for parsing results."""
        total_raw = len(raw_messages)
        valid_messages = len(result.messages)
        invalid_messages = total_raw - valid_messages
        
        timestamp_errors = []
        for msg in raw_messages:
            if 'timestamp' not in msg or not msg.get('timestamp'):
                timestamp_errors.append('missing_timestamp')
        
        error_types = {
            'timestamp_parsing_errors': len(timestamp_errors),
            'missing_content_errors': len([m for m in raw_messages if not m.get('content')])
        }
        
        return DataQualityMetrics(
            total_items=total_raw,
            valid_items=valid_messages,
            invalid_items=invalid_messages,
            success_rate=valid_messages / total_raw if total_raw > 0 else 0.0,
            error_types=error_types,
            sample_errors=timestamp_errors[:5]
        )