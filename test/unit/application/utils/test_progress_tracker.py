"""
Test suite for ProgressTracker module.

Tests progress state management, tracking logic, and core calculations.
Following TDD approach with comprehensive coverage for progress tracking functionality.
"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import patch

from src.application.utils.progress_tracker import (
    ProgressTracker,
    ProgressSnapshot
)


class TestProgressSnapshot:
    """Test suite for ProgressSnapshot dataclass."""
    
    def test_progress_snapshot_creation(self):
        """Test ProgressSnapshot dataclass creation with all fields."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        current_time = datetime(2023, 1, 1, 12, 1, 0)
        
        snapshot = ProgressSnapshot(
            percentage=25.0,
            current_count=25,
            total_count=100,
            start_time=start_time,
            current_time=current_time,
            processing_rate=0.42,
            estimated_remaining=timedelta(minutes=3)
        )
        
        assert snapshot.percentage == 25.0
        assert snapshot.current_count == 25
        assert snapshot.total_count == 100
        assert snapshot.start_time == start_time
        assert snapshot.current_time == current_time
        assert snapshot.processing_rate == 0.42
        assert snapshot.estimated_remaining == timedelta(minutes=3)
    
    def test_progress_snapshot_optional_fields(self):
        """Test ProgressSnapshot with optional fields as None."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        current_time = datetime(2023, 1, 1, 12, 1, 0)
        
        snapshot = ProgressSnapshot(
            percentage=50.0,
            current_count=50,
            total_count=100,
            start_time=start_time,
            current_time=current_time
        )
        
        assert snapshot.processing_rate is None
        assert snapshot.estimated_remaining is None


class TestProgressTracker:
    """Test suite for ProgressTracker class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.tracker = ProgressTracker()
    
    def test_initialization_state(self):
        """Test ProgressTracker initializes with correct default state."""
        assert self.tracker.get_current_count() == 0
        assert self.tracker.get_total_count() == 0
        assert self.tracker.get_percentage() == 100.0  # Complete by definition when total=0
        assert self.tracker.start_time is None
        assert self.tracker.progress_callback is None
    
    def test_update_progress_basic(self):
        """Test basic progress update functionality."""
        self.tracker.update_progress(current=30, total=100)
        
        assert self.tracker.get_current_count() == 30
        assert self.tracker.get_total_count() == 100
        assert self.tracker.get_percentage() == 30.0
    
    def test_update_progress_zero_total(self):
        """Test progress update with zero total (edge case)."""
        self.tracker.update_progress(current=0, total=0)
        
        assert self.tracker.get_current_count() == 0
        assert self.tracker.get_total_count() == 0
        assert self.tracker.get_percentage() == 100.0  # Complete by definition
    
    def test_update_progress_with_callback(self):
        """Test progress update triggers callback when stage is provided."""
        callback_calls = []
        
        def mock_callback(stage, current, total):
            callback_calls.append((stage, current, total))
        
        self.tracker.set_progress_callback(mock_callback)
        self.tracker.update_progress(current=25, total=100, stage="importing")
        
        assert len(callback_calls) == 1
        assert callback_calls[0] == ("importing", 25, 100)
    
    def test_update_progress_without_stage_no_callback(self):
        """Test progress update without stage doesn't trigger callback."""
        callback_calls = []
        
        def mock_callback(stage, current, total):
            callback_calls.append((stage, current, total))
        
        self.tracker.set_progress_callback(mock_callback)
        self.tracker.update_progress(current=25, total=100)  # No stage
        
        assert len(callback_calls) == 0
    
    def test_start_tracking(self):
        """Test starting progress tracking with timestamp."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        
        self.tracker.start_tracking(start_time)
        
        assert self.tracker.start_time == start_time
    
    def test_get_processing_rate_no_tracking(self):
        """Test processing rate calculation when tracking not started."""
        self.tracker.update_progress(current=50, total=100)
        
        rate = self.tracker.get_processing_rate()
        
        assert rate == 0.0
    
    def test_get_processing_rate_no_progress(self):
        """Test processing rate calculation with no progress made."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        
        self.tracker.start_tracking(start_time)
        self.tracker.update_progress(current=0, total=100)
        
        rate = self.tracker.get_processing_rate()
        
        assert rate == 0.0
    
    def test_get_processing_rate_calculation(self):
        """Test processing rate calculation with progress."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        current_time = datetime(2023, 1, 1, 12, 1, 0)  # 1 minute later
        
        with patch.object(self.tracker, '_get_current_time', return_value=current_time):
            self.tracker.start_tracking(start_time)
            self.tracker.update_progress(current=60, total=100)
            
            rate = self.tracker.get_processing_rate()
            
            assert rate == 1.0  # 60 items in 60 seconds = 1 item/second
    
    def test_estimate_time_remaining_no_tracking(self):
        """Test time remaining estimation when tracking not started."""
        self.tracker.update_progress(current=50, total=100)
        
        remaining = self.tracker.estimate_time_remaining()
        
        assert remaining == timedelta(0)
    
    def test_estimate_time_remaining_no_progress(self):
        """Test time remaining estimation with no progress made."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        
        self.tracker.start_tracking(start_time)
        self.tracker.update_progress(current=0, total=100)
        
        remaining = self.tracker.estimate_time_remaining()
        
        assert remaining == timedelta(0)
    
    def test_estimate_time_remaining_calculation(self):
        """Test time remaining estimation with progress."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        current_time = datetime(2023, 1, 1, 12, 1, 0)  # 1 minute later
        
        with patch.object(self.tracker, '_get_current_time', return_value=current_time):
            self.tracker.start_tracking(start_time)
            self.tracker.update_progress(current=25, total=100)  # 25% complete
            
            remaining = self.tracker.estimate_time_remaining()
            
            # 25% took 1 minute, so 75% should take 3 minutes
            assert remaining == timedelta(minutes=3)
    
    def test_create_snapshot_no_tracking(self):
        """Test snapshot creation without tracking started."""
        self.tracker.update_progress(current=40, total=100)
        
        snapshot = self.tracker.create_snapshot()
        
        assert isinstance(snapshot, ProgressSnapshot)
        assert snapshot.percentage == 40.0
        assert snapshot.current_count == 40
        assert snapshot.total_count == 100
        assert snapshot.processing_rate is None
        assert snapshot.estimated_remaining is None
    
    def test_create_snapshot_with_tracking(self):
        """Test snapshot creation with active tracking."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        current_time = datetime(2023, 1, 1, 12, 1, 0)
        
        with patch.object(self.tracker, '_get_current_time', return_value=current_time):
            self.tracker.start_tracking(start_time)
            self.tracker.update_progress(current=30, total=100)
            
            snapshot = self.tracker.create_snapshot()
            
            assert isinstance(snapshot, ProgressSnapshot)
            assert snapshot.percentage == 30.0
            assert snapshot.current_count == 30
            assert snapshot.total_count == 100
            assert snapshot.start_time == start_time
            assert snapshot.current_time == current_time
            assert snapshot.processing_rate is not None
            assert snapshot.estimated_remaining is not None
    
    def test_set_progress_callback(self):
        """Test setting progress callback function."""
        def dummy_callback(stage, current, total):
            pass
        
        self.tracker.set_progress_callback(dummy_callback)
        
        assert self.tracker.progress_callback == dummy_callback