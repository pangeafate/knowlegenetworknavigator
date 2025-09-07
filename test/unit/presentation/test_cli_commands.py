"""
Unit tests for CLI commands using TDD approach.

These tests define the expected behavior of the CLI interface before implementation.
Following TDD principles - tests are written first and should fail initially.
"""
import pytest
from pathlib import Path
from unittest.mock import Mock, patch
from click.testing import CliRunner

from src.application.services.parsing_models import ParsingResult, ParsingStats
from src.domain.entities.message import Message
from src.domain.entities.chat_session import ChatSession
from src.domain.enums.message_type import MessageType
from datetime import datetime


class TestCLICommands:
    """Test suite for CLI command functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.runner = CliRunner()
        
        # Mock parsing result data
        self.mock_message = Message(
            id="message123",
            content="Test message content",
            timestamp=datetime(2024, 1, 1, 12, 0, 0),
            author="TestUser",
            message_type=MessageType.USER
        )
        
        self.mock_chat_session = ChatSession(
            chat_name="TestChat",
            start_date=datetime(2024, 1, 1, 10, 0, 0),
            end_date=datetime(2024, 1, 1, 14, 0, 0),
            participants={"TestUser", "AnotherUser"},
            message_count=100
        )
        
        self.mock_stats = ParsingStats(
            total_elements=105,
            successfully_parsed=100,
            failed_to_parse=5,
            service_messages=10,
            user_messages=90,
            unique_authors=2,
            date_range=(datetime(2024, 1, 1, 10, 0, 0), datetime(2024, 1, 1, 14, 0, 0)),
            accuracy_percentage=95.24
        )
        
        self.mock_parsing_result = ParsingResult(
            messages=[self.mock_message],
            chat_session=self.mock_chat_session,
            parsing_stats=self.mock_stats.__dict__,
            errors=[]
        )
    
    def test_parse_command_exists(self):
        """Test that parse command exists and is callable."""
        from src.presentation.cli.commands import parse_html
        
        # This test will fail until we implement the command
        assert callable(parse_html)
    
    def test_parse_command_accepts_file_path(self):
        """Test that parse command accepts file path as argument."""
        from src.presentation.cli.commands import parse_html
        
        # Create a temporary file for the test
        with self.runner.isolated_filesystem():
            with open('test.html', 'w') as f:
                f.write('<html><div class="message">Test</div></html>')
            
            with patch('src.presentation.cli.commands.HTMLParsingService') as mock_service:
                mock_service_instance = Mock()
                mock_service_instance.parse_html_file.return_value = self.mock_parsing_result
                mock_service.return_value = mock_service_instance
                
                result = self.runner.invoke(parse_html, ['test.html'])
                
                # Should succeed (exit code 0) when using mocked service with valid result
                assert result.exit_code == 0
                # Verify the service was called with correct path
                mock_service_instance.parse_html_file.assert_called_once()
    
    def test_parse_command_displays_statistics(self):
        """Test that parse command displays parsing statistics."""
        from src.presentation.cli.commands import parse_html
        
        with self.runner.isolated_filesystem():
            with open('test.html', 'w') as f:
                f.write('<html><div class="message">Test</div></html>')
            
            with patch('src.presentation.cli.commands.HTMLParsingService') as mock_service:
                mock_service_instance = Mock()
                mock_service_instance.parse_html_file.return_value = self.mock_parsing_result
                mock_service.return_value = mock_service_instance
                
                result = self.runner.invoke(parse_html, ['test.html'])
                
                # Should display key statistics
                assert "Total messages parsed: 1" in result.output
                assert "95.24%" in result.output
                assert "Participants: 2" in result.output
    
    def test_parse_command_displays_sample_messages(self):
        """Test that parse command shows sample messages."""
        from src.presentation.cli.commands import parse_html
        
        with self.runner.isolated_filesystem():
            with open('test.html', 'w') as f:
                f.write('<html><div class="message">Test</div></html>')
            
            with patch('src.presentation.cli.commands.HTMLParsingService') as mock_service:
                mock_service_instance = Mock()
                mock_service_instance.parse_html_file.return_value = self.mock_parsing_result
                mock_service.return_value = mock_service_instance
                
                result = self.runner.invoke(parse_html, ['test.html'])
                
                # Should show sample message content
                assert "Test message content" in result.output
                assert "TestUser" in result.output
    
    def test_parse_command_handles_file_not_found(self):
        """Test that parse command handles missing files gracefully."""
        from src.presentation.cli.commands import parse_html
        
        error_result = ParsingResult(
            messages=[],
            chat_session=None,
            parsing_stats={},
            errors=["File not found: nonexistent.html"]
        )
        
        with patch('src.presentation.cli.commands.HTMLParsingService') as mock_service:
            mock_service_instance = Mock()
            mock_service_instance.parse_html_file.return_value = error_result
            mock_service.return_value = mock_service_instance
            
            result = self.runner.invoke(parse_html, ['nonexistent.html'])
            
            # Click checks file existence first, so we get Click's error message
            assert "does not exist" in result.output
            assert result.exit_code != 0
    
    def test_parse_command_handles_parsing_errors(self):
        """Test that parse command handles parsing errors gracefully."""
        from src.presentation.cli.commands import parse_html
        
        error_result = ParsingResult(
            messages=[self.mock_message],
            chat_session=self.mock_chat_session,
            parsing_stats=self.mock_stats.__dict__,
            errors=["Failed to parse message element: Invalid HTML structure"]
        )
        
        with self.runner.isolated_filesystem():
            with open('test.html', 'w') as f:
                f.write('<html><div class="message">Test</div></html>')
            
            with patch('src.presentation.cli.commands.HTMLParsingService') as mock_service:
                mock_service_instance = Mock()
                mock_service_instance.parse_html_file.return_value = error_result
                mock_service.return_value = mock_service_instance
                
                result = self.runner.invoke(parse_html, ['test.html'])
                
                # Should display warnings but still show results
                assert "Warning" in result.output or "Error" in result.output
                assert "Failed to parse message element" in result.output
                assert result.exit_code == 0  # Should succeed with warnings
    
    def test_cli_main_group_exists(self):
        """Test that main CLI group exists."""
        from src.presentation.cli.main import cli
        
        # This will fail until we implement the main CLI group
        assert callable(cli)
        
        result = self.runner.invoke(cli, ['--help'])
        assert result.exit_code == 0
        assert "parse" in result.output
    
    def test_parse_command_supports_verbose_output(self):
        """Test that parse command supports verbose flag."""
        from src.presentation.cli.commands import parse_html
        
        with self.runner.isolated_filesystem():
            with open('test.html', 'w') as f:
                f.write('<html><div class="message">Test</div></html>')
            
            with patch('src.presentation.cli.commands.HTMLParsingService') as mock_service:
                mock_service_instance = Mock()
                mock_service_instance.parse_html_file.return_value = self.mock_parsing_result
                mock_service.return_value = mock_service_instance
                
                result = self.runner.invoke(parse_html, ['--verbose', 'test.html'])
                
                # Should show more detailed output in verbose mode
                assert result.exit_code == 0