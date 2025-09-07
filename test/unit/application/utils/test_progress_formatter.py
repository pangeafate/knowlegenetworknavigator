"""
Test suite for ProgressFormatter module.

Tests display formatting utilities including progress bars, statistics formatting,
duration formatting, and item count formatting.
Following TDD approach with comprehensive coverage.
"""
import pytest
from unittest.mock import Mock
from typing import Dict, List

from src.application.utils.progress_formatter import (
    ProgressFormatter,
    StatisticsFormatter
)


class TestProgressFormatter:
    """Test suite for ProgressFormatter class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.formatter = ProgressFormatter()
    
    def test_format_progress_bar_half_complete(self):
        """Test progress bar formatting at 50% completion."""
        progress_bar = self.formatter.format_progress_bar(
            percentage=50.0, 
            width=20
        )
        
        expected_filled = int(20 * 0.5)  # 50% of 20 = 10
        expected_empty = 20 - expected_filled  # 10
        
        assert "█" * expected_filled in progress_bar
        assert "░" * expected_empty in progress_bar
        assert "50.0%" in progress_bar
        assert progress_bar.startswith("[")
        assert "]" in progress_bar
    
    def test_format_progress_bar_zero_percent(self):
        """Test progress bar formatting at 0% completion."""
        progress_bar = self.formatter.format_progress_bar(
            percentage=0.0, 
            width=10
        )
        
        assert "░" * 10 in progress_bar  # All empty
        assert "█" not in progress_bar  # No filled
        assert "0.0%" in progress_bar
    
    def test_format_progress_bar_complete(self):
        """Test progress bar formatting at 100% completion."""
        progress_bar = self.formatter.format_progress_bar(
            percentage=100.0, 
            width=15
        )
        
        assert "█" * 15 in progress_bar  # All filled
        assert "░" not in progress_bar  # No empty
        assert "100.0%" in progress_bar
    
    def test_format_progress_bar_fractional_percentage(self):
        """Test progress bar formatting with fractional percentage."""
        progress_bar = self.formatter.format_progress_bar(
            percentage=33.7, 
            width=20
        )
        
        expected_filled = int(20 * 0.337)  # 6 characters
        assert "█" * expected_filled in progress_bar
        assert "33.7%" in progress_bar
    
    def test_format_progress_bar_custom_width(self):
        """Test progress bar formatting with custom width."""
        progress_bar = self.formatter.format_progress_bar(
            percentage=25.0, 
            width=40
        )
        
        expected_filled = int(40 * 0.25)  # 10 characters
        expected_empty = 40 - expected_filled  # 30 characters
        
        assert "█" * expected_filled in progress_bar
        assert "░" * expected_empty in progress_bar
    
    def test_format_statistics_successful_migration(self):
        """Test statistics formatting for successful migration."""
        mock_stats = Mock()
        mock_stats.total_messages = 100
        mock_stats.total_persons = 25
        mock_stats.total_threads = 10
        mock_stats.processing_time_seconds = 120.5
        mock_stats.success = True
        
        formatted = self.formatter.format_statistics(mock_stats)
        
        assert "Migration completed successfully" in formatted
        assert "100 messages" in formatted
        assert "25 persons" in formatted
        assert "10 threads" in formatted
        assert "2m 0.5s" in formatted  # Duration formatting
    
    def test_format_statistics_failed_migration(self):
        """Test statistics formatting for failed migration."""
        # Create a simple object instead of Mock to avoid attribute issues
        class MockStats:
            def __init__(self):
                self.total_messages = 50
                self.processing_time_seconds = 45.2
                self.success = False
                self.errors = ["Database connection failed", "Invalid data format", "Timeout"]
        
        mock_stats = MockStats()
        formatted = self.formatter.format_statistics(mock_stats)
        
        assert "Migration completed with errors" in formatted
        assert "45.2s" in formatted
        assert "3 errors" in formatted
        assert "Database connection failed" in formatted
        assert "Invalid data format" in formatted
        assert "Timeout" in formatted
    
    def test_format_statistics_no_items(self):
        """Test statistics formatting with no processed items."""
        class MockStats:
            def __init__(self):
                self.processing_time_seconds = 30.0
                self.success = True
                # No item attributes set
        
        mock_stats = MockStats()
        formatted = self.formatter.format_statistics(mock_stats)
        
        assert "Migration completed successfully" in formatted
        assert "no items" in formatted
        assert "30.0s" in formatted
    
    def test_format_statistics_truncated_errors(self):
        """Test statistics formatting with many errors (truncation)."""
        class MockStats:
            def __init__(self):
                self.processing_time_seconds = 60.0
                self.success = False
                self.errors = [
                    "Error 1", "Error 2", "Error 3", "Error 4", "Error 5", "Error 6"
                ]
        
        mock_stats = MockStats()
        formatted = self.formatter.format_statistics(mock_stats)
        
        assert "6 errors" in formatted
        assert "Error 1" in formatted
        assert "Error 2" in formatted
        assert "Error 3" in formatted
        assert "... and 3 more errors" in formatted
    
    def test_format_duration_seconds_only(self):
        """Test duration formatting for seconds only."""
        duration = self.formatter.format_duration(45.3)
        
        assert duration == "45.3s"
    
    def test_format_duration_minutes_and_seconds(self):
        """Test duration formatting for minutes and seconds."""
        duration = self.formatter.format_duration(125.7)  # 2m 5.7s
        
        assert duration == "2m 5.7s"
    
    def test_format_duration_hours_minutes_seconds(self):
        """Test duration formatting for hours, minutes, and seconds."""
        duration = self.formatter.format_duration(3665.0)  # 1h 1m 5s
        
        assert duration == "1h 1m 5.0s"
    
    def test_format_duration_exact_minute(self):
        """Test duration formatting for exact minute."""
        duration = self.formatter.format_duration(120.0)  # Exactly 2 minutes
        
        assert duration == "2m 0.0s"
    
    def test_format_duration_exact_hour(self):
        """Test duration formatting for exact hour."""
        duration = self.formatter.format_duration(3600.0)  # Exactly 1 hour
        
        assert duration == "1h 0m 0.0s"
    
    def test_format_item_counts_multiple_types(self):
        """Test item count formatting with multiple types."""
        counts = {
            "messages": 1500,
            "persons": 250,
            "threads": 75,
            "relationships": 3000
        }
        
        formatted = self.formatter.format_item_counts(counts)
        
        assert "1,500 messages" in formatted
        assert "250 persons" in formatted
        assert "75 threads" in formatted
        assert "3,000 relationships" in formatted
    
    def test_format_item_counts_single_type(self):
        """Test item count formatting with single type."""
        counts = {"messages": 42}
        
        formatted = self.formatter.format_item_counts(counts)
        
        assert formatted == "42 messages"
    
    def test_format_item_counts_large_numbers(self):
        """Test item count formatting with large numbers."""
        counts = {"records": 1234567}
        
        formatted = self.formatter.format_item_counts(counts)
        
        assert "1,234,567 records" in formatted
    
    def test_format_item_counts_empty_dict(self):
        """Test item count formatting with empty dictionary."""
        counts = {}
        
        formatted = self.formatter.format_item_counts(counts)
        
        assert formatted == ""


class TestStatisticsFormatter:
    """Test suite for StatisticsFormatter class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.stats_formatter = StatisticsFormatter()
    
    def test_format_success_summary_perfect_success(self):
        """Test success summary with 100% success rate."""
        summary = self.stats_formatter.format_success_summary(
            success_count=100,
            total_count=100,
            operation_name="data import"
        )
        
        assert "100/100" in summary
        assert "100.0%" in summary
        assert "data import" in summary
        assert "successful" in summary
    
    def test_format_success_summary_partial_success(self):
        """Test success summary with partial success rate."""
        summary = self.stats_formatter.format_success_summary(
            success_count=85,
            total_count=100,
            operation_name="record validation"
        )
        
        assert "85/100" in summary
        assert "85.0%" in summary
        assert "record validation" in summary
        assert "successful" in summary
    
    def test_format_success_summary_zero_total(self):
        """Test success summary with zero total (edge case)."""
        summary = self.stats_formatter.format_success_summary(
            success_count=0,
            total_count=0,
            operation_name="empty operation"
        )
        
        assert "0/0" in summary
        assert "0%" in summary  # Should handle division by zero
        assert "empty operation" in summary
    
    def test_format_error_summary_no_errors(self):
        """Test error summary with no errors."""
        summary = self.stats_formatter.format_error_summary(errors=[])
        
        assert summary == "No errors"
    
    def test_format_error_summary_few_errors(self):
        """Test error summary with few errors (under limit)."""
        errors = ["Connection timeout", "Invalid data", "Permission denied"]
        
        summary = self.stats_formatter.format_error_summary(errors, max_errors=5)
        
        assert "3 errors occurred" in summary
        assert "Connection timeout" in summary
        assert "Invalid data" in summary
        assert "Permission denied" in summary
        assert "... and" not in summary  # No truncation
    
    def test_format_error_summary_many_errors(self):
        """Test error summary with many errors (truncation needed)."""
        errors = [f"Error {i}" for i in range(1, 11)]  # 10 errors
        
        summary = self.stats_formatter.format_error_summary(errors, max_errors=3)
        
        assert "10 errors occurred" in summary
        assert "Error 1" in summary
        assert "Error 2" in summary
        assert "Error 3" in summary
        assert "... and 7 more" in summary
    
    def test_format_error_summary_exact_limit(self):
        """Test error summary with exactly max_errors count."""
        errors = ["Error A", "Error B", "Error C"]
        
        summary = self.stats_formatter.format_error_summary(errors, max_errors=3)
        
        assert "3 errors occurred" in summary
        assert "Error A" in summary
        assert "Error B" in summary
        assert "Error C" in summary
        assert "... and" not in summary  # No truncation needed
    
    def test_truncate_error_message_short_message(self):
        """Test error message truncation with short message."""
        error = "Short error"
        
        truncated = self.stats_formatter.truncate_error_message(error, max_length=50)
        
        assert truncated == "Short error"
    
    def test_truncate_error_message_exact_length(self):
        """Test error message truncation with exact max length."""
        error = "A" * 50
        
        truncated = self.stats_formatter.truncate_error_message(error, max_length=50)
        
        assert truncated == "A" * 50
    
    def test_truncate_error_message_long_message(self):
        """Test error message truncation with long message."""
        error = "A" * 200  # Very long error message
        
        truncated = self.stats_formatter.truncate_error_message(error, max_length=50)
        
        assert len(truncated) <= 53  # 50 + "..."
        assert truncated.endswith("...")
        assert truncated.startswith("A" * 47)  # 50 - 3 for "..."