"""
HTML parsing integration tests for real data pipeline.

Tests the conversion of Telegram HTML files to domain entities,
validating parsing accuracy, performance, and data integrity.
Focuses on the HTML-to-entities transformation layer.

GL-RDD Compliance: < 200 lines, single responsibility (HTML parsing).
"""
import time
from pathlib import Path

import pytest

# # from test.utils.containers import ContainerManager  # Docker removed  # Docker removed
from src.application.services.telegram_parsing_service import TelegramParsingService
from .html_fixtures import TelegramHTMLFixtures


@pytest.mark.integration
class TestRealDataParsing(TelegramHTMLFixtures):
    """Test real HTML parsing to domain entities conversion."""
    
    def test_real_html_parsing_to_entities(self, container_manager: ContainerManager, sample_telegram_html):
        """Test real HTML parsing to domain entities conversion."""
        # Arrange
        parsing_service = TelegramParsingService()
        
        # Act - Parse real HTML content
        start_time = time.time()
        parsing_result = parsing_service.parse_html_file(sample_telegram_html)
        parsing_time = time.time() - start_time
        
        # Assert
        assert len(parsing_result.messages) == 6  # 6 messages in our HTML
        assert len(parsing_result.persons) == 3   # Alice, Bob, Carol
        
        # Verify parsing performance
        assert parsing_time < 1.0  # Should parse in under 1 second
        
        # Verify message content integrity
        message_contents = [msg.content for msg in parsing_result.messages]
        assert any("machine learning project" in content for content in message_contents)
        assert any("RandomForestClassifier" in content for content in message_contents)
        assert any("XGBoost" in content for content in message_contents)
        
        # Verify person extraction
        person_names = [person.name for person in parsing_result.persons]
        assert "Alice Johnson" in person_names
        assert "Bob Smith" in person_names
        assert "Carol Davis" in person_names
        
        # Verify message-to-person relationships
        alice_messages = [msg for msg in parsing_result.messages if msg.author == "Alice Johnson"]
        bob_messages = [msg for msg in parsing_result.messages if msg.author == "Bob Smith"]
        carol_messages = [msg for msg in parsing_result.messages if msg.author == "Carol Davis"]
        
        assert len(alice_messages) == 3  # Alice sent 3 messages
        assert len(bob_messages) == 2    # Bob sent 2 messages
        assert len(carol_messages) == 1  # Carol sent 1 message
        
        # Clean up
        sample_telegram_html.unlink()

    def test_parsing_data_integrity(self, container_manager: ContainerManager, sample_telegram_html):
        """Test that parsed data maintains referential integrity."""
        # Arrange
        parsing_service = TelegramParsingService()
        
        # Act
        parsing_result = parsing_service.parse_html_file(sample_telegram_html)
        
        # Assert - Verify all messages have valid authors
        for message in parsing_result.messages:
            assert message.author_name is not None
            assert message.author_name != ""
            
            # Verify author exists in persons list
            author_exists = any(person.name == message.author_name 
                              for person in parsing_result.persons)
            assert author_exists, f"Author {message.author_name} not found in persons list"
        
        # Verify timestamps are properly parsed
        for message in parsing_result.messages:
            assert message.timestamp is not None
            # Verify timestamp format is reasonable (within expected range)
            assert message.timestamp.year == 2023
            assert message.timestamp.month == 12
            assert message.timestamp.day == 1
        
        # Clean up
        sample_telegram_html.unlink()

    def test_parsing_performance_characteristics(self, container_manager: ContainerManager, sample_telegram_html):
        """Test parsing performance under realistic conditions."""
        # Arrange
        parsing_service = TelegramParsingService()
        
        # Act - Multiple parsing iterations to test consistency
        parsing_times = []
        for _ in range(3):
            start_time = time.time()
            parsing_result = parsing_service.parse_html_file(sample_telegram_html)
            parsing_time = time.time() - start_time
            parsing_times.append(parsing_time)
        
        # Assert - Performance consistency
        assert all(t < 2.0 for t in parsing_times), "Parsing should be fast and consistent"
        assert max(parsing_times) - min(parsing_times) < 0.5, "Performance variance should be low"
        
        # Verify consistent results
        for _ in range(2):
            result = parsing_service.parse_html_file(sample_telegram_html)
            assert len(result.messages) == 6
            assert len(result.persons) == 3
        
        # Clean up
        sample_telegram_html.unlink()

    def test_parsing_error_handling(self, container_manager: ContainerManager):
        """Test parsing service error handling with invalid input."""
        # Arrange
        parsing_service = TelegramParsingService()
        
        # Act & Assert - Non-existent file
        with pytest.raises((FileNotFoundError, OSError)):
            parsing_service.parse_html_file(Path("/non/existent/file.html"))
        
        # Act & Assert - Invalid HTML content
        invalid_html = Path("invalid_test.html")
        try:
            invalid_html.write_text("<html><invalid>content</html>")
            result = parsing_service.parse_html_file(invalid_html)
            # Should handle gracefully, not crash
            assert isinstance(result.messages, list)
            assert isinstance(result.persons, list)
        finally:
            invalid_html.unlink(missing_ok=True)