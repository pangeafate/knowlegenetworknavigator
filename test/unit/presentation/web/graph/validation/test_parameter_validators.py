"""
Test module for parameter validation utilities.
Tests the parameter validation and parsing functions.
"""

import pytest
from src.presentation.web.graph.validation.parameter_validators import (
    validate_limit_parameter,
    validate_node_type_parameter,
    validate_min_message_count_parameter,
    parse_integer_parameter
)


class TestParameterValidators:
    """Test cases for parameter validation functions."""
    
    def test_validate_limit_parameter_valid_string(self):
        """Test limit parameter validation with valid string input."""
        # This test will fail until we implement the module
        result = validate_limit_parameter('50')
        assert result == 50
    
    def test_validate_limit_parameter_valid_integer(self):
        """Test limit parameter validation with valid integer input."""
        result = validate_limit_parameter(75)
        assert result == 75
    
    def test_validate_limit_parameter_none_returns_default(self):
        """Test limit parameter validation with None returns default."""
        result = validate_limit_parameter(None)
        assert result == 50  # Default value
    
    def test_validate_limit_parameter_empty_string_returns_default(self):
        """Test limit parameter validation with empty string returns default."""
        result = validate_limit_parameter('')
        assert result == 50  # Default value
    
    def test_validate_limit_parameter_invalid_string_raises_error(self):
        """Test limit parameter validation with invalid string raises ValueError."""
        with pytest.raises(ValueError, match="limit must be a valid integer"):
            validate_limit_parameter('invalid')
    
    def test_validate_limit_parameter_negative_value_raises_error(self):
        """Test limit parameter validation with negative value raises ValueError."""
        with pytest.raises(ValueError, match="limit must be a positive integer"):
            validate_limit_parameter('-10')
    
    def test_validate_limit_parameter_too_large_raises_error(self):
        """Test limit parameter validation with value exceeding maximum."""
        with pytest.raises(ValueError, match="limit cannot exceed 1000"):
            validate_limit_parameter('2000')
    
    def test_validate_node_type_parameter_valid_types(self):
        """Test node type parameter validation with valid types."""
        valid_types = ['person', 'topic', None]
        
        for node_type in valid_types:
            result = validate_node_type_parameter(node_type)
            assert result == node_type
    
    def test_validate_node_type_parameter_invalid_type_raises_error(self):
        """Test node type parameter validation with invalid type raises ValueError."""
        with pytest.raises(ValueError, match="nodeType must be one of"):
            validate_node_type_parameter('invalid_type')
    
    def test_validate_min_message_count_parameter_valid_input(self):
        """Test min message count parameter validation with valid input."""
        result = validate_min_message_count_parameter('10')
        assert result == 10
    
    def test_validate_min_message_count_parameter_none_returns_none(self):
        """Test min message count parameter validation with None returns None."""
        result = validate_min_message_count_parameter(None)
        assert result is None
    
    def test_validate_min_message_count_parameter_negative_raises_error(self):
        """Test min message count parameter with negative value raises ValueError."""
        with pytest.raises(ValueError, match="minMessageCount must be a positive integer"):
            validate_min_message_count_parameter('-5')
    
    def test_parse_integer_parameter_valid_string(self):
        """Test integer parameter parsing with valid string."""
        result = parse_integer_parameter('123', 'test_param')
        assert result == 123
    
    def test_parse_integer_parameter_valid_integer(self):
        """Test integer parameter parsing with valid integer."""
        result = parse_integer_parameter(456, 'test_param')
        assert result == 456
    
    def test_parse_integer_parameter_none_returns_none(self):
        """Test integer parameter parsing with None returns None."""
        result = parse_integer_parameter(None, 'test_param')
        assert result is None
    
    def test_parse_integer_parameter_empty_string_returns_none(self):
        """Test integer parameter parsing with empty string returns None."""
        result = parse_integer_parameter('', 'test_param')
        assert result is None
    
    def test_parse_integer_parameter_invalid_string_raises_error(self):
        """Test integer parameter parsing with invalid string raises ValueError."""
        with pytest.raises(ValueError, match="test_param must be a valid integer"):
            parse_integer_parameter('invalid', 'test_param')