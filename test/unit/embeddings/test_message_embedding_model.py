"""
Test module for MessageEmbedding dataclass.

This module tests the MessageEmbedding dataclass validation and creation
following TDD methodology.
"""
import pytest
from datetime import datetime, timezone

from src.infrastructure.embeddings.generators.profile_models import MessageEmbedding


class TestMessageEmbedding:
    """Test the MessageEmbedding dataclass."""
    
    def test_message_embedding_creation_valid(self):
        """Test creating a valid MessageEmbedding."""
        timestamp = datetime.now(timezone.utc)
        embedding = MessageEmbedding(
            message_id="msg_123",
            content="Test message content",
            author_id="user_456",
            timestamp=timestamp,
            embedding=[0.1] * 768,
            message_type="text"
        )
        
        assert embedding.message_id == "msg_123"
        assert embedding.content == "Test message content"
        assert embedding.author_id == "user_456"
        assert embedding.timestamp == timestamp
        assert len(embedding.embedding) == 768
        assert embedding.message_type == "text"
    
    def test_message_embedding_invalid_embedding_dimension(self):
        """Test MessageEmbedding with invalid embedding dimension."""
        with pytest.raises(ValueError, match="must be 768-dimensional"):
            MessageEmbedding(
                message_id="msg_123",
                content="Test content",
                author_id="user_456",
                timestamp=datetime.now(timezone.utc),
                embedding=[0.1] * 512,  # Wrong dimension
                message_type="text"
            )
    
    def test_message_embedding_empty_message_id(self):
        """Test MessageEmbedding with empty message_id."""
        with pytest.raises(ValueError, match="Message ID cannot be empty"):
            MessageEmbedding(
                message_id="",
                content="Test content",
                author_id="user_456", 
                timestamp=datetime.now(timezone.utc),
                embedding=[0.1] * 768,
                message_type="text"
            )