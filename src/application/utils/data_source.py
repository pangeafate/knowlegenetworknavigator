"""
Data source tracking functionality for Knowledge Network Navigator.

This module provides data source enumeration, confidence tracking,
and data quality metrics following GL-RDD principles.
"""
from dataclasses import dataclass
from typing import Dict, Any, Optional, List


@dataclass
class DataSource:
    """Tracks data source for transparency."""
    type: str  # 'real', 'mock', 'test', 'computed', 'fallback'
    location: Optional[str] = None
    confidence: float = 1.0
    fallback_reason: Optional[str] = None


@dataclass 
class DataQualityMetrics:
    """Data quality metrics for tracking parsing and processing success."""
    total_items: int
    valid_items: int
    invalid_items: int
    success_rate: float
    error_types: Dict[str, int]
    sample_errors: List[str]
    
    def __post_init__(self):
        if self.total_items > 0:
            self.success_rate = self.valid_items / self.total_items
        else:
            self.success_rate = 0.0


class DataSourceTracker:
    """
    Data source tracking and data quality assessment functionality.
    
    Provides data summarization, payload sanitization, and confidence
    calculation following Single Responsibility Principle.
    """
    
    def summarize_data(self, data: Any) -> Dict[str, Any]:
        """Create a summary of data for logging without exposing sensitive info."""
        if isinstance(data, dict):
            return {
                'type': 'dict',
                'keys': list(data.keys()),
                'size': len(data),
                'sample_values': {k: type(v).__name__ for k, v in list(data.items())[:3]}
            }
        elif isinstance(data, list):
            return {
                'type': 'list',
                'length': len(data),
                'item_types': [type(item).__name__ for item in data[:3]] if data else []
            }
        else:
            return {
                'type': type(data).__name__,
                'value': str(data)[:100] if data else None
            }
    
    def sanitize_payload(self, payload: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Sanitize payload for logging, removing sensitive data."""
        if not payload:
            return None
        
        sanitized = {}
        for key, value in payload.items():
            if isinstance(value, list) and value:
                sanitized[key] = f"list[{len(value)}] - sample: {type(value[0]).__name__}"
            elif isinstance(value, dict):
                sanitized[key] = f"dict[{len(value)}]"
            else:
                sanitized[key] = type(value).__name__
        
        return sanitized
    
    def calculate_confidence(self, quality_metrics: DataQualityMetrics) -> float:
        """Calculate data source confidence based on quality metrics."""
        return quality_metrics.success_rate


def create_data_source(
    source_type: str,
    location: Optional[str] = None,
    confidence: float = 1.0,
    fallback_reason: Optional[str] = None
) -> DataSource:
    """Factory function to create a data source."""
    return DataSource(
        type=source_type,
        location=location,
        confidence=confidence,
        fallback_reason=fallback_reason
    )


def create_quality_metrics(
    total: int,
    valid: int,
    invalid: int,
    errors: Dict[str, int],
    samples: List[str]
) -> DataQualityMetrics:
    """Factory function to create data quality metrics."""
    return DataQualityMetrics(
        total_items=total,
        valid_items=valid,
        invalid_items=invalid,
        success_rate=0.0,  # Will be calculated in __post_init__
        error_types=errors,
        sample_errors=samples
    )