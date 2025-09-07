"""
Integration tests for the enhanced_logger facade.

Tests backward compatibility and proper delegation to focused modules.
"""
import unittest
import time
from io import StringIO
import logging

from src.application.utils.enhanced_logger import (
    EnhancedLogger,
    get_enhanced_logger,
    log_performance
)
from src.application.utils.data_source import DataSource, DataQualityMetrics


class TestEnhancedLoggerIntegration(unittest.TestCase):
    """Test enhanced logger facade integration."""

    def setUp(self):
        """Set up test fixtures."""
        self.logger = EnhancedLogger('test_logger')

    def test_basic_facade_functionality(self):
        """Test that facade initializes and has expected attributes."""
        self.assertIsNotNone(self.logger.core)
        self.assertIsNotNone(self.logger.logger)  # Backward compatibility
        self.assertIsNotNone(self.logger.performance_tracker)
        self.assertIsNotNone(self.logger.data_tracker)

    def test_operation_context_flow(self):
        """Test the complete operation context flow."""
        with self.logger.operation_context('test_operation') as context:
            self.assertIn('operation', context)
            self.assertIn('start_time', context)
            self.assertEqual(context['operation'], 'test_operation')

    def test_operation_logging_methods(self):
        """Test that operation logging methods work without errors."""
        # Create test context
        context = self.logger.log_operation_start('test_op')
        self.assertIsNotNone(context)
        
        # Test success logging
        self.logger.log_operation_success(context)
        
        # Test failure logging
        try:
            raise ValueError("Test error")
        except ValueError as e:
            self.logger.log_operation_failure(context, e)

    def test_mcp_integration_logging(self):
        """Test MCP integration logging."""
        # Should not raise errors
        self.logger.log_mcp_integration('neo4j-database', 'success')
        self.logger.log_mcp_integration('qdrant-memory', 'fallback', fallback_reason='Service unavailable')

    def test_data_processing_logging(self):
        """Test data processing logging."""
        input_data = {'count': 100}
        output_data = {'processed': 80}
        quality_metrics = DataQualityMetrics(
            total_items=100,
            valid_items=80,
            invalid_items=20,
            success_rate=0.8,
            error_types={'validation': 20},
            sample_errors=['Invalid format']
        )
        
        # Should not raise errors
        self.logger.log_data_processing('parsing', input_data, output_data, quality_metrics)

    def test_vector_operation_logging(self):
        """Test vector operation logging."""
        # Should not raise errors
        self.logger.log_vector_operation('upsert', 'messages', 50, vector_dimensions=384)

    def test_web_response_logging(self):
        """Test web response logging."""
        data_source = DataSource(type='real', location='/api/data', confidence=1.0)
        response_data = {'status': 'success', 'count': 25}
        
        # Should not raise errors
        self.logger.log_web_response('/test/endpoint', response_data, data_source, 150.5)

    def test_factory_function(self):
        """Test factory function backward compatibility."""
        logger = get_enhanced_logger('test_factory')
        self.assertIsInstance(logger, EnhancedLogger)
        self.assertEqual(logger.logger.name, 'test_factory')

    def test_performance_decorator(self):
        """Test performance logging decorator."""
        @log_performance('test_function')
        def test_function():
            time.sleep(0.001)
            return 42
        
        result = test_function()
        self.assertEqual(result, 42)

    def test_backward_compatibility_attributes(self):
        """Test that backward compatibility attributes are accessible."""
        # Should have original logger attribute
        self.assertIsNotNone(self.logger.logger)
        self.assertEqual(self.logger.logger.name, 'test_logger')
        
        # Should be able to use logger directly (backward compatibility)
        log_stream = StringIO()
        handler = logging.StreamHandler(log_stream)
        self.logger.logger.handlers.clear()
        self.logger.logger.addHandler(handler)
        
        self.logger.logger.info("Direct logger access")
        output = log_stream.getvalue()
        self.assertIn("Direct logger access", output)

    def test_get_memory_usage_method_exists(self):
        """Test that _get_memory_usage method exists and returns memory usage in MB."""
        # This test will fail initially because _get_memory_usage doesn't exist
        self.assertTrue(hasattr(self.logger, '_get_memory_usage'))
        
        # Should return a float value representing memory usage in MB
        memory_usage = self.logger._get_memory_usage()
        self.assertIsInstance(memory_usage, float)
        self.assertGreaterEqual(memory_usage, 0.0)


class TestDataClassImports(unittest.TestCase):
    """Test that all original dataclasses are still importable."""

    def test_dataclass_imports(self):
        """Test that original dataclasses can be imported from enhanced_logger."""
        # These should work for backward compatibility
        from src.application.utils.enhanced_logger import EnhancedLogger
        from src.application.utils.data_source import DataSource, DataQualityMetrics
        from src.application.utils.performance_tracker import PerformanceMetrics
        from src.application.utils.logger_core import JsonFormatter
        
        # Should be able to create instances
        logger = EnhancedLogger('test')
        data_source = DataSource(type='real')
        quality_metrics = DataQualityMetrics(
            total_items=10, valid_items=8, invalid_items=2,
            success_rate=0.8, error_types={}, sample_errors=[]
        )
        performance_metrics = PerformanceMetrics(duration_ms=100.0, memory_usage_mb=64.0)
        json_formatter = JsonFormatter()
        
        # Basic validation
        self.assertIsNotNone(logger)
        self.assertIsNotNone(data_source)
        self.assertIsNotNone(quality_metrics)
        self.assertIsNotNone(performance_metrics)
        self.assertIsNotNone(json_formatter)


if __name__ == '__main__':
    unittest.main()