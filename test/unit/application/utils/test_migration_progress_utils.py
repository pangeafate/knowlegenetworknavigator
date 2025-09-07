"""
Test suite for MigrationProgressUtils utility component.

Tests progress tracking, statistics formatting, and display helpers.
"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

from src.application.utils.migration_progress_utils import (
    MigrationProgressUtils,
    ProgressSnapshot,
    StatisticsFormatter
)


class TestMigrationProgressUtils:
    """Test suite for migration progress utilities."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.progress_utils = MigrationProgressUtils()
    
    def test_tracks_progress_accurately(self):
        """Test accurate progress tracking."""
        self.progress_utils.update_progress(current=50, total=100)
        
        assert self.progress_utils.get_percentage() == 50.0
        assert self.progress_utils.get_current_count() == 50
        assert self.progress_utils.get_total_count() == 100
    
    def test_tracks_progress_with_zero_total(self):
        """Test progress tracking with zero total."""
        self.progress_utils.update_progress(current=0, total=0)
        
        assert self.progress_utils.get_percentage() == 100.0  # Complete by definition
    
    def test_calculates_processing_rate(self):
        """Test processing rate calculation."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        current_time = datetime(2023, 1, 1, 12, 1, 0)  # 1 minute later
        
        with patch.object(self.progress_utils._tracker, '_get_current_time', return_value=current_time):
            self.progress_utils.start_tracking(start_time)
            self.progress_utils.update_progress(current=60, total=100)
            
            rate = self.progress_utils.get_processing_rate()
            
            assert rate == 1.0  # 60 items in 60 seconds = 1 item/second
    
    def test_estimates_time_remaining(self):
        """Test time remaining estimation."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        current_time = datetime(2023, 1, 1, 12, 1, 0)  # 1 minute later
        
        with patch.object(self.progress_utils._tracker, '_get_current_time', return_value=current_time):
            self.progress_utils.start_tracking(start_time)
            self.progress_utils.update_progress(current=25, total=100)  # 25% complete
            
            remaining = self.progress_utils.estimate_time_remaining()
            
            # 25% took 1 minute, so 75% should take 3 minutes
            assert remaining == timedelta(minutes=3)
    
    def test_creates_progress_snapshot(self):
        """Test progress snapshot creation."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        
        self.progress_utils.start_tracking(start_time)
        self.progress_utils.update_progress(current=30, total=100)
        
        snapshot = self.progress_utils.create_snapshot()
        
        assert isinstance(snapshot, ProgressSnapshot)
        assert snapshot.percentage == 30.0
        assert snapshot.current_count == 30
        assert snapshot.total_count == 100
        assert snapshot.start_time == start_time
        assert snapshot.current_time is not None
    
    def test_formats_progress_bar(self):
        """Test progress bar formatting."""
        self.progress_utils.update_progress(current=30, total=100)
        
        progress_bar = self.progress_utils.format_progress_bar(width=20)
        
        expected_filled = int(20 * 0.3)  # 30% of 20 = 6
        expected_empty = 20 - expected_filled  # 14
        
        assert "█" * expected_filled in progress_bar
        assert "░" * expected_empty in progress_bar
        assert "30.0%" in progress_bar
    
    def test_formats_statistics_correctly(self):
        """Test statistics formatting."""
        mock_stats = Mock()
        mock_stats.total_messages = 100
        mock_stats.total_persons = 25
        mock_stats.total_threads = 10
        mock_stats.processing_time_seconds = 120.5
        mock_stats.success = True
        
        formatted = self.progress_utils.format_statistics(mock_stats)
        
        assert "Migration completed successfully" in formatted
        assert "100 messages" in formatted
        assert "25 persons" in formatted
        assert "10 threads" in formatted
        assert "2m 0.5s" in formatted
    
    def test_formats_failed_statistics(self):
        """Test statistics formatting for failed migration."""
        mock_stats = Mock()
        mock_stats.total_messages = 100
        mock_stats.total_persons = 25
        mock_stats.total_threads = 10
        mock_stats.processing_time_seconds = 45.2
        mock_stats.success = False
        mock_stats.errors = ["Database connection failed", "Invalid data format"]
        
        formatted = self.progress_utils.format_statistics(mock_stats)
        
        assert "Migration completed with errors" in formatted
        assert "45.2s" in formatted
        assert "2 errors" in formatted
        assert "Database connection failed" in formatted
        assert "Invalid data format" in formatted
    
    def test_formats_time_duration(self):
        """Test time duration formatting."""
        # Test seconds
        assert self.progress_utils.format_duration(45.3) == "45.3s"
        
        # Test minutes and seconds
        assert self.progress_utils.format_duration(125.7) == "2m 5.7s"
        
        # Test hours, minutes, and seconds
        assert self.progress_utils.format_duration(3665.0) == "1h 1m 5.0s"
    
    def test_formats_item_counts_with_labels(self):
        """Test item count formatting with appropriate labels."""
        counts = {
            "messages": 1500,
            "persons": 250,
            "threads": 75,
            "relationships": 3000
        }
        
        formatted = self.progress_utils.format_item_counts(counts)
        
        assert "1,500 messages" in formatted
        assert "250 persons" in formatted
        assert "75 threads" in formatted
        assert "3,000 relationships" in formatted
    
    def test_tracks_stage_progress(self):
        """Test multi-stage progress tracking."""
        stages = ["validate", "import_persons", "import_messages", "create_relationships"]
        
        self.progress_utils.initialize_stages(stages)
        
        # Complete first stage
        self.progress_utils.complete_stage("validate")
        assert self.progress_utils.get_stage_percentage() == 25.0
        
        # Start and update second stage
        self.progress_utils.start_stage("import_persons")
        self.progress_utils.update_stage_progress("import_persons", 50, 100)
        
        # Overall should be 25% (validate) + 12.5% (50% of import_persons)
        assert self.progress_utils.get_overall_percentage() == 37.5
    
    def test_handles_callback_invocation(self):
        """Test progress callback invocation."""
        callback_calls = []
        
        def mock_callback(stage, current, total):
            callback_calls.append((stage, current, total))
        
        self.progress_utils.set_progress_callback(mock_callback)
        self.progress_utils.update_progress(current=25, total=100, stage="importing")
        
        assert len(callback_calls) == 1
        assert callback_calls[0] == ("importing", 25, 100)
    
    def test_calculates_throughput_metrics(self):
        """Test throughput metrics calculation."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        end_time = datetime(2023, 1, 1, 12, 2, 0)  # 2 minutes
        
        metrics = self.progress_utils.calculate_throughput_metrics(
            start_time=start_time,
            end_time=end_time,
            total_items=600
        )
        
        assert metrics.total_time_seconds == 120.0
        assert metrics.items_per_second == 5.0  # 600 items / 120 seconds
        assert metrics.items_per_minute == 300.0
        assert metrics.average_time_per_item == 0.2  # 120 seconds / 600 items


class TestStatisticsFormatter:
    """Test suite for statistics formatter utility."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.formatter = StatisticsFormatter()
    
    def test_formats_success_summary(self):
        """Test success summary formatting."""
        summary = self.formatter.format_success_summary(
            success_count=95,
            total_count=100,
            operation_name="data import"
        )
        
        assert "95/100" in summary
        assert "95.0%" in summary
        assert "data import" in summary
    
    def test_formats_error_summary(self):
        """Test error summary formatting."""
        errors = [
            "Connection timeout",
            "Invalid data format",
            "Constraint violation"
        ]
        
        summary = self.formatter.format_error_summary(errors, max_errors=2)
        
        assert "3 errors" in summary
        assert "Connection timeout" in summary
        assert "Invalid data format" in summary
        assert "... and 1 more" in summary
    
    def test_truncates_long_error_messages(self):
        """Test truncation of long error messages."""
        long_error = "A" * 200  # Very long error message
        
        truncated = self.formatter.truncate_error_message(long_error, max_length=50)
        
        assert len(truncated) <= 53  # 50 + "..."
        assert truncated.endswith("...")
        assert truncated.startswith("A" * 47)