"""
Test module for logger_core.py

Following TDD principles - these tests define expected behavior for core logging functionality.
Tests will initially fail until logger_core.py is implemented.
"""
import json
import logging
import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone
from io import StringIO

import pytest

# These imports will fail initially - that's expected for TDD
try:
    from src.application.utils.logger_core import (
        JsonFormatter,
        LoggerCore,
        get_logger_core
    )
except ImportError:
    # Expected during TDD - modules don't exist yet
    JsonFormatter = None
    LoggerCore = None
    get_logger_core = None


class TestJsonFormatter(unittest.TestCase):
    """Test JSON formatter functionality."""

    def setUp(self):
        """Set up test fixtures."""
        if JsonFormatter is None:
            pytest.skip("JsonFormatter not implemented yet")
        self.formatter = JsonFormatter()

    def test_basic_log_record_formatting(self):
        """Test basic log record is formatted as valid JSON."""
        record = logging.LogRecord(
            name='test_logger',
            level=logging.INFO,
            pathname='test.py',
            lineno=10,
            msg='Test message',
            args=(),
            exc_info=None
        )
        record.created = 1609459200.0  # Fixed timestamp
        record.module = 'test_module'
        record.funcName = 'test_function'
        
        result = self.formatter.format(record)
        
        # Should be valid JSON
        parsed = json.loads(result)
        self.assertIn('timestamp', parsed)
        self.assertIn('level', parsed)
        self.assertIn('logger', parsed)
        self.assertIn('message', parsed)
        self.assertIn('module', parsed)
        self.assertIn('function', parsed)
        self.assertIn('line', parsed)
        
        self.assertEqual(parsed['level'], 'INFO')
        self.assertEqual(parsed['logger'], 'test_logger')
        self.assertEqual(parsed['message'], 'Test message')
        self.assertEqual(parsed['module'], 'test_module')
        self.assertEqual(parsed['function'], 'test_function')
        self.assertEqual(parsed['line'], 10)

    def test_structured_data_included(self):
        """Test that structured data is included in JSON output."""
        record = logging.LogRecord(
            name='test_logger',
            level=logging.INFO,
            pathname='test.py',
            lineno=10,
            msg='Test message',
            args=(),
            exc_info=None
        )
        record.structured = {
            'operation': 'test_op',
            'custom_field': 'custom_value'
        }
        
        result = self.formatter.format(record)
        parsed = json.loads(result)
        
        self.assertEqual(parsed['operation'], 'test_op')
        self.assertEqual(parsed['custom_field'], 'custom_value')

    def test_exception_info_formatted(self):
        """Test exception information is properly formatted."""
        import sys
        try:
            raise ValueError("Test exception")
        except ValueError:
            exc_info = sys.exc_info()
            
        record = logging.LogRecord(
            name='test_logger',
            level=logging.ERROR,
            pathname='test.py',
            lineno=10,
            msg='Error occurred',
            args=(),
            exc_info=exc_info
        )
        
        result = self.formatter.format(record)
        parsed = json.loads(result)
        
        self.assertIn('exception', parsed)
        self.assertIn('ValueError', parsed['exception'])

    def test_timestamp_format(self):
        """Test timestamp is in ISO format with UTC timezone."""
        record = logging.LogRecord(
            name='test_logger',
            level=logging.INFO,
            pathname='test.py',
            lineno=10,
            msg='Test message',
            args=(),
            exc_info=None
        )
        
        result = self.formatter.format(record)
        parsed = json.loads(result)
        
        # Should be valid ISO format
        timestamp = parsed['timestamp']
        parsed_dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        self.assertEqual(parsed_dt.tzinfo, timezone.utc)


class TestLoggerCore(unittest.TestCase):
    """Test core logging functionality."""

    def setUp(self):
        """Set up test fixtures."""
        if LoggerCore is None:
            pytest.skip("LoggerCore not implemented yet")
        self.logger_name = 'test_logger'
        self.core = LoggerCore(self.logger_name)

    def tearDown(self):
        """Clean up logging handlers."""
        if LoggerCore is not None:
            # Clear handlers to avoid interference
            logging.getLogger(self.logger_name).handlers.clear()

    def test_initialization(self):
        """Test logger core initialization."""
        self.assertIsNotNone(self.core.logger)
        self.assertEqual(self.core.logger.name, self.logger_name)
        self.assertEqual(self.core.logger.level, logging.INFO)
        
        # Should have JSON formatter handler
        self.assertTrue(len(self.core.logger.handlers) > 0)
        handler = self.core.logger.handlers[0]
        self.assertIsInstance(handler.formatter, JsonFormatter)

    def test_custom_log_level(self):
        """Test initialization with custom log level."""
        core = LoggerCore('test_custom', level=logging.DEBUG)
        self.assertEqual(core.logger.level, logging.DEBUG)

    def test_handler_deduplication(self):
        """Test that multiple initialization doesn't create duplicate handlers."""
        # Create multiple instances with same name
        core1 = LoggerCore(self.logger_name)
        core2 = LoggerCore(self.logger_name)
        
        logger = logging.getLogger(self.logger_name)
        
        # Should not have duplicate handlers
        self.assertEqual(len(logger.handlers), 1)

    def test_basic_logging_output(self):
        """Test basic logging produces JSON output."""
        # Create a string stream to capture output
        log_stream = StringIO()
        
        # Replace the handler with one that writes to our stream
        handler = logging.StreamHandler(log_stream)
        handler.setFormatter(JsonFormatter())
        
        self.core.logger.handlers.clear()
        self.core.logger.addHandler(handler)
        
        self.core.logger.info("Test message")
        
        output = log_stream.getvalue()
        # Should be valid JSON
        parsed = json.loads(output.strip())
        self.assertEqual(parsed['message'], 'Test message')
        self.assertEqual(parsed['level'], 'INFO')

    def test_structured_logging(self):
        """Test structured logging with extra data."""
        # Create a string stream to capture output
        log_stream = StringIO()
        
        # Replace the handler with one that writes to our stream
        handler = logging.StreamHandler(log_stream)
        handler.setFormatter(JsonFormatter())
        
        self.core.logger.handlers.clear()
        self.core.logger.addHandler(handler)
        
        extra_data = {'operation': 'test', 'phase': 'start'}
        self.core.logger.info("Operation started", extra={'structured': extra_data})
        
        output = log_stream.getvalue()
        parsed = json.loads(output.strip())
        
        self.assertEqual(parsed['operation'], 'test')
        self.assertEqual(parsed['phase'], 'start')
        self.assertEqual(parsed['message'], 'Operation started')

    def test_log_methods_exist(self):
        """Test that standard logging methods are available."""
        # These should not raise AttributeError
        self.assertTrue(hasattr(self.core.logger, 'info'))
        self.assertTrue(hasattr(self.core.logger, 'error'))
        self.assertTrue(hasattr(self.core.logger, 'warning'))
        self.assertTrue(hasattr(self.core.logger, 'debug'))
        self.assertTrue(hasattr(self.core.logger, 'critical'))


class TestLoggerCoreFactory(unittest.TestCase):
    """Test factory function for logger core."""

    def test_get_logger_core_returns_instance(self):
        """Test factory function returns LoggerCore instance."""
        if get_logger_core is None:
            pytest.skip("get_logger_core not implemented yet")
            
        logger_core = get_logger_core('test_factory')
        self.assertIsInstance(logger_core, LoggerCore)
        self.assertEqual(logger_core.logger.name, 'test_factory')

    def test_get_logger_core_with_level(self):
        """Test factory function accepts custom level."""
        if get_logger_core is None:
            pytest.skip("get_logger_core not implemented yet")
            
        logger_core = get_logger_core('test_factory_level', level=logging.DEBUG)
        self.assertEqual(logger_core.logger.level, logging.DEBUG)


if __name__ == '__main__':
    unittest.main()