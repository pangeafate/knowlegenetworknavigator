"""
HTML Parsing Service - Application layer orchestrator for HTML file parsing.

This service coordinates the parsing of HTML files using infrastructure components
and returns domain entities and parsing statistics.
"""
from pathlib import Path
from bs4 import BeautifulSoup

from src.infrastructure.parsers.telegram_html_parser import TelegramHTMLParser
from .parsing_models import ParsingResult
from .message_converter import MessageConverter


class HTMLParsingService:
    """
    Application service for orchestrating HTML file parsing operations.
    
    Coordinates parsing workflow:
    1. Load and validate HTML files
    2. Extract message elements using infrastructure parsers
    3. Convert to domain entities
    4. Generate parsing statistics
    5. Return structured results
    """
    
    def __init__(self):
        """Initialize the service with required infrastructure components."""
        self._parser = TelegramHTMLParser()
        self._converter = MessageConverter()
    
    def parse_html_file(self, file_path: Path) -> ParsingResult:
        """
        Parse an HTML file and return structured results.
        
        Args:
            file_path: Path to the HTML file to parse
            
        Returns:
            ParsingResult with messages, session info, and statistics
        """
        errors = []
        
        # Validate file exists
        if not file_path.exists():
            errors.append(f"File not found: {file_path}")
            return ParsingResult([], None, {}, errors)
        
        try:
            # Load HTML content
            with open(file_path, 'r', encoding='utf-8') as f:
                soup = BeautifulSoup(f.read(), 'html.parser')
            
            # Find all message elements
            message_elements = soup.find_all('div', class_='message')
            
            # Parse messages
            parsed_data = []
            for element in message_elements:
                try:
                    message_data = self._parser.parse_message(element)
                    if message_data:
                        parsed_data.append(message_data)
                except Exception as e:
                    errors.append(f"Failed to parse message element: {str(e)}")
            
            # Convert to domain entities
            messages = self._converter.convert_to_domain_messages(parsed_data, errors)
            
            # Generate chat session
            chat_session = self._converter.create_chat_session(file_path.stem, messages)
            
            # Generate statistics
            stats = self._converter.generate_parsing_stats(
                len(message_elements), 
                len(parsed_data),
                len(errors),
                messages
            )
            
            return ParsingResult(
                messages=messages,
                chat_session=chat_session,
                parsing_stats=stats.__dict__,
                errors=errors
            )
            
        except Exception as e:
            errors.append(f"Failed to parse HTML file: {str(e)}")
            return ParsingResult([], None, {}, errors)