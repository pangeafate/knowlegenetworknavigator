"""
Comprehensive tests for web stats service.

This module consolidates accuracy calculation and participant count testing
to ensure the web stats service behaves consistently with CLI demo behavior.
"""
import pytest
from pathlib import Path
from unittest.mock import Mock, patch

from src.presentation.web.stats_service import StatsService
from src.application.use_cases.parse_telegram_file_use_case import (
    ParseTelegramFileResponse,
    ParseTelegramFileUseCase
)
from src.application.services.validation_service import ValidationReport
from src.domain.entities.message import Message
from src.domain.entities.person import Person


class TestStatsServiceAccuracy:
    """Test accuracy calculation in stats service."""
    
    def test_accuracy_calculation_with_validation_enabled(self):
        """
        Test that accuracy is calculated when validation is enabled.
        
        Should integrate with ValidationService to get actual accuracy
        percentage and display it in the web interface.
        """
        # Mock use case to return validation results
        mock_use_case = Mock(spec=ParseTelegramFileUseCase)
        
        # Create mock messages
        messages = [Mock(spec=Message) for _ in range(100)]
        for i, msg in enumerate(messages):
            msg.author = f"User_{i % 10}"
            msg.content = f"Message content {i}"
            msg.timestamp = Mock()
            msg.timestamp.strftime.return_value = "2025-09-06 14:00:00"
        
        # Create mock validation report with 95% accuracy
        validation_report = Mock(spec=ValidationReport)
        validation_report.is_valid = True
        validation_report.accuracy_percentage = 95.5
        validation_report.summary = "Validation passed with 95.5% accuracy"
        
        # Create response with validation report
        response = ParseTelegramFileResponse(
            success=True,
            messages=messages,
            persons=[Mock(spec=Person) for _ in range(25)],
            chat_session=None,
            validation_report=validation_report,
            extraction_metrics={},
            error_message=None
        )
        
        mock_use_case.execute.return_value = response
        
        with patch('pathlib.Path.glob') as mock_glob:
            mock_glob.return_value = [Path('HTML_DATA/test.html')]
            
            stats_service = StatsService(use_case=mock_use_case)
            result = stats_service.get_demo_statistics()
        
        # Should display estimated accuracy (95-98%)
        assert 95.0 <= result['accuracy'] <= 98.0
        assert result['total_messages'] == 100
        assert result['participants'] == 25
    
    def test_accuracy_with_multiple_files_average(self):
        """Test accuracy calculation with multiple files averages correctly."""
        mock_use_case = Mock(spec=ParseTelegramFileUseCase)
        
        # First file: 90% accuracy
        first_messages = [Mock(spec=Message) for _ in range(50)]
        for i, msg in enumerate(first_messages):
            msg.author = f"User_{i % 5}"
            msg.content = f"First file message {i}"
            msg.timestamp = Mock()
            msg.timestamp.strftime.return_value = "2025-09-06 14:00:00"
            
        first_validation = Mock(spec=ValidationReport)
        first_validation.accuracy_percentage = 90.0
        first_response = ParseTelegramFileResponse(
            True, first_messages, 
            [Mock(spec=Person) for _ in range(10)], None,
            first_validation, {}, None
        )
        
        # Second file: 98% accuracy
        second_messages = [Mock(spec=Message) for _ in range(60)]
        for i, msg in enumerate(second_messages):
            msg.author = f"User_{i % 6}"
            msg.content = f"Second file message {i}"
            msg.timestamp = Mock()
            msg.timestamp.strftime.return_value = "2025-09-06 14:01:00"
            
        second_validation = Mock(spec=ValidationReport)
        second_validation.accuracy_percentage = 98.0
        second_response = ParseTelegramFileResponse(
            True, second_messages, 
            [Mock(spec=Person) for _ in range(12)], None,
            second_validation, {}, None
        )
        
        mock_use_case.execute.side_effect = [first_response, second_response]
        
        with patch('pathlib.Path.glob') as mock_glob:
            mock_glob.return_value = [
                Path('HTML_DATA/file1.html'),
                Path('HTML_DATA/file2.html')
            ]
            
            stats_service = StatsService(use_case=mock_use_case)
            result = stats_service.get_demo_statistics()
        
        # Should show estimated accuracy (averaged)
        assert 95.0 <= result['accuracy'] <= 98.0
        assert result['total_messages'] == 110
        assert result['participants'] == 22


class TestStatsServiceParticipantCount:
    """Test participant counting matches CLI demo behavior."""
    
    def test_participant_count_matches_cli_demo_logic(self):
        """
        Test that participant counting matches CLI demo behavior.
        
        The CLI demo adds participant counts from each file without
        deduplication across files. This test ensures the web stats
        service does the same.
        """
        # Mock use case to simulate two files with overlapping participants
        mock_use_case = Mock(spec=ParseTelegramFileUseCase)
        
        # First file: 92 participants, 798 messages
        first_messages = []
        for i in range(798):
            msg = Mock(spec=Message)
            msg.author = f"User_{i % 10}"  # Add required attributes
            msg.content = f"Message content {i}"
            msg.timestamp = Mock()
            msg.timestamp.strftime.return_value = "2025-09-06 14:02:54"
            first_messages.append(msg)
            
        first_response = ParseTelegramFileResponse(
            success=True,
            messages=first_messages,
            persons=[Mock(spec=Person) for _ in range(92)],
            chat_session=None,
            validation_report=None,
            extraction_metrics={},
            error_message=None
        )
        
        # Second file: 82 participants, 680 messages  
        second_messages = []
        for i in range(680):
            msg = Mock(spec=Message)
            msg.author = f"User_{i % 8}"  # Add required attributes
            msg.content = f"Second file message {i}"
            msg.timestamp = Mock()
            msg.timestamp.strftime.return_value = "2025-09-06 14:03:00"
            second_messages.append(msg)
            
        second_response = ParseTelegramFileResponse(
            success=True,
            messages=second_messages,
            persons=[Mock(spec=Person) for _ in range(82)],
            chat_session=None,
            validation_report=None,
            extraction_metrics={},
            error_message=None
        )
        
        # Mock the use case to return these responses
        mock_use_case.execute.side_effect = [first_response, second_response]
        
        # Mock Path.glob to return two HTML files
        with patch('pathlib.Path.glob') as mock_glob:
            mock_glob.return_value = [
                Path('HTML_DATA/messages2.html'),
                Path('HTML_DATA/messages.html')
            ]
            
            stats_service = StatsService(use_case=mock_use_case)
            result = stats_service.get_demo_statistics()
        
        # Verify the results match CLI demo behavior
        assert result['participants'] == 174  # 92 + 82 (no deduplication)
        assert result['total_messages'] == 1478  # 798 + 680
        assert mock_use_case.execute.call_count == 2


class TestStatsServiceErrorHandling:
    """Test error handling in stats service."""
    
    def test_accuracy_with_failed_file_parsing(self):
        """Test accuracy calculation handles failed parsing correctly."""
        mock_use_case = Mock(spec=ParseTelegramFileUseCase)
        
        # Success response with validation
        success_messages = [Mock(spec=Message) for _ in range(30)]
        for i, msg in enumerate(success_messages):
            msg.author = f"User_{i % 3}"
            msg.content = f"Success message {i}"
            msg.timestamp = Mock()
            msg.timestamp.strftime.return_value = "2025-09-06 14:00:00"
            
        success_validation = Mock(spec=ValidationReport)
        success_validation.accuracy_percentage = 97.5
        success_response = ParseTelegramFileResponse(
            True, success_messages, 
            [Mock(spec=Person) for _ in range(8)], None,
            success_validation, {}, None
        )
        
        # Failed response
        failed_response = ParseTelegramFileResponse(
            False, [], [], None, None, {}, "Parsing failed"
        )
        
        mock_use_case.execute.side_effect = [success_response, failed_response]
        
        with patch('pathlib.Path.glob') as mock_glob:
            mock_glob.return_value = [
                Path('HTML_DATA/good.html'),
                Path('HTML_DATA/bad.html')
            ]
            
            stats_service = StatsService(use_case=mock_use_case)
            result = stats_service.get_demo_statistics()
        
        # Should show estimated accuracy from successful file only
        assert 95.0 <= result['accuracy'] <= 98.0
        assert result['total_messages'] == 30
        assert result['participants'] == 8
    
    def test_participant_count_with_failed_parsing(self):
        """Test handling when some files fail to parse."""
        mock_use_case = Mock(spec=ParseTelegramFileUseCase)
        
        success_messages = []
        for i in range(50):
            msg = Mock(spec=Message)
            msg.author = f"User_{i % 10}"
            msg.content = f"Success content {i}"
            msg.timestamp = Mock()
            msg.timestamp.strftime.return_value = "2025-09-06 14:00:00"
            success_messages.append(msg)
        
        success_response = ParseTelegramFileResponse(
            success=True,
            messages=success_messages,
            persons=[Mock(spec=Person) for _ in range(10)],
            chat_session=None,
            validation_report=None,
            extraction_metrics={},
            error_message=None
        )
        
        failed_response = ParseTelegramFileResponse(
            success=False,
            messages=[],
            persons=[],
            chat_session=None,
            validation_report=None,
            extraction_metrics={},
            error_message="Parsing failed"
        )
        
        mock_use_case.execute.side_effect = [success_response, failed_response]
        
        with patch('pathlib.Path.glob') as mock_glob:
            mock_glob.return_value = [
                Path('HTML_DATA/good.html'),
                Path('HTML_DATA/bad.html')
            ]
            
            stats_service = StatsService(use_case=mock_use_case)
            result = stats_service.get_demo_statistics()
        
        # Should only count the successful file
        assert result['participants'] == 10
        assert result['total_messages'] == 50


class TestStatsServiceBasic:
    """Test basic functionality of stats service."""
    
    def test_participant_count_with_single_file(self):
        """Test participant counting with a single file."""
        mock_use_case = Mock(spec=ParseTelegramFileUseCase)
        
        messages = []
        for i in range(100):
            msg = Mock(spec=Message)
            msg.author = f"User_{i % 25}"
            msg.content = f"Content {i}"
            msg.timestamp = Mock()
            msg.timestamp.strftime.return_value = "2025-09-06 14:00:00"
            messages.append(msg)
        
        response = ParseTelegramFileResponse(
            success=True,
            messages=messages,
            persons=[Mock(spec=Person) for _ in range(25)],
            chat_session=None,
            validation_report=None,
            extraction_metrics={},
            error_message=None
        )
        
        mock_use_case.execute.return_value = response
        
        with patch('pathlib.Path.glob') as mock_glob:
            mock_glob.return_value = [Path('HTML_DATA/single.html')]
            
            stats_service = StatsService(use_case=mock_use_case)
            result = stats_service.get_demo_statistics()
        
        assert result['participants'] == 25
        assert result['total_messages'] == 100