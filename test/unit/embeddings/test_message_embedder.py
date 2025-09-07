"""
Tests for MessageEmbedder service.

Following TDD approach - testing the implemented MessageEmbedder class 
and MessageEmbedding dataclass functionality.
"""

import pytest
import numpy as np
from datetime import datetime, timezone
from typing import List
from unittest.mock import Mock, patch, MagicMock

from src.domain.entities.message import Message
from src.domain.enums.message_type import MessageType
from src.infrastructure.embeddings.generators.message_embedder import MessageEmbedder
from src.infrastructure.embeddings.generators.message_embedding import MessageEmbedding


class TestMessageEmbedding:
    """Test MessageEmbedding dataclass."""

    def test_message_embedding_creation(self):
        """Test that MessageEmbedding can be created with valid data."""
        embedding = MessageEmbedding(
            message_id="test_msg_1",
            vector=[0.1] * 768,
            preprocessed_text="cleaned text",
            original_text="<b>original text</b>"
        )
        
        assert embedding.message_id == "test_msg_1"
        assert len(embedding.vector) == 768
        assert embedding.preprocessed_text == "cleaned text"
        assert embedding.original_text == "<b>original text</b>"

    def test_message_embedding_validation_invalid_vector(self):
        """Test MessageEmbedding validation with invalid vector dimension."""
        with pytest.raises(ValueError, match="Vector must be 768-dimensional"):
            MessageEmbedding(
                message_id="test",
                vector=[0.1] * 512,  # Wrong dimension
                preprocessed_text="text",
                original_text="text"
            )

    def test_message_embedding_validation_empty_message_id(self):
        """Test MessageEmbedding validation with empty message ID."""
        with pytest.raises(ValueError, match="Message ID cannot be empty"):
            MessageEmbedding(
                message_id="",
                vector=[0.1] * 768,
                preprocessed_text="text",
                original_text="text"
            )

    def test_message_embedding_validation_non_numeric_vector(self):
        """Test MessageEmbedding validation with non-numeric vector."""
        with pytest.raises(ValueError, match="Vector must contain only numeric values"):
            MessageEmbedding(
                message_id="test",
                vector=["not", "numeric"] + [0.1] * 766,
                preprocessed_text="text",
                original_text="text"
            )

    def test_message_embedding_to_message_vector(self):
        """Test conversion to MessageVector format."""
        embedding = MessageEmbedding(
            message_id="test_msg_1",
            vector=[0.1] * 768,
            preprocessed_text="cleaned text",
            original_text="<b>original text</b>"
        )
        
        message_vector = embedding.to_message_vector()
        assert message_vector.message_id == "test_msg_1"
        assert len(message_vector.vector_embedding) == 768
        assert "cleaned text" in message_vector.content


class TestMessageEmbedder:
    """Test MessageEmbedder service."""

    @pytest.fixture
    def mock_encoder(self):
        """Mock LaBSE encoder for testing."""
        encoder = Mock()
        encoder.encode.return_value = np.array([0.1] * 768, dtype=np.float32)
        
        # Mock encode_batch to return appropriate number of vectors based on input size
        def mock_encode_batch(texts):
            return np.array([[0.1 * (i + 1)] * 768 for i in range(len(texts))], dtype=np.float32)
        
        encoder.encode_batch = Mock(side_effect=mock_encode_batch)
        return encoder

    @pytest.fixture
    def sample_message(self):
        """Sample message for testing."""
        return Message(
            id="test_msg_1",
            content="<b>Hello</b> world! 😊 This is a test message with <i>HTML</i>.",
            timestamp=datetime(2023, 1, 1, 12, 0, tzinfo=timezone.utc),
            author="TestUser",
            message_type=MessageType.USER
        )

    def test_message_embedder_initialization(self, mock_encoder):
        """Test MessageEmbedder initialization."""
        embedder = MessageEmbedder(encoder=mock_encoder)
        assert embedder.encoder == mock_encoder

    def test_message_embedder_requires_encoder_dependency(self):
        """Test that MessageEmbedder requires encoder dependency."""
        with pytest.raises(TypeError):
            MessageEmbedder()  # Should require encoder parameter

    def test_preprocess_text_html_removal(self, mock_encoder):
        """Test text preprocessing removes HTML tags."""
        embedder = MessageEmbedder(encoder=mock_encoder)
        
        html_text = "<b>Bold text</b> and <i>italic text</i>"
        cleaned = embedder.preprocess_text(html_text)
        assert cleaned == "Bold text and italic text"

    def test_preprocess_text_emoji_removal(self, mock_encoder):
        """Test text preprocessing handles emojis."""
        embedder = MessageEmbedder(encoder=mock_encoder)
        
        emoji_text = "Hello 😊 world 🌍!"
        cleaned = embedder.preprocess_text(emoji_text)
        # Emojis should be removed
        assert "😊" not in cleaned
        assert "🌍" not in cleaned
        assert "Hello" in cleaned
        assert "world" in cleaned

    def test_preprocess_text_handles_edge_cases(self, mock_encoder):
        """Test text preprocessing edge cases."""
        embedder = MessageEmbedder(encoder=mock_encoder)
        
        # Empty text
        assert embedder.preprocess_text("") == ""
        
        # Only HTML tags
        assert embedder.preprocess_text("<b></b>").strip() == ""
        
        # Only emojis
        result = embedder.preprocess_text("😊😊😊")
        assert result.strip() == ""
        
        # Whitespace normalization
        assert embedder.preprocess_text("  multiple    spaces  ").strip() == "multiple spaces"

    def test_embed_message_success(self, mock_encoder, sample_message):
        """Test successful embedding of a single message."""
        embedder = MessageEmbedder(encoder=mock_encoder)
        
        embedding = embedder.embed_message(sample_message)
        
        # Check that encoder was called with preprocessed text
        mock_encoder.encode.assert_called_once()
        called_text = mock_encoder.encode.call_args[0][0]
        
        # Preprocessed text should not contain HTML tags
        assert "<b>" not in called_text
        assert "<i>" not in called_text
        
        # Check embedding result
        assert embedding.message_id == sample_message.id
        assert len(embedding.vector) == 768
        assert embedding.original_text == sample_message.content
        assert embedding.preprocessed_text == called_text

    def test_embed_batch_success(self, mock_encoder):
        """Test successful batch embedding of multiple messages."""
        embedder = MessageEmbedder(encoder=mock_encoder)
        
        messages = [
            Message(
                id=f"msg_{i}",
                content=f"<p>Message {i} content</p>",
                timestamp=datetime(2023, 1, 1, 12, i, tzinfo=timezone.utc),
                author="TestUser",
                message_type=MessageType.USER
            )
            for i in range(2)
        ]
        
        embeddings = embedder.embed_batch(messages)
        
        # Check that encoder was called with batch
        mock_encoder.encode_batch.assert_called_once()
        
        # Check results
        assert len(embeddings) == 2
        for i, embedding in enumerate(embeddings):
            assert embedding.message_id == f"msg_{i}"
            assert len(embedding.vector) == 768
            assert "<p>" not in embedding.preprocessed_text

    def test_embed_empty_message_content(self, mock_encoder):
        """Test handling of messages with empty content."""
        embedder = MessageEmbedder(encoder=mock_encoder)
        
        empty_message = Message(
            id="empty_msg",
            content="",
            timestamp=datetime(2023, 1, 1, 12, 0, tzinfo=timezone.utc),
            author="TestUser",
            message_type=MessageType.USER
        )
        
        with pytest.raises(ValueError, match="Empty message content"):
            embedder.embed_message(empty_message)

    def test_embed_message_with_only_html(self, mock_encoder):
        """Test handling of messages that become empty after preprocessing."""
        embedder = MessageEmbedder(encoder=mock_encoder)
        
        html_only_message = Message(
            id="html_msg",
            content="<br><div></div><span></span>",
            timestamp=datetime(2023, 1, 1, 12, 0, tzinfo=timezone.utc),
            author="TestUser",
            message_type=MessageType.USER
        )
        
        with pytest.raises(ValueError, match="Empty message content after preprocessing"):
            embedder.embed_message(html_only_message)

    def test_batch_processing_efficiency(self, mock_encoder):
        """Test that batch processing calls encoder batch method."""
        embedder = MessageEmbedder(encoder=mock_encoder)
        
        messages = [
            Message(
                id=f"msg_{i}",
                content=f"Message {i}",
                timestamp=datetime(2023, 1, 1, 12, i, tzinfo=timezone.utc),
                author="TestUser",
                message_type=MessageType.USER
            )
            for i in range(5)
        ]
        
        embeddings = embedder.embed_batch(messages)
        
        # Should call batch method once, not individual encode multiple times
        mock_encoder.encode_batch.assert_called_once()
        mock_encoder.encode.assert_not_called()
        
        assert len(embeddings) == 5

    def test_integration_with_message_vector(self, mock_encoder, sample_message):
        """Test integration with existing MessageVector format."""
        embedder = MessageEmbedder(encoder=mock_encoder)
        embedding = embedder.embed_message(sample_message)
        
        # Should be able to convert to MessageVector format
        message_vector = embedding.to_message_vector()
        
        assert message_vector.message_id == sample_message.id
        assert len(message_vector.vector_embedding) == 768

    def test_error_handling_with_invalid_message(self, mock_encoder):
        """Test error handling with invalid message input."""
        embedder = MessageEmbedder(encoder=mock_encoder)
        
        with pytest.raises(TypeError):
            embedder.embed_message("not a message")

    def test_encoder_error_propagation(self, mock_encoder, sample_message):
        """Test that encoder errors are properly propagated."""
        embedder = MessageEmbedder(encoder=mock_encoder)
        
        # Mock encoder to raise an error
        mock_encoder.encode.side_effect = RuntimeError("Encoder failed")
        
        with pytest.raises(RuntimeError, match="Encoder failed"):
            embedder.embed_message(sample_message)

    def test_embed_batch_with_empty_list(self, mock_encoder):
        """Test batch embedding with empty message list."""
        embedder = MessageEmbedder(encoder=mock_encoder)
        
        embeddings = embedder.embed_batch([])
        
        assert embeddings == []
        mock_encoder.encode_batch.assert_not_called()

    def test_embed_batch_invalid_message_type(self, mock_encoder):
        """Test batch embedding with invalid message type."""
        embedder = MessageEmbedder(encoder=mock_encoder)
        
        with pytest.raises(TypeError):
            embedder.embed_batch(["not", "messages"])

    def test_numpy_array_conversion(self, mock_encoder, sample_message):
        """Test proper conversion of numpy arrays to lists."""
        embedder = MessageEmbedder(encoder=mock_encoder)
        
        # Ensure encoder returns numpy array
        mock_encoder.encode.return_value = np.array([0.5] * 768, dtype=np.float32)
        
        embedding = embedder.embed_message(sample_message)
        
        assert isinstance(embedding.vector, list)
        assert len(embedding.vector) == 768
        assert all(isinstance(x, float) for x in embedding.vector)
        assert embedding.vector[0] == 0.5

    def test_embed_batch_with_empty_content_messages_graceful_handling(self, mock_encoder):
        """Test that batch embedding gracefully handles messages with empty content after preprocessing."""
        embedder = MessageEmbedder(encoder=mock_encoder)
        
        messages = [
            Message(
                id="valid_msg",
                content="This is valid content",
                timestamp=datetime(2023, 1, 1, 12, 0, tzinfo=timezone.utc),
                author="TestUser",
                message_type=MessageType.USER
            ),
            Message(
                id="empty_after_preprocessing",
                content="<br><div></div><span></span>",  # Only HTML, empty after preprocessing
                timestamp=datetime(2023, 1, 1, 12, 1, tzinfo=timezone.utc),
                author="TestUser",
                message_type=MessageType.USER
            ),
            Message(
                id="emoji_only",
                content="😊😊😊",  # Only emojis, empty after preprocessing
                timestamp=datetime(2023, 1, 1, 12, 2, tzinfo=timezone.utc),
                author="TestUser",
                message_type=MessageType.USER
            ),
            Message(
                id="another_valid_msg",
                content="Another valid message",
                timestamp=datetime(2023, 1, 1, 12, 3, tzinfo=timezone.utc),
                author="TestUser",
                message_type=MessageType.USER
            )
        ]
        
        # This should not raise an exception, but skip empty messages
        embeddings = embedder.embed_batch(messages)
        
        # Should only process valid messages
        assert len(embeddings) == 2
        assert embeddings[0].message_id == "valid_msg"
        assert embeddings[1].message_id == "another_valid_msg"

    def test_embed_batch_with_mixed_content_statistics(self, mock_encoder):
        """Test that batch embedding provides statistics about skipped messages."""
        embedder = MessageEmbedder(encoder=mock_encoder)
        
        valid_messages = [
            Message(
                id=f"valid_msg_{i}",
                content=f"Valid content {i}",
                timestamp=datetime(2023, 1, 1, 12, i, tzinfo=timezone.utc),
                author="TestUser",
                message_type=MessageType.USER
            )
            for i in range(3)
        ]
        
        empty_messages = [
            Message(
                id=f"empty_msg_{i}",
                content="<br>" * i,  # Only HTML
                timestamp=datetime(2023, 1, 1, 12, 10 + i, tzinfo=timezone.utc),
                author="TestUser",
                message_type=MessageType.USER
            )
            for i in range(2)
        ]
        
        all_messages = valid_messages + empty_messages
        
        # This should process successfully
        embeddings = embedder.embed_batch(all_messages)
        
        # Should only have embeddings for valid messages
        assert len(embeddings) == 3
        
        # Should be able to get processing statistics
        assert hasattr(embedder, '_last_batch_stats')
        stats = embedder._last_batch_stats
        assert stats['total_input'] == 5
        assert stats['processed'] == 3
        assert stats['skipped'] == 2