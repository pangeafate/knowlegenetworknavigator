"""
Performance tracking functionality for Knowledge Network Navigator.

This module provides performance metrics tracking, timing operations,
and system resource monitoring following GL-RDD principles.
"""
import time
import psutil
from contextlib import contextmanager
from datetime import datetime, timezone
from dataclasses import dataclass
from typing import Optional


@dataclass
class PerformanceMetrics:
    """Performance metrics for logging operations."""
    duration_ms: float
    memory_usage_mb: float
    cpu_percent: Optional[float] = None
    timestamp: str = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now(timezone.utc).isoformat()


class PerformanceTracker:
    """
    Performance tracking functionality with system resource monitoring.
    
    Provides timing operations, memory usage tracking, and CPU monitoring
    following Single Responsibility Principle.
    """
    
    def __init__(self):
        """Initialize performance tracker with process monitoring."""
        try:
            self.process = psutil.Process()
        except Exception:
            self.process = None
    
    def get_memory_usage(self) -> float:
        """Get current memory usage in MB."""
        try:
            if self.process is None:
                return 0.0
            return self.process.memory_info().rss / 1024 / 1024
        except Exception:
            return 0.0
    
    def get_cpu_percent(self) -> Optional[float]:
        """Get current CPU usage percentage."""
        try:
            if self.process is None:
                return None
            return self.process.cpu_percent()
        except Exception:
            return None
    
    def start_timing(self) -> float:
        """Start timing operation and return start timestamp."""
        return time.time()
    
    def end_timing(self, start_time: float) -> float:
        """End timing operation and return duration in milliseconds."""
        end_time = time.time()
        return (end_time - start_time) * 1000
    
    def create_metrics(
        self,
        duration_ms: float,
        memory_usage_mb: Optional[float] = None,
        cpu_percent: Optional[float] = None
    ) -> PerformanceMetrics:
        """Create performance metrics with current or provided values."""
        if memory_usage_mb is None:
            memory_usage_mb = self.get_memory_usage()
        
        if cpu_percent is None:
            cpu_percent = self.get_cpu_percent()
        
        return PerformanceMetrics(
            duration_ms=duration_ms,
            memory_usage_mb=memory_usage_mb,
            cpu_percent=cpu_percent
        )


class PerformanceContext:
    """Context manager that provides performance metrics after completion."""
    
    def __init__(self):
        self.tracker = PerformanceTracker()
        self.metrics = None
    
    def __enter__(self):
        self.start_time = self.tracker.start_timing()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = self.tracker.end_timing(self.start_time)
        self.metrics = self.tracker.create_metrics(duration)


def performance_context():
    """Factory function to create performance context manager."""
    return PerformanceContext()