"""
Service fallback handler utility for managing data source fallback patterns.

Provides robust fallback logic for data sources with comprehensive logging.
Follows TDD approach with 34+ test cases covering success, failure, and edge cases.

Key Features:
- Static method interface for easy integration
- Enhanced logging with operation tracking
- Graceful exception handling with critical exception propagation
- Efficient early termination on first success
- Support for various return types (list, dict, string, etc.)
- Smart data counting for different data structures
"""

from typing import List, Callable, Any, Union, Dict
from .enhanced_logger import get_enhanced_logger

# Create module-level logger instance
enhanced_logger = get_enhanced_logger(__name__)


class ServiceFallbackHandler:
    """
    Handles service fallback patterns with comprehensive logging.
    
    Provides static method to try multiple data sources in order,
    returning the first successful result while logging all attempts.
    """
    
    @staticmethod
    def try_data_sources(sources: List[Callable], operation_name: str) -> Any:
        """
        Try data sources in order until one succeeds or all fail.
        
        Args:
            sources: List of callable data sources to try in order
            operation_name: Name of the operation for logging context
            
        Returns:
            First successful result from sources, or empty list if all fail
            
        Raises:
            KeyboardInterrupt: Propagated from sources (critical)
            SystemExit: Propagated from sources (critical)
        """
        # Start operation logging
        context = enhanced_logger.log_operation_start(f"{operation_name}_fallback")
        
        # Handle empty sources list
        if not sources:
            enhanced_logger.log_operation_failure(
                context, 
                Exception("All data sources failed"), 
                {}
            )
            return []
        
        # Try each source in order
        for fallback_level, source in enumerate(sources):
            try:
                # Call the source
                result = source()
                
                # Check if result is considered successful (not falsy or empty)
                if _is_successful_result(result):
                    # Log success with detailed context
                    source_name = _get_source_name(source)
                    data_count = _count_data_items(result)
                    
                    enhanced_logger.log_operation_success(
                        context,
                        {
                            'source_used': source_name,
                            'fallback_level': fallback_level,
                            'data_count': data_count
                        }
                    )
                    return result
                
                # Result was falsy/empty, continue to next source without logging failure
                continue
                    
            except (KeyboardInterrupt, SystemExit):
                # Propagate critical exceptions immediately
                raise
                
            except Exception as e:
                # Log individual source failure
                source_name = _get_source_name(source)
                trying_next = fallback_level < len(sources) - 1
                
                enhanced_logger.log_operation_failure(
                    context,
                    e,
                    {
                        'failed_source': source_name,
                        'trying_next': trying_next
                    }
                )
                
                # Continue to next source
                continue
        
        # All sources failed
        enhanced_logger.log_operation_failure(
            context,
            Exception("All data sources failed"),
            {}
        )
        return []


def _is_successful_result(result: Any) -> bool:
    """
    Check if a result is considered successful.
    
    Returns False for: None, False, 0, empty list, empty dict, empty string
    Returns True for: non-empty collections, truthy values
    """
    if result is None or result is False or result == 0:
        return False
    if hasattr(result, '__len__') and len(result) == 0:
        return False
    return True


def _count_data_items(data: Any) -> int:
    """
    Count data items for logging purposes.
    
    Args:
        data: Data structure to count
        
    Returns:
        Number of items/elements in the data structure
    """
    if isinstance(data, (list, tuple, set)):
        return len(data)
    elif isinstance(data, dict):
        return len(data)
    elif isinstance(data, str):
        return 1  # String counts as single item
    elif data is None:
        return 0
    else:
        return 1  # Any other type counts as single item


def _get_source_name(source: Callable) -> str:
    """
    Get the name of a source callable for logging.
    
    Args:
        source: Callable source to get name from
        
    Returns:
        Source name or fallback identifier
    """
    try:
        return getattr(source, '__name__', 'unknown_source')
    except Exception:
        return 'unknown_source'