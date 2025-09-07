"""
Progress formatting module for migration operations.

Handles display formatting utilities including progress bars, statistics,
duration formatting, and item count formatting.
"""
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)


class ProgressFormatter:
    """Progress formatting component for migration operations."""
    
    def format_progress_bar(self, percentage: float, width: int = 20) -> str:
        """Format progress bar for display."""
        filled_width = int(width * (percentage / 100.0))
        empty_width = width - filled_width
        
        bar = "█" * filled_width + "░" * empty_width
        return f"[{bar}] {percentage:.1f}%"
    
    def format_statistics(self, stats: Any) -> str:
        """
        Format migration statistics for display.
        
        Args:
            stats: Statistics object with migration results
            
        Returns:
            Formatted statistics string
        """
        if stats.success:
            header = "Migration completed successfully"
        else:
            header = "Migration completed with errors"
        
        items_info = []
        if hasattr(stats, 'total_messages') and stats.total_messages > 0:
            items_info.append(f"{stats.total_messages} messages")
        if hasattr(stats, 'total_persons') and stats.total_persons > 0:
            items_info.append(f"{stats.total_persons} persons")
        if hasattr(stats, 'total_threads') and stats.total_threads > 0:
            items_info.append(f"{stats.total_threads} threads")
        
        items_str = ", ".join(items_info) if items_info else "no items"
        
        time_str = self.format_duration(stats.processing_time_seconds)
        
        result = f"{header}\n"
        result += f"Processed: {items_str}\n"
        result += f"Duration: {time_str}\n"
        
        if not stats.success and hasattr(stats, 'errors') and stats.errors:
            error_count = len(stats.errors)
            result += f"Errors: {error_count} errors occurred\n"
            for error in stats.errors[:3]:  # Show first 3 errors
                result += f"  - {error}\n"
            if error_count > 3:
                result += f"  ... and {error_count - 3} more errors\n"
        
        return result
    
    def format_duration(self, seconds: float) -> str:
        """
        Format time duration for display.
        
        Args:
            seconds: Duration in seconds
            
        Returns:
            Formatted duration string
        """
        if seconds < 60:
            return f"{seconds:.1f}s"
        elif seconds < 3600:
            minutes = seconds // 60
            remaining_seconds = seconds % 60
            return f"{int(minutes)}m {remaining_seconds:.1f}s"
        else:
            hours = seconds // 3600
            remaining_seconds = seconds % 3600
            minutes = remaining_seconds // 60
            remaining_seconds = remaining_seconds % 60
            return f"{int(hours)}h {int(minutes)}m {remaining_seconds:.1f}s"
    
    def format_item_counts(self, counts: Dict[str, int]) -> str:
        """
        Format item counts with proper labels.
        
        Args:
            counts: Dictionary of item types and their counts
            
        Returns:
            Formatted counts string
        """
        formatted_items = []
        for item_type, count in counts.items():
            formatted_count = f"{count:,}"  # Add comma separators
            formatted_items.append(f"{formatted_count} {item_type}")
        
        return ", ".join(formatted_items)


class StatisticsFormatter:
    """Utility class for formatting migration statistics."""
    
    def format_success_summary(self, success_count: int, total_count: int, operation_name: str) -> str:
        """Format success summary statistics."""
        percentage = (success_count / total_count * 100) if total_count > 0 else 0
        return f"{operation_name}: {success_count}/{total_count} ({percentage:.1f}%) successful"
    
    def format_error_summary(self, errors: List[str], max_errors: int = 5) -> str:
        """Format error summary with truncation."""
        error_count = len(errors)
        
        if error_count == 0:
            return "No errors"
        
        summary = f"{error_count} errors occurred:\n"
        
        shown_errors = errors[:max_errors]
        for error in shown_errors:
            summary += f"  - {error}\n"
        
        if error_count > max_errors:
            remaining = error_count - max_errors
            summary += f"  ... and {remaining} more\n"
        
        return summary.rstrip()
    
    def truncate_error_message(self, error: str, max_length: int = 100) -> str:
        """Truncate long error messages."""
        if len(error) <= max_length:
            return error
        
        return error[:max_length - 3] + "..."