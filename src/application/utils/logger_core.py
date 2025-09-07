"""
Core logging functionality for Knowledge Network Navigator.

This module provides structured JSON logging with proper formatting and
core logger initialization following GL-RDD principles.
"""
import json
import logging
from datetime import datetime, timezone
from typing import Dict, Any


class JsonFormatter(logging.Formatter):
    """Custom JSON formatter for structured logging."""
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        log_data = {
            'timestamp': datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # Add structured data if present
        if hasattr(record, 'structured') and record.structured:
            log_data.update(record.structured)
        
        # Add exception info if present
        if record.exc_info and record.exc_info != (None, None, None):
            log_data['exception'] = self.formatException(record.exc_info)
        
        return json.dumps(log_data, ensure_ascii=False)


class LoggerCore:
    """
    Core logger functionality with JSON formatting.
    
    Provides structured JSON logging with proper handler management
    and initialization following Single Responsibility Principle.
    """
    
    def __init__(self, name: str, level: int = logging.INFO):
        """Initialize core logger with JSON formatting."""
        self.logger = logging.getLogger(name)
        self.logger.setLevel(level)
        
        # Remove existing handlers to avoid duplicates
        self.logger.handlers.clear()
        
        # Create JSON formatter handler
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        self.logger.addHandler(handler)
    
    def log_structured(self, level: int, message: str, structured_data: Dict[str, Any] = None) -> None:
        """Log message with structured data at specified level."""
        extra = {'structured': structured_data} if structured_data else {}
        self.logger.log(level, message, extra=extra)
    
    def info(self, message: str, structured_data: Dict[str, Any] = None) -> None:
        """Log info message with optional structured data."""
        self.log_structured(logging.INFO, message, structured_data)
    
    def error(self, message: str, structured_data: Dict[str, Any] = None) -> None:
        """Log error message with optional structured data."""
        self.log_structured(logging.ERROR, message, structured_data)
    
    def warning(self, message: str, structured_data: Dict[str, Any] = None) -> None:
        """Log warning message with optional structured data."""
        self.log_structured(logging.WARNING, message, structured_data)
    
    def debug(self, message: str, structured_data: Dict[str, Any] = None) -> None:
        """Log debug message with optional structured data."""
        self.log_structured(logging.DEBUG, message, structured_data)


def get_logger_core(name: str, level: int = logging.INFO) -> LoggerCore:
    """Factory function to get logger core instance."""
    return LoggerCore(name, level)