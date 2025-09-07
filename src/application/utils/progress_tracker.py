"""
Progress tracking module for migration operations.

Handles progress state management and core progress calculations.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional, Callable
import logging

logger = logging.getLogger(__name__)


@dataclass
class ProgressSnapshot:
    """Snapshot of progress at a specific point in time."""
    percentage: float
    current_count: int
    total_count: int
    start_time: datetime
    current_time: datetime
    processing_rate: Optional[float] = None
    estimated_remaining: Optional[timedelta] = None


class ProgressTracker:
    """Progress tracking component for migration operations."""
    
    def __init__(self):
        """Initialize progress tracker with default state."""
        self.current = 0
        self.total = 0
        self.start_time = None
        self.progress_callback = None
    
    def update_progress(self, current: int, total: int, stage: Optional[str] = None) -> None:
        """Update current progress tracking."""
        self.current = current
        self.total = total
        
        if self.progress_callback and stage:
            self.progress_callback(stage, current, total)
    
    def get_percentage(self) -> float:
        """Get current progress percentage (0.0 to 100.0)."""
        if self.total == 0:
            return 100.0
        return (self.current / self.total) * 100.0
    
    def get_current_count(self) -> int:
        """Get current completed count."""
        return self.current
    
    def get_total_count(self) -> int:
        """Get total items count."""
        return self.total
    
    def start_tracking(self, start_time: datetime) -> None:
        """Start progress tracking with timestamp."""
        self.start_time = start_time
    
    def get_processing_rate(self) -> float:
        """Get current processing rate in items per second."""
        if not self.start_time or self.current == 0:
            return 0.0
        
        elapsed = (self._get_current_time() - self.start_time).total_seconds()
        if elapsed == 0:
            return 0.0
        
        return self.current / elapsed
    
    def estimate_time_remaining(self) -> timedelta:
        """Estimate time remaining based on current rate."""
        if not self.start_time or self.current == 0:
            return timedelta(0)
        
        elapsed = (self._get_current_time() - self.start_time).total_seconds()
        if elapsed == 0:
            return timedelta(0)
        
        rate = self.current / elapsed
        if rate == 0:
            return timedelta(0)
        
        remaining_items = self.total - self.current
        remaining_seconds = remaining_items / rate
        
        return timedelta(seconds=remaining_seconds)
    
    def create_snapshot(self) -> ProgressSnapshot:
        """Create progress snapshot at current time."""
        current_time = self._get_current_time()
        
        snapshot = ProgressSnapshot(
            percentage=self.get_percentage(),
            current_count=self.current,
            total_count=self.total,
            start_time=self.start_time or current_time,
            current_time=current_time
        )
        
        if self.start_time:
            snapshot.processing_rate = self.get_processing_rate()
            snapshot.estimated_remaining = self.estimate_time_remaining()
        
        return snapshot
    
    def set_progress_callback(self, callback: Callable[[str, int, int], None]) -> None:
        """Set callback function for progress updates."""
        self.progress_callback = callback
    
    def _get_current_time(self) -> datetime:
        """Get current time - separated for easier testing."""
        return datetime.now()