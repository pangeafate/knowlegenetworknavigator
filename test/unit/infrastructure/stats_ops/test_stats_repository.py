"""
Test suite for StatsRepository I/O component.

Tests file parsing operations and external integration logic.
"""
import pytest
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch, call
from typing import List

from src.infrastructure.stats_ops.stats_repository import (
    StatsRepository,
    FileParsingResult,
    StatisticsAggregationResult
)


class TestStatsRepository:
    """Test suite for statistics repository I/O operations."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.mock_use_case = Mock()
        self.repository = StatsRepository(use_case=self.mock_use_case)
    
    def test_discovers_html_files_successfully(self):
        """Test successful discovery of HTML files."""
        with patch('pathlib.Path.glob') as mock_glob:
            mock_files = [Path("file1.html"), Path("file2.html")]
            mock_glob.return_value = mock_files
            
            files = self.repository.discover_html_files(Path("HTML_DATA"))
            
            assert len(files) == 2
            assert all(str(f).endswith('.html') for f in files)
            mock_glob.assert_called_once_with("*.html")
    
    def test_handles_empty_directory(self):
        """Test handling of directory with no HTML files."""
        with patch('pathlib.Path.glob') as mock_glob:
            mock_glob.return_value = []
            
            files = self.repository.discover_html_files(Path("EMPTY_DIR"))
            
            assert len(files) == 0
    
    def test_parses_single_html_file_successfully(self):
        """Test successful parsing of a single HTML file."""
        test_file = Path("test.html")
        
        # Setup mock response
        mock_result = Mock()
        mock_result.success = True
        mock_result.messages = [Mock(), Mock()]  # 2 messages
        mock_result.persons = [Mock()]  # 1 person
        
        self.mock_use_case.execute.return_value = mock_result
        
        result = self.repository.parse_html_file(test_file)
        
        assert result.success is True
        assert result.message_count == 2
        assert result.person_count == 1
        assert result.file_path == test_file
        
        # Verify use case was called with correct parameters
        self.mock_use_case.execute.assert_called_once()
        call_args = self.mock_use_case.execute.call_args[0][0]
        assert call_args.file_path == test_file
        assert call_args.validate_results is False
    
    def test_handles_file_parsing_failure(self):
        """Test handling of file parsing failures."""
        test_file = Path("broken.html")
        
        # Setup mock failure
        self.mock_use_case.execute.side_effect = Exception("Parsing failed")
        
        result = self.repository.parse_html_file(test_file)
        
        assert result.success is False
        assert result.message_count == 0
        assert result.person_count == 0
        assert "Parsing failed" in result.error_message
    
    def test_processes_multiple_files_batch(self):
        """Test batch processing of multiple HTML files."""
        test_files = [Path("file1.html"), Path("file2.html")]
        
        # Setup mock responses
        mock_result1 = Mock()
        mock_result1.success = True
        mock_result1.messages = [Mock()] * 5  # 5 messages
        mock_result1.persons = [Mock()] * 2   # 2 persons
        
        mock_result2 = Mock()
        mock_result2.success = True
        mock_result2.messages = [Mock()] * 3  # 3 messages
        mock_result2.persons = [Mock()] * 1   # 1 person
        
        self.mock_use_case.execute.side_effect = [mock_result1, mock_result2]
        
        results = self.repository.parse_html_files_batch(test_files)
        
        assert len(results) == 2
        assert all(r.success for r in results)
        assert results[0].message_count == 5
        assert results[1].message_count == 3
        
        # Verify use case called twice
        assert self.mock_use_case.execute.call_count == 2
    
    def test_handles_partial_batch_failures(self):
        """Test handling of partial failures in batch processing."""
        test_files = [Path("good.html"), Path("bad.html")]
        
        # First file succeeds, second fails
        mock_result = Mock()
        mock_result.success = True
        mock_result.messages = [Mock()]
        mock_result.persons = [Mock()]
        
        self.mock_use_case.execute.side_effect = [
            mock_result,
            Exception("File corrupted")
        ]
        
        results = self.repository.parse_html_files_batch(test_files)
        
        assert len(results) == 2
        assert results[0].success is True
        assert results[1].success is False
        assert "File corrupted" in results[1].error_message
    
    def test_aggregates_parsing_results(self):
        """Test aggregation of multiple parsing results."""
        # Create mock parsing results
        result1 = Mock()
        result1.success = True
        result1.message_count = 10  # Set as integer, not Mock
        result1.person_count = 3
        result1.messages = [Mock()] * 10
        result1.persons = [Mock()] * 3
        result1.file_path = Path("file1.html")
        
        result2 = Mock()
        result2.success = True
        result2.message_count = 5  # Set as integer, not Mock
        result2.person_count = 2
        result2.messages = [Mock()] * 5
        result2.persons = [Mock()] * 2
        result2.file_path = Path("file2.html")
        
        parsing_results = [result1, result2]
        
        aggregation = self.repository.aggregate_parsing_results(parsing_results)
        
        assert aggregation.success is True
        assert aggregation.total_messages == 15  # 10 + 5
        assert aggregation.total_participants == 5  # 3 + 2 (no deduplication)
        assert aggregation.files_processed == 2
        assert aggregation.files_failed == 0
    
    def test_aggregates_with_failures(self):
        """Test aggregation including failed parsing results."""
        success_result = Mock()
        success_result.success = True
        success_result.message_count = 8  # Set as integer, not Mock
        success_result.person_count = 2
        success_result.messages = [Mock()] * 8
        success_result.persons = [Mock()] * 2
        
        failure_result = Mock()
        failure_result.success = False
        failure_result.message_count = 0
        failure_result.person_count = 0
        failure_result.messages = []
        failure_result.persons = []
        
        parsing_results = [success_result, failure_result]
        
        aggregation = self.repository.aggregate_parsing_results(parsing_results)
        
        assert aggregation.success is True  # Partial success
        assert aggregation.total_messages == 8
        assert aggregation.total_participants == 2
        assert aggregation.files_processed == 1
        assert aggregation.files_failed == 1
    
    def test_handles_empty_aggregation(self):
        """Test aggregation with no successful results."""
        failure_result = Mock()
        failure_result.success = False
        failure_result.messages = []
        failure_result.persons = []
        
        parsing_results = [failure_result]
        
        aggregation = self.repository.aggregate_parsing_results(parsing_results)
        
        assert aggregation.success is False
        assert aggregation.total_messages == 0
        assert aggregation.total_participants == 0
        assert aggregation.files_processed == 0
        assert aggregation.files_failed == 1
    
    def test_extracts_all_messages_from_results(self):
        """Test extraction of all messages from parsing results."""
        # Create mock messages
        mock_messages_1 = [Mock(content="Message 1"), Mock(content="Message 2")]
        mock_messages_2 = [Mock(content="Message 3")]
        
        result1 = Mock()
        result1.success = True
        result1.messages = mock_messages_1
        
        result2 = Mock()
        result2.success = True
        result2.messages = mock_messages_2
        
        all_messages = self.repository.extract_all_messages([result1, result2])
        
        assert len(all_messages) == 3
        assert all_messages[0].content == "Message 1"
        assert all_messages[2].content == "Message 3"
    
    def test_extracts_all_persons_from_results(self):
        """Test extraction of all persons from parsing results."""
        # Create mock persons with proper name attributes
        mock_person_1 = Mock()
        mock_person_1.name = "Person 1"
        mock_person_2 = Mock()
        mock_person_2.name = "Person 2"
        mock_person_3 = Mock()
        mock_person_3.name = "Person 3"
        
        mock_persons_1 = [mock_person_1, mock_person_2]
        mock_persons_2 = [mock_person_3]
        
        result1 = Mock()
        result1.success = True
        result1.persons = mock_persons_1
        
        result2 = Mock()
        result2.success = True
        result2.persons = mock_persons_2
        
        all_persons = self.repository.extract_all_persons([result1, result2])
        
        assert len(all_persons) == 3
        assert all_persons[0].name == "Person 1"
        assert all_persons[2].name == "Person 3"
    
    def test_validates_html_file_paths(self):
        """Test validation of HTML file paths."""
        valid_path = Path("test.html")
        invalid_path = Path("test.txt")
        
        assert self.repository.validate_html_file(valid_path) is True
        assert self.repository.validate_html_file(invalid_path) is False
    
    def test_handles_concurrent_file_processing(self):
        """Test handling of concurrent file processing operations."""
        test_files = [Path("file1.html"), Path("file2.html")]
        
        # Setup concurrent responses
        mock_result = Mock()
        mock_result.success = True
        mock_result.messages = [Mock()]
        mock_result.persons = [Mock()]
        
        self.mock_use_case.execute.return_value = mock_result
        
        # Process files concurrently (simulated)
        result1 = self.repository.parse_html_file(test_files[0])
        result2 = self.repository.parse_html_file(test_files[1])
        
        assert result1.success is True
        assert result2.success is True
        
        # Verify both files were processed
        assert self.mock_use_case.execute.call_count == 2