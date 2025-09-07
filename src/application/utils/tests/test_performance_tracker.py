"""
Test module for performance_tracker.py

Following TDD principles - these tests define expected behavior for performance tracking functionality.
Tests will initially fail until performance_tracker.py is implemented.
"""
import time
import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone
from dataclasses import is_dataclass

import pytest

# These imports will fail initially - that's expected for TDD
try:
    from src.application.utils.performance_tracker import (
        PerformanceMetrics,
        PerformanceTracker,
        performance_context
    )
except ImportError:
    # Expected during TDD - modules don't exist yet
    PerformanceMetrics = None
    PerformanceTracker = None
    performance_context = None


class TestPerformanceMetrics(unittest.TestCase):
    """Test PerformanceMetrics dataclass functionality."""

    def setUp(self):
        """Set up test fixtures."""
        if PerformanceMetrics is None:
            pytest.skip("PerformanceMetrics not implemented yet")

    def test_performance_metrics_is_dataclass(self):
        """Test that PerformanceMetrics is a dataclass."""
        self.assertTrue(is_dataclass(PerformanceMetrics))

    def test_basic_metrics_creation(self):
        """Test basic performance metrics creation."""
        metrics = PerformanceMetrics(
            duration_ms=150.5,
            memory_usage_mb=64.2
        )
        
        self.assertEqual(metrics.duration_ms, 150.5)
        self.assertEqual(metrics.memory_usage_mb, 64.2)
        self.assertIsNone(metrics.cpu_percent)  # Optional field
        self.assertIsNotNone(metrics.timestamp)  # Auto-generated

    def test_metrics_with_cpu_percent(self):
        """Test metrics creation with CPU percentage."""
        metrics = PerformanceMetrics(
            duration_ms=200.0,
            memory_usage_mb=128.0,
            cpu_percent=15.5
        )
        
        self.assertEqual(metrics.cpu_percent, 15.5)

    def test_timestamp_auto_generation(self):
        """Test that timestamp is auto-generated in ISO format."""
        metrics = PerformanceMetrics(
            duration_ms=100.0,
            memory_usage_mb=32.0
        )
        
        # Should be valid ISO timestamp
        timestamp_dt = datetime.fromisoformat(metrics.timestamp.replace('Z', '+00:00'))
        self.assertEqual(timestamp_dt.tzinfo, timezone.utc)
        
        # Should be recent (within last minute)
        now = datetime.now(timezone.utc)
        time_diff = (now - timestamp_dt).total_seconds()
        self.assertLess(time_diff, 60)

    def test_custom_timestamp(self):
        """Test metrics with custom timestamp."""
        custom_timestamp = "2024-01-01T10:00:00Z"
        metrics = PerformanceMetrics(
            duration_ms=100.0,
            memory_usage_mb=32.0,
            timestamp=custom_timestamp
        )
        
        self.assertEqual(metrics.timestamp, custom_timestamp)

    def test_metrics_serialization(self):
        """Test that metrics can be converted to dict (for JSON logging)."""
        from dataclasses import asdict
        
        metrics = PerformanceMetrics(
            duration_ms=123.45,
            memory_usage_mb=67.89,
            cpu_percent=25.0
        )
        
        metrics_dict = asdict(metrics)
        self.assertIsInstance(metrics_dict, dict)
        self.assertIn('duration_ms', metrics_dict)
        self.assertIn('memory_usage_mb', metrics_dict)
        self.assertIn('cpu_percent', metrics_dict)
        self.assertIn('timestamp', metrics_dict)


class TestPerformanceTracker(unittest.TestCase):
    """Test PerformanceTracker functionality."""

    def setUp(self):
        """Set up test fixtures."""
        if PerformanceTracker is None:
            pytest.skip("PerformanceTracker not implemented yet")
        self.tracker = PerformanceTracker()

    @patch('psutil.Process')
    def test_memory_usage_tracking(self, mock_process_class):
        """Test memory usage tracking."""
        # Mock process memory info
        mock_process = MagicMock()
        mock_memory_info = MagicMock()
        mock_memory_info.rss = 134217728  # 128 MB in bytes
        mock_process.memory_info.return_value = mock_memory_info
        mock_process_class.return_value = mock_process
        
        # Create new tracker to use mocked process
        tracker = PerformanceTracker()
        memory_usage = tracker.get_memory_usage()
        
        self.assertEqual(memory_usage, 128.0)  # Should be 128 MB

    @patch('psutil.Process')
    def test_memory_usage_error_handling(self, mock_process_class):
        """Test memory usage error handling."""
        # Mock process to raise exception
        mock_process = MagicMock()
        mock_process.memory_info.side_effect = Exception("Process not found")
        mock_process_class.return_value = mock_process
        
        tracker = PerformanceTracker()
        memory_usage = tracker.get_memory_usage()
        
        self.assertEqual(memory_usage, 0.0)  # Should return 0 on error

    @patch('psutil.Process')
    def test_cpu_percent_tracking(self, mock_process_class):
        """Test CPU percentage tracking."""
        # Mock process CPU usage
        mock_process = MagicMock()
        mock_process.cpu_percent.return_value = 23.5
        mock_process_class.return_value = mock_process
        
        tracker = PerformanceTracker()
        cpu_percent = tracker.get_cpu_percent()
        
        self.assertEqual(cpu_percent, 23.5)

    @patch('psutil.Process')
    def test_cpu_percent_error_handling(self, mock_process_class):
        """Test CPU percentage error handling."""
        # Mock process to raise exception
        mock_process = MagicMock()
        mock_process.cpu_percent.side_effect = Exception("Process not found")
        mock_process_class.return_value = mock_process
        
        tracker = PerformanceTracker()
        cpu_percent = tracker.get_cpu_percent()
        
        self.assertIsNone(cpu_percent)  # Should return None on error

    def test_create_performance_metrics(self):
        """Test creation of performance metrics."""
        with patch.object(self.tracker, 'get_memory_usage', return_value=64.0), \
             patch.object(self.tracker, 'get_cpu_percent', return_value=15.5):
            
            metrics = self.tracker.create_metrics(duration_ms=250.5)
            
            self.assertEqual(metrics.duration_ms, 250.5)
            self.assertEqual(metrics.memory_usage_mb, 64.0)
            self.assertEqual(metrics.cpu_percent, 15.5)
            self.assertIsNotNone(metrics.timestamp)

    def test_timing_operation(self):
        """Test timing of operations."""
        start_time = self.tracker.start_timing()
        time.sleep(0.01)  # 10ms
        duration = self.tracker.end_timing(start_time)
        
        # Should be approximately 10ms, allowing for some variance
        self.assertGreater(duration, 8.0)  # At least 8ms
        self.assertLess(duration, 50.0)    # Less than 50ms (generous margin)


class TestPerformanceContext(unittest.TestCase):
    """Test performance context manager functionality."""

    def setUp(self):
        """Set up test fixtures."""
        if performance_context is None:
            pytest.skip("performance_context not implemented yet")

    @patch('src.application.utils.performance_tracker.PerformanceTracker')
    def test_context_manager_basic_usage(self, mock_tracker_class):
        """Test basic context manager usage."""
        # Mock the tracker
        mock_tracker = MagicMock()
        mock_tracker.start_timing.return_value = 1000.0
        mock_tracker.end_timing.return_value = 150.5
        mock_tracker.create_metrics.return_value = PerformanceMetrics(
            duration_ms=150.5,
            memory_usage_mb=64.0
        ) if PerformanceMetrics else MagicMock()
        mock_tracker_class.return_value = mock_tracker
        
        with performance_context() as ctx:
            # Do some work
            time.sleep(0.001)
        
        # Verify tracker methods were called
        mock_tracker.start_timing.assert_called_once()
        mock_tracker.end_timing.assert_called_once()
        mock_tracker.create_metrics.assert_called_once()
        
        # Verify metrics are available after context
        self.assertIsNotNone(ctx.metrics)

    @patch('src.application.utils.performance_tracker.PerformanceTracker')
    def test_context_manager_with_exception(self, mock_tracker_class):
        """Test context manager behavior when exception occurs."""
        mock_tracker = MagicMock()
        mock_tracker.start_timing.return_value = 1000.0
        mock_tracker.end_timing.return_value = 75.2
        mock_tracker.create_metrics.return_value = PerformanceMetrics(
            duration_ms=75.2,
            memory_usage_mb=32.0
        ) if PerformanceMetrics else MagicMock()
        mock_tracker_class.return_value = mock_tracker
        
        ctx = None
        with self.assertRaises(ValueError):
            with performance_context() as ctx:
                raise ValueError("Test exception")
        
        # Should still record metrics even when exception occurs
        mock_tracker.start_timing.assert_called_once()
        mock_tracker.end_timing.assert_called_once()
        mock_tracker.create_metrics.assert_called_once()
        
        # Verify metrics are still available after exception
        self.assertIsNotNone(ctx.metrics)

    def test_context_manager_returns_metrics(self):
        """Test that context manager provides performance metrics."""
        if PerformanceMetrics is None:
            pytest.skip("PerformanceMetrics not implemented yet")
            
        with patch('src.application.utils.performance_tracker.PerformanceTracker') as mock_tracker_class:
            mock_tracker = MagicMock()
            expected_metrics = PerformanceMetrics(
                duration_ms=100.0,
                memory_usage_mb=48.0,
                cpu_percent=12.5
            )
            mock_tracker.create_metrics.return_value = expected_metrics
            mock_tracker_class.return_value = mock_tracker
            
            with performance_context() as ctx:
                pass  # Do some work
            
            # Metrics should be available after context completion
            self.assertEqual(ctx.metrics, expected_metrics)


if __name__ == '__main__':
    unittest.main()