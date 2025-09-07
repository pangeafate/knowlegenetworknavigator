"""
Snapshot Data Normalization Utilities

Provides functions to normalize snapshot data for deterministic comparison.
Removes non-deterministic elements like timestamps, UUIDs, and performance metrics.
"""

import re
import copy
from typing import Dict, Any, List, Union, Optional
import json


# Common patterns for normalization
TIMESTAMP_PATTERNS = [
    r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z?',  # ISO format
    r'\d{10,13}',  # Unix timestamp (seconds or milliseconds)
]

UUID_PATTERN = r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'
UUID_LIKE_PATTERN = r'uuid-[a-zA-Z0-9]+'  # For test UUIDs like "uuid-123"

# Placeholder constants
TIMESTAMP_PLACEHOLDER = "TIMESTAMP_PLACEHOLDER"
UUID_PLACEHOLDER = "UUID_PLACEHOLDER"


def _is_timestamp(value: Any) -> bool:
    """Check if a value looks like a timestamp."""
    if not isinstance(value, (str, int, float)):
        return False
    
    value_str = str(value)
    for pattern in TIMESTAMP_PATTERNS:
        if re.fullmatch(pattern, value_str):
            return True
    return False


def _is_uuid(value: Any) -> bool:
    """Check if a value looks like a UUID."""
    if not isinstance(value, str):
        return False
    return (bool(re.fullmatch(UUID_PATTERN, value, re.IGNORECASE)) or 
            bool(re.fullmatch(UUID_LIKE_PATTERN, value, re.IGNORECASE)))


def _normalize_value(value: Any) -> Any:
    """Normalize a single value by replacing timestamps and UUIDs."""
    if _is_timestamp(value):
        return TIMESTAMP_PLACEHOLDER
    elif _is_uuid(value):
        return UUID_PLACEHOLDER
    return value


def _remove_fields(data: Union[Dict, List], remove_fields: List[str]) -> Union[Dict, List]:
    """Remove specified fields from data structure."""
    if isinstance(data, dict):
        return {
            key: _remove_fields(value, remove_fields) 
            for key, value in data.items() 
            if key not in remove_fields
        }
    elif isinstance(data, list):
        return [_remove_fields(item, remove_fields) for item in data]
    return data


def _sort_arrays(data: Union[Dict, List], sort_arrays: List[str]) -> Union[Dict, List]:
    """Sort specified arrays in the data structure."""
    if isinstance(data, dict):
        result = {}
        for key, value in data.items():
            if key in sort_arrays and isinstance(value, list):
                # Sort by string representation for consistent ordering
                try:
                    result[key] = sorted(value, key=lambda x: json.dumps(x, sort_keys=True))
                except (TypeError, ValueError):
                    result[key] = sorted(value, key=str)
            else:
                result[key] = _sort_arrays(value, sort_arrays)
        return result
    elif isinstance(data, list):
        return [_sort_arrays(item, sort_arrays) for item in data]
    return data


def _normalize_recursive(data: Any) -> Any:
    """Recursively normalize data structure."""
    if isinstance(data, dict):
        return {key: _normalize_recursive(value) for key, value in data.items()}
    elif isinstance(data, list):
        return [_normalize_recursive(item) for item in data]
    else:
        return _normalize_value(data)


def normalize_snapshot(
    data: Any,
    remove_fields: Optional[List[str]] = None,
    sort_arrays: Optional[List[str]] = None
) -> Any:
    """
    Normalize snapshot data for deterministic comparison.
    
    Args:
        data: The data structure to normalize
        remove_fields: List of field names to remove (non-deterministic fields)
        sort_arrays: List of array field names to sort
        
    Returns:
        Normalized data structure
    """
    if remove_fields is None:
        remove_fields = []
    if sort_arrays is None:
        sort_arrays = []
    
    # Deep copy to avoid modifying original
    normalized = copy.deepcopy(data)
    
    # Remove non-deterministic fields
    if remove_fields:
        normalized = _remove_fields(normalized, remove_fields)
    
    # Sort specified arrays
    if sort_arrays:
        normalized = _sort_arrays(normalized, sort_arrays)
    
    # Normalize timestamps and UUIDs
    normalized = _normalize_recursive(normalized)
    
    return normalized