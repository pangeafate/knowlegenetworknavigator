"""
Test suite for PerformanceCalculator module.

Tests performance metrics calculation, throughput analysis, and rate calculations.
Following TDD approach with comprehensive coverage for performance analysis functionality.
"""
import pytest
from datetime import datetime, timedelta

from src.application.utils.performance_calculator import (
    PerformanceCalculator,
    ThroughputMetrics
)


class TestThroughputMetrics:
    """Test suite for ThroughputMetrics dataclass."""
    
    def test_throughput_metrics_creation(self):
        """Test ThroughputMetrics dataclass creation with all fields."""
        metrics = ThroughputMetrics(
            total_time_seconds=120.0,
            items_per_second=5.0,
            items_per_minute=300.0,
            average_time_per_item=0.2
        )
        
        assert metrics.total_time_seconds == 120.0
        assert metrics.items_per_second == 5.0
        assert metrics.items_per_minute == 300.0
        assert metrics.average_time_per_item == 0.2
    
    def test_throughput_metrics_zero_values(self):
        """Test ThroughputMetrics with zero values (edge case)."""
        metrics = ThroughputMetrics(
            total_time_seconds=0.0,
            items_per_second=0.0,
            items_per_minute=0.0,
            average_time_per_item=0.0
        )
        
        assert metrics.total_time_seconds == 0.0
        assert metrics.items_per_second == 0.0
        assert metrics.items_per_minute == 0.0
        assert metrics.average_time_per_item == 0.0


class TestPerformanceCalculator:
    """Test suite for PerformanceCalculator class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.calculator = PerformanceCalculator()
    
    def test_calculate_throughput_metrics_normal_case(self):
        """Test throughput metrics calculation for normal processing."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        end_time = datetime(2023, 1, 1, 12, 2, 0)  # 2 minutes later
        total_items = 600
        
        metrics = self.calculator.calculate_throughput_metrics(
            start_time=start_time,
            end_time=end_time,
            total_items=total_items
        )
        
        assert isinstance(metrics, ThroughputMetrics)
        assert metrics.total_time_seconds == 120.0  # 2 minutes
        assert metrics.items_per_second == 5.0  # 600 items / 120 seconds
        assert metrics.items_per_minute == 300.0  # 5 items/sec * 60
        assert metrics.average_time_per_item == 0.2  # 120 seconds / 600 items
    
    def test_calculate_throughput_metrics_zero_time(self):
        """Test throughput metrics calculation with zero time elapsed."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        end_time = datetime(2023, 1, 1, 12, 0, 0)  # Same time
        total_items = 100
        
        metrics = self.calculator.calculate_throughput_metrics(
            start_time=start_time,
            end_time=end_time,
            total_items=total_items
        )
        
        assert metrics.total_time_seconds == 0.0
        assert metrics.items_per_second == 0.0
        assert metrics.items_per_minute == 0.0
        assert metrics.average_time_per_item == 0.0
    
    def test_calculate_throughput_metrics_zero_items(self):
        """Test throughput metrics calculation with zero items processed."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        end_time = datetime(2023, 1, 1, 12, 1, 0)  # 1 minute later
        total_items = 0
        
        metrics = self.calculator.calculate_throughput_metrics(
            start_time=start_time,
            end_time=end_time,
            total_items=total_items
        )
        
        assert metrics.total_time_seconds == 60.0
        assert metrics.items_per_second == 0.0  # 0 items / 60 seconds
        assert metrics.items_per_minute == 0.0
        assert metrics.average_time_per_item == 0.0  # Special case handling
    
    def test_calculate_throughput_metrics_fractional_seconds(self):
        """Test throughput metrics calculation with fractional seconds."""
        start_time = datetime(2023, 1, 1, 12, 0, 0, 0)
        end_time = datetime(2023, 1, 1, 12, 0, 0, 500000)  # 0.5 seconds later
        total_items = 10
        
        metrics = self.calculator.calculate_throughput_metrics(
            start_time=start_time,
            end_time=end_time,
            total_items=total_items
        )
        
        assert metrics.total_time_seconds == 0.5
        assert metrics.items_per_second == 20.0  # 10 items / 0.5 seconds
        assert metrics.items_per_minute == 1200.0  # 20 items/sec * 60
        assert metrics.average_time_per_item == 0.05  # 0.5 seconds / 10 items
    
    def test_calculate_throughput_metrics_large_numbers(self):
        """Test throughput metrics calculation with large numbers."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        end_time = datetime(2023, 1, 1, 13, 0, 0)  # 1 hour later
        total_items = 36000  # Many items
        
        metrics = self.calculator.calculate_throughput_metrics(
            start_time=start_time,
            end_time=end_time,
            total_items=total_items
        )
        
        assert metrics.total_time_seconds == 3600.0  # 1 hour
        assert metrics.items_per_second == 10.0  # 36000 items / 3600 seconds
        assert metrics.items_per_minute == 600.0
        assert metrics.average_time_per_item == 0.1  # 3600 seconds / 36000 items
    
    def test_calculate_processing_rate_with_progress(self):
        """Test processing rate calculation with current progress."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        current_time = datetime(2023, 1, 1, 12, 1, 30)  # 90 seconds later
        current_items = 45
        
        rate = self.calculator.calculate_processing_rate(
            start_time=start_time,
            current_time=current_time,
            current_items=current_items
        )
        
        assert rate == 0.5  # 45 items / 90 seconds = 0.5 items/second
    
    def test_calculate_processing_rate_zero_time(self):
        """Test processing rate calculation with zero elapsed time."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        current_time = datetime(2023, 1, 1, 12, 0, 0)  # Same time
        current_items = 10
        
        rate = self.calculator.calculate_processing_rate(
            start_time=start_time,
            current_time=current_time,
            current_items=current_items
        )
        
        assert rate == 0.0
    
    def test_calculate_processing_rate_zero_items(self):
        """Test processing rate calculation with zero items processed."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        current_time = datetime(2023, 1, 1, 12, 1, 0)  # 1 minute later
        current_items = 0
        
        rate = self.calculator.calculate_processing_rate(
            start_time=start_time,
            current_time=current_time,
            current_items=current_items
        )
        
        assert rate == 0.0
    
    def test_estimate_remaining_time_with_progress(self):
        """Test remaining time estimation with current progress."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        current_time = datetime(2023, 1, 1, 12, 1, 0)  # 1 minute elapsed
        current_items = 20
        total_items = 100
        
        remaining = self.calculator.estimate_remaining_time(
            start_time=start_time,
            current_time=current_time,
            current_items=current_items,
            total_items=total_items
        )
        
        # Rate: 20 items/60 seconds = 1/3 items/second
        # Remaining: 80 items / (1/3 items/second) = 240 seconds = 4 minutes
        assert remaining == timedelta(minutes=4)
    
    def test_estimate_remaining_time_zero_progress(self):
        """Test remaining time estimation with zero progress."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        current_time = datetime(2023, 1, 1, 12, 1, 0)
        current_items = 0
        total_items = 100
        
        remaining = self.calculator.estimate_remaining_time(
            start_time=start_time,
            current_time=current_time,
            current_items=current_items,
            total_items=total_items
        )
        
        assert remaining == timedelta(0)
    
    def test_estimate_remaining_time_completed(self):
        """Test remaining time estimation when work is completed."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        current_time = datetime(2023, 1, 1, 12, 1, 0)
        current_items = 100
        total_items = 100
        
        remaining = self.calculator.estimate_remaining_time(
            start_time=start_time,
            current_time=current_time,
            current_items=current_items,
            total_items=total_items
        )
        
        assert remaining == timedelta(0)
    
    def test_estimate_remaining_time_zero_elapsed(self):
        """Test remaining time estimation with zero elapsed time."""
        start_time = datetime(2023, 1, 1, 12, 0, 0)
        current_time = datetime(2023, 1, 1, 12, 0, 0)  # Same time
        current_items = 25
        total_items = 100
        
        remaining = self.calculator.estimate_remaining_time(
            start_time=start_time,
            current_time=current_time,
            current_items=current_items,
            total_items=total_items
        )
        
        assert remaining == timedelta(0)
    
    def test_calculate_items_per_minute_from_rate(self):
        """Test conversion from items per second to items per minute."""
        items_per_second = 2.5
        
        items_per_minute = self.calculator.calculate_items_per_minute(items_per_second)
        
        assert items_per_minute == 150.0  # 2.5 * 60
    
    def test_calculate_items_per_minute_zero_rate(self):
        """Test conversion with zero rate."""
        items_per_second = 0.0
        
        items_per_minute = self.calculator.calculate_items_per_minute(items_per_second)
        
        assert items_per_minute == 0.0
    
    def test_calculate_average_time_per_item(self):
        """Test average time per item calculation."""
        total_seconds = 300.0  # 5 minutes
        total_items = 150
        
        avg_time = self.calculator.calculate_average_time_per_item(
            total_seconds, 
            total_items
        )
        
        assert avg_time == 2.0  # 300 seconds / 150 items
    
    def test_calculate_average_time_per_item_zero_items(self):
        """Test average time per item calculation with zero items."""
        total_seconds = 300.0
        total_items = 0
        
        avg_time = self.calculator.calculate_average_time_per_item(
            total_seconds, 
            total_items
        )
        
        assert avg_time == 0.0
    
    def test_calculate_average_time_per_item_zero_time(self):
        """Test average time per item calculation with zero time."""
        total_seconds = 0.0
        total_items = 100
        
        avg_time = self.calculator.calculate_average_time_per_item(
            total_seconds, 
            total_items
        )
        
        assert avg_time == 0.0