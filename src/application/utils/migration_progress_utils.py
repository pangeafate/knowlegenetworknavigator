"""
Migration progress utilities component.

Handles progress tracking, statistics formatting, and display helpers.
This module now delegates to focused sub-modules while maintaining backward compatibility.
"""
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Callable, Any
import logging

# Import from focused modules
from .progress_tracker import ProgressTracker, ProgressSnapshot
from .progress_formatter import ProgressFormatter, StatisticsFormatter
from .performance_calculator import PerformanceCalculator, ThroughputMetrics
from .stage_manager import StageManager

logger = logging.getLogger(__name__)

# Re-export dataclasses for backward compatibility
__all__ = [
    'MigrationProgressUtils',
    'ProgressSnapshot', 
    'ThroughputMetrics',
    'StatisticsFormatter'
]


class MigrationProgressUtils:
    """
    Utilities component for migration progress tracking.
    
    This class delegates to focused modules while maintaining 
    backward compatibility with the original interface.
    """
    
    def __init__(self):
        """Initialize progress tracking utilities with focused components."""
        self._tracker = ProgressTracker()
        self._formatter = ProgressFormatter()
        self._calculator = PerformanceCalculator()
        self._stage_mgr = StageManager()
        
        # Backward compatibility - sync properties with tracker state
        self._sync_properties()
    
    def _sync_properties(self):
        """Sync backward compatibility properties with internal state."""
        self.current = self._tracker.current
        self.total = self._tracker.total
        self.start_time = self._tracker.start_time
        self.stages = self._stage_mgr.stages
        self.current_stage = self._stage_mgr.current_stage
        self.progress_callback = self._tracker.progress_callback
    
    # Progress tracking methods - delegate to ProgressTracker
    def update_progress(self, current: int, total: int, stage: Optional[str] = None) -> None:
        """Update current progress tracking."""
        self._tracker.update_progress(current, total, stage)
        self._sync_properties()
    
    def get_percentage(self) -> float:
        """Get current progress percentage."""
        return self._tracker.get_percentage()
    
    def get_current_count(self) -> int:
        """Get current completed count."""
        return self._tracker.get_current_count()
    
    def get_total_count(self) -> int:
        """Get total items count."""
        return self._tracker.get_total_count()
    
    def start_tracking(self, start_time: datetime) -> None:
        """Start progress tracking with timestamp."""
        self._tracker.start_tracking(start_time)
        self._sync_properties()
    
    def get_processing_rate(self) -> float:
        """Get current processing rate in items per second."""
        return self._tracker.get_processing_rate()
    
    def estimate_time_remaining(self) -> timedelta:
        """Estimate time remaining based on current rate."""
        return self._tracker.estimate_time_remaining()
    
    def create_snapshot(self) -> ProgressSnapshot:
        """Create progress snapshot at current time."""
        return self._tracker.create_snapshot()
    
    def set_progress_callback(self, callback: Callable[[str, int, int], None]) -> None:
        """Set callback function for progress updates."""
        self._tracker.set_progress_callback(callback)
        self._sync_properties()
    
    # Formatting methods - delegate to ProgressFormatter
    def format_progress_bar(self, width: int = 20) -> str:
        """Format progress bar for display."""
        return self._formatter.format_progress_bar(self.get_percentage(), width)
    
    def format_statistics(self, stats: Any) -> str:
        """Format migration statistics for display."""
        return self._formatter.format_statistics(stats)
    
    def format_duration(self, seconds: float) -> str:
        """Format time duration for display."""
        return self._formatter.format_duration(seconds)
    
    def format_item_counts(self, counts: Dict[str, int]) -> str:
        """Format item counts with proper labels."""
        return self._formatter.format_item_counts(counts)
    
    # Stage management methods - delegate to StageManager
    def initialize_stages(self, stages: List[str]) -> None:
        """Initialize multi-stage progress tracking."""
        self._stage_mgr.initialize_stages(stages)
        self._sync_properties()
    
    def complete_stage(self, stage_name: str) -> None:
        """Mark stage as completed."""
        self._stage_mgr.complete_stage(stage_name)
        self._sync_properties()
    
    def start_stage(self, stage_name: str) -> None:
        """Mark stage as started."""
        self._stage_mgr.start_stage(stage_name)
        self._sync_properties()
    
    def update_stage_progress(self, stage_name: str, current: int, total: int) -> None:
        """Update progress for specific stage."""
        self._stage_mgr.update_stage_progress(stage_name, current, total)
        self._sync_properties()
    
    def get_stage_percentage(self) -> float:
        """Get percentage of completed stages."""
        return self._stage_mgr.get_stage_percentage()
    
    def get_overall_percentage(self) -> float:
        """Get overall progress percentage across all stages."""
        return self._stage_mgr.get_overall_percentage()
    
    # Performance calculation methods - delegate to PerformanceCalculator
    def calculate_throughput_metrics(
        self,
        start_time: datetime,
        end_time: datetime,
        total_items: int
    ) -> ThroughputMetrics:
        """Calculate throughput metrics for performance analysis."""
        return self._calculator.calculate_throughput_metrics(start_time, end_time, total_items)