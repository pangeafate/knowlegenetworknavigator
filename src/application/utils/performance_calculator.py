"""
Performance calculation module for migration operations.

Handles performance metrics, throughput analysis, and rate calculations.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


@dataclass
class ThroughputMetrics:
    """Throughput metrics for performance analysis."""
    total_time_seconds: float
    items_per_second: float
    items_per_minute: float
    average_time_per_item: float


class PerformanceCalculator:
    """Performance calculation component for migration operations."""
    
    def calculate_throughput_metrics(
        self,
        start_time: datetime,
        end_time: datetime,
        total_items: int
    ) -> ThroughputMetrics:
        """
        Calculate throughput metrics for performance analysis.
        
        Args:
            start_time: Processing start time
            end_time: Processing end time
            total_items: Total items processed
            
        Returns:
            ThroughputMetrics with performance data
        """
        total_seconds = (end_time - start_time).total_seconds()
        
        if total_seconds == 0:
            return ThroughputMetrics(
                total_time_seconds=0.0,
                items_per_second=0.0,
                items_per_minute=0.0,
                average_time_per_item=0.0
            )
        
        items_per_second = total_items / total_seconds
        items_per_minute = items_per_second * 60
        average_time_per_item = total_seconds / total_items if total_items > 0 else 0.0
        
        return ThroughputMetrics(
            total_time_seconds=total_seconds,
            items_per_second=items_per_second,
            items_per_minute=items_per_minute,
            average_time_per_item=average_time_per_item
        )
    
    def calculate_processing_rate(
        self,
        start_time: datetime,
        current_time: datetime,
        current_items: int
    ) -> float:
        """Calculate current processing rate in items per second."""
        if current_items == 0:
            return 0.0
        
        elapsed = (current_time - start_time).total_seconds()
        if elapsed == 0:
            return 0.0
        
        return current_items / elapsed
    
    def estimate_remaining_time(
        self,
        start_time: datetime,
        current_time: datetime,
        current_items: int,
        total_items: int
    ) -> timedelta:
        """Estimate time remaining based on current progress rate."""
        if current_items == 0 or current_items >= total_items:
            return timedelta(0)
        
        elapsed = (current_time - start_time).total_seconds()
        if elapsed == 0:
            return timedelta(0)
        
        rate = current_items / elapsed
        if rate == 0:
            return timedelta(0)
        
        remaining_items = total_items - current_items
        remaining_seconds = remaining_items / rate
        
        return timedelta(seconds=remaining_seconds)
    
    def calculate_items_per_minute(self, items_per_second: float) -> float:
        """Convert items per second to items per minute."""
        return items_per_second * 60.0
    
    def calculate_average_time_per_item(
        self,
        total_seconds: float,
        total_items: int
    ) -> float:
        """Calculate average time spent per item."""
        if total_items == 0:
            return 0.0
        
        return total_seconds / total_items