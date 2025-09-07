"""Enhanced logging utility facade maintaining backward compatibility with GL-RDD refactoring."""
import time
import traceback
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List, Union
from dataclasses import asdict
from functools import wraps

# Import from focused modules
from .logger_core import JsonFormatter, LoggerCore, get_logger_core
from .performance_tracker import PerformanceMetrics, PerformanceTracker, performance_context
from .data_source import DataSource, DataQualityMetrics, DataSourceTracker, create_data_source, create_quality_metrics

class EnhancedLogger:
    """Enhanced logger facade delegating to focused modules for GL-RDD compliance."""
    
    def __init__(self, name: str, level: int = 20):
        self.core = LoggerCore(name, level)
        self.logger = self.core.logger  # Backward compatibility
        self.performance_tracker = PerformanceTracker()
        self.data_tracker = DataSourceTracker()
    
    def log_operation_start(self, operation: str, parameters: Dict[str, Any] = None, data_source: Optional[DataSource] = None) -> Dict[str, Any]:
        context = {
            'operation': operation, 'phase': 'start', 'parameters': parameters or {},
            'data_source': asdict(data_source) if data_source else None, 'start_time': time.time(),
            'memory_before_mb': self.performance_tracker.get_memory_usage()
        }
        self.core.info("Operation started", context)
        return context
    
    def log_operation_success(self, context: Dict[str, Any], result_summary: Dict[str, Any] = None, performance_metrics: Optional[PerformanceMetrics] = None, data_quality: Optional[DataQualityMetrics] = None) -> None:
        duration_ms = (time.time() - context['start_time']) * 1000
        if performance_metrics is None:
            performance_metrics = self.performance_tracker.create_metrics(duration_ms)
        self.core.info("Operation completed successfully", {
            'operation': context['operation'], 'phase': 'success', 'result_summary': result_summary or {},
            'performance': asdict(performance_metrics), 'data_quality': asdict(data_quality) if data_quality else None,
            'data_source': context.get('data_source')
        })
    
    def log_operation_failure(self, context: Dict[str, Any], error: Exception, error_context: Dict[str, Any] = None) -> None:
        duration_ms = (time.time() - context['start_time']) * 1000
        self.core.error("Operation failed", {
            'operation': context['operation'], 'phase': 'failure',
            'error': {'type': type(error).__name__, 'message': str(error), 'traceback': traceback.format_exc()},
            'error_context': error_context or {},
            'performance': {'duration_ms': duration_ms, 'memory_usage_mb': self.performance_tracker.get_memory_usage()},
            'data_source': context.get('data_source')
        })
    
    def log_mcp_integration(self, tool_name: str, status: str, result_info: Dict[str, Any] = None, fallback_reason: Optional[str] = None) -> None:
        log_data = {
            'component': 'mcp_integration', 'tool_name': tool_name, 'status': status,
            'result_info': result_info or {}, 'fallback_reason': fallback_reason,
            'data_source': create_data_source('real' if status == 'success' else 'fallback', f'mcp__{tool_name.replace("-", "_")}', 1.0 if status == 'success' else 0.5, fallback_reason).__dict__
        }
        if status == 'failed':
            self.core.error("MCP integration failed", log_data)
        elif status == 'fallback':
            self.core.warning("MCP fallback activated", log_data)
        else:
            self.core.info("MCP integration status", log_data)
    
    def log_data_processing(self, stage: str, input_data: Dict[str, Any], output_data: Dict[str, Any], quality_metrics: DataQualityMetrics) -> None:
        self.core.info("Data processing stage completed", {
            'component': 'data_processing', 'stage': stage,
            'input_summary': self.data_tracker.summarize_data(input_data),
            'output_summary': self.data_tracker.summarize_data(output_data),
            'data_quality': asdict(quality_metrics), 'processing_timestamp': datetime.now(timezone.utc).isoformat()
        })
    
    def log_vector_operation(self, operation: str, collection: str, vector_count: int, **kwargs) -> None:
        self.core.info("Vector operation executed", {
            'component': 'vector_storage', 'operation': operation, 'collection': collection,
            'vector_count': vector_count, 'payload_sample': self.data_tracker.sanitize_payload(kwargs.get('actual_payload')),
            'timestamp': datetime.now(timezone.utc).isoformat()
        })
    
    def log_web_response(self, endpoint: str, response_data: Dict[str, Any], data_source: DataSource, performance_ms: float) -> None:
        self.core.info("Web endpoint response", {
            'component': 'web_endpoint', 'endpoint': endpoint,
            'response_summary': self.data_tracker.summarize_data(response_data),
            'data_source': asdict(data_source), 'performance_ms': performance_ms,
            'timestamp': datetime.now(timezone.utc).isoformat()
        })
    
    def _get_memory_usage(self) -> float:
        """Get current memory usage in MB. Delegates to performance tracker."""
        return self.performance_tracker.get_memory_usage()
    
    @contextmanager
    def operation_context(self, operation: str, **kwargs):
        context = self.log_operation_start(operation, kwargs.get('parameters'))
        try:
            yield context
            self.log_operation_success(context, kwargs.get('result_summary'), kwargs.get('performance_metrics'), kwargs.get('data_quality'))
        except Exception as e:
            self.log_operation_failure(context, e, kwargs.get('error_context'))
            raise

def get_enhanced_logger(name: str) -> EnhancedLogger:
    return EnhancedLogger(name)

def log_performance(operation_name: str):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            logger = get_enhanced_logger(f"{func.__module__}.{func.__name__}")
            with logger.operation_context(operation_name):
                return func(*args, **kwargs)
        return wrapper
    return decorator
