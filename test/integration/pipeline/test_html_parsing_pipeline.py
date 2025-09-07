"""
Integration tests for HTML parsing pipeline.

Tests the HTML parsing component of the data pipeline, focusing on:
- HTML parsing to domain entities conversion
- Message content integrity validation
- Person extraction and relationship mapping
- Parsing performance characteristics

This module tests only the HTML parsing stage in isolation.
"""
import time
from pathlib import Path

import pytest

from src.application.services.telegram_parsing_service import TelegramParsingService
from test.fixtures.pipeline_fixtures import sample_telegram_html, pipeline_test_data
from test.utils.pipeline_helpers import PipelineTestHelpers


@pytest.mark.integration
class TestHtmlParsingPipeline:
    """Test HTML parsing stage of the data pipeline."""
    
    def test_real_html_parsing_to_entities(self, sample_telegram_html, pipeline_test_data):
        """Test real HTML parsing to domain entities conversion."""
        # Arrange
        parsing_service = TelegramParsingService()
        
        # Act - Parse real HTML content
        start_time = time.time()
        parsing_result = parsing_service.parse_html_file(sample_telegram_html)
        parsing_time = time.time() - start_time
        
        # Assert - Basic parsing results
        assert len(parsing_result.messages) == pipeline_test_data['expected_messages']
        assert len(parsing_result.persons) == pipeline_test_data['expected_persons']
        
        # Assert - Parsing performance
        assert parsing_time < 1.0  # Should parse in under 1 second
        
        # Assert - Message content integrity
        message_contents = [msg.content for msg in parsing_result.messages]
        assert any("machine learning project" in content for content in message_contents)
        assert any("RandomForestClassifier" in content for content in message_contents)
        assert any("XGBoost" in content for content in message_contents)
        
        # Assert - Person extraction
        person_names = [person.name for person in parsing_result.persons]
        expected_persons = [p['name'] for p in pipeline_test_data['persons']]
        for expected_person in expected_persons:
            assert expected_person in person_names
        
        # Assert - Message-to-person relationships
        alice_messages = [msg for msg in parsing_result.messages if msg.author == "Alice Johnson"]
        bob_messages = [msg for msg in parsing_result.messages if msg.author == "Bob Smith"]
        carol_messages = [msg for msg in parsing_result.messages if msg.author == "Carol Davis"]
        
        assert len(alice_messages) == 3  # Alice sent 3 messages
        assert len(bob_messages) == 2    # Bob sent 2 messages
        assert len(carol_messages) == 1  # Carol sent 1 message
        
        # Clean up
        sample_telegram_html.unlink()
    
    def test_parsing_technical_content_detection(self, sample_telegram_html):
        """Test detection of technical content in parsed messages."""
        # Arrange
        parsing_service = TelegramParsingService()
        helpers = PipelineTestHelpers()
        
        # Act
        parsing_result = parsing_service.parse_html_file(sample_telegram_html)
        
        # Assert - Technical content detection
        technical_messages = [
            msg for msg in parsing_result.messages 
            if helpers.has_technical_terms(msg.content)
        ]
        
        assert len(technical_messages) >= 4  # Most messages should contain technical terms
        
        # Assert - Specific technical terms found
        all_content = " ".join(msg.content for msg in parsing_result.messages)
        technical_terms = ['scikit-learn', 'RandomForestClassifier', 'XGBoost']
        for term in technical_terms:
            assert term in all_content
        
        # Clean up
        sample_telegram_html.unlink()
    
    def test_parsing_message_timestamps(self, sample_telegram_html):
        """Test that message timestamps are correctly parsed."""
        # Arrange
        parsing_service = TelegramParsingService()
        
        # Act
        parsing_result = parsing_service.parse_html_file(sample_telegram_html)
        
        # Assert - All messages have timestamps
        for message in parsing_result.messages:
            assert message.timestamp is not None
            assert message.timestamp.year == 2023
            assert message.timestamp.month == 12
            assert message.timestamp.day == 1
        
        # Assert - Messages are chronologically ordered
        timestamps = [msg.timestamp for msg in parsing_result.messages]
        sorted_timestamps = sorted(timestamps)
        assert timestamps == sorted_timestamps
        
        # Clean up
        sample_telegram_html.unlink()
    
    def test_parsing_expertise_extraction(self, sample_telegram_html, pipeline_test_data):
        """Test extraction of expertise areas from parsed content."""
        # Arrange
        parsing_service = TelegramParsingService()
        helpers = PipelineTestHelpers()
        
        # Act
        parsing_result = parsing_service.parse_html_file(sample_telegram_html)
        
        # Assert - Bob Smith expertise (most technical contributor)
        bob_expertise = helpers.extract_expertise_areas(parsing_result.messages, "Bob Smith")
        assert "Python" in bob_expertise
        assert "Machine Learning" in bob_expertise
        
        # Assert - Alice Johnson expertise (questioner/learner)
        alice_expertise = helpers.extract_expertise_areas(parsing_result.messages, "Alice Johnson")
        assert "Data Science" in alice_expertise or "Machine Learning" in alice_expertise
        
        # Assert - Carol Davis expertise (advanced algorithms)
        carol_expertise = helpers.extract_expertise_areas(parsing_result.messages, "Carol Davis")
        assert "Advanced Algorithms" in carol_expertise
        
        # Clean up
        sample_telegram_html.unlink()