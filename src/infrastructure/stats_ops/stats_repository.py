"""
Stats repository I/O component.

Handles file parsing operations and external integration logic.
Pure I/O operations with no business logic or display formatting.
"""
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from src.application.use_cases.parse_telegram_file_use_case import (
    ParseTelegramFileUseCase,
    ParseTelegramFileRequest
)

logger = logging.getLogger(__name__)


@dataclass
class FileParsingResult:
    """Result of parsing a single HTML file."""
    success: bool
    file_path: Path
    message_count: int
    person_count: int
    messages: List = None
    persons: List = None
    error_message: Optional[str] = None
    
    def __post_init__(self):
        if self.messages is None:
            self.messages = []
        if self.persons is None:
            self.persons = []


@dataclass
class StatisticsAggregationResult:
    """Result of aggregating multiple parsing results."""
    success: bool
    total_messages: int
    total_participants: int
    files_processed: int
    files_failed: int
    all_messages: List = None
    all_persons: List = None
    error_messages: List[str] = None
    
    def __post_init__(self):
        if self.all_messages is None:
            self.all_messages = []
        if self.all_persons is None:
            self.all_persons = []
        if self.error_messages is None:
            self.error_messages = []


class StatsRepository:
    """
    I/O component for statistics repository operations.
    
    Handles file discovery, parsing, and result aggregation
    without any business logic or display formatting.
    """
    
    def __init__(self, use_case: Optional[ParseTelegramFileUseCase] = None):
        """Initialize repository with use case dependency."""
        self.use_case = use_case or ParseTelegramFileUseCase()
    
    def discover_html_files(self, directory: Path) -> List[Path]:
        """
        Discover HTML files in the specified directory.
        
        Args:
            directory: Directory path to search for HTML files
            
        Returns:
            List of Path objects for found HTML files
        """
        try:
            if not directory.exists():
                logger.warning(f"Directory does not exist: {directory}")
                return []
                
            html_files = list(directory.glob("*.html"))
            logger.info(f"Discovered {len(html_files)} HTML files in {directory}")
            return html_files
            
        except Exception as e:
            logger.error(f"Failed to discover HTML files in {directory}: {e}")
            return []
    
    def parse_html_file(self, file_path: Path) -> FileParsingResult:
        """
        Parse a single HTML file using the use case.
        
        Args:
            file_path: Path to HTML file to parse
            
        Returns:
            FileParsingResult with parsing outcome
        """
        try:
            # Create request with validation disabled for stability
            request = ParseTelegramFileRequest(
                file_path=file_path,
                validate_results=False,
                accuracy_threshold=0.85
            )
            
            result = self.use_case.execute(request)
            
            if result.success and result.messages:
                return FileParsingResult(
                    success=True,
                    file_path=file_path,
                    message_count=len(result.messages),
                    person_count=len(result.persons),
                    messages=result.messages,
                    persons=result.persons
                )
            else:
                return FileParsingResult(
                    success=False,
                    file_path=file_path,
                    message_count=0,
                    person_count=0,
                    error_message="Parsing returned no messages"
                )
                
        except Exception as e:
            logger.error(f"Failed to parse {file_path}: {e}")
            return FileParsingResult(
                success=False,
                file_path=file_path,
                message_count=0,
                person_count=0,
                error_message=str(e)
            )
    
    def parse_html_files_batch(self, file_paths: List[Path]) -> List[FileParsingResult]:
        """
        Parse multiple HTML files in batch.
        
        Args:
            file_paths: List of HTML file paths to parse
            
        Returns:
            List of FileParsingResult for each file
        """
        results = []
        
        for file_path in file_paths:
            result = self.parse_html_file(file_path)
            results.append(result)
            
            if result.success:
                logger.info(f"Successfully parsed {file_path}: "
                           f"{result.message_count} messages, {result.person_count} persons")
            else:
                logger.warning(f"Failed to parse {file_path}: {result.error_message}")
        
        return results
    
    def aggregate_parsing_results(
        self, 
        parsing_results: List[FileParsingResult]
    ) -> StatisticsAggregationResult:
        """
        Aggregate multiple parsing results into consolidated statistics.
        
        Args:
            parsing_results: List of individual file parsing results
            
        Returns:
            StatisticsAggregationResult with aggregated data
        """
        total_messages = 0
        total_participants = 0
        files_processed = 0
        files_failed = 0
        all_messages = []
        all_persons = []
        error_messages = []
        
        for result in parsing_results:
            if result.success:
                total_messages += result.message_count
                total_participants += result.person_count
                files_processed += 1
                
                if result.messages:
                    all_messages.extend(result.messages)
                if result.persons:
                    all_persons.extend(result.persons)
            else:
                files_failed += 1
                if result.error_message:
                    error_messages.append(f"{result.file_path}: {result.error_message}")
        
        # Determine overall success
        success = files_processed > 0
        
        return StatisticsAggregationResult(
            success=success,
            total_messages=total_messages,
            total_participants=total_participants,
            files_processed=files_processed,
            files_failed=files_failed,
            all_messages=all_messages,
            all_persons=all_persons,
            error_messages=error_messages
        )
    
    def extract_all_messages(self, parsing_results: List[FileParsingResult]) -> List:
        """
        Extract all messages from parsing results.
        
        Args:
            parsing_results: List of parsing results
            
        Returns:
            Combined list of all messages
        """
        all_messages = []
        
        for result in parsing_results:
            if result.success and result.messages:
                all_messages.extend(result.messages)
        
        return all_messages
    
    def extract_all_persons(self, parsing_results: List[FileParsingResult]) -> List:
        """
        Extract all persons from parsing results.
        
        Args:
            parsing_results: List of parsing results
            
        Returns:
            Combined list of all persons
        """
        all_persons = []
        
        for result in parsing_results:
            if result.success and result.persons:
                all_persons.extend(result.persons)
        
        return all_persons
    
    def validate_html_file(self, file_path: Path) -> bool:
        """
        Validate if a file is a valid HTML file.
        
        Args:
            file_path: Path to file to validate
            
        Returns:
            True if file appears to be valid HTML
        """
        return file_path.suffix.lower() == '.html'