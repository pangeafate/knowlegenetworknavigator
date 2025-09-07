"""
Tests for Thread Context Embedder - SP_004

Following TDD principles: tests are written first to drive implementation
of thread-level embedding generation with participant contribution weighting.
"""
import pytest
from datetime import datetime, timezone
from typing import List, Dict
from unittest.mock import Mock, MagicMock
import numpy as np

from src.domain.entities.chat_session import ChatSession
from src.domain.entities.message import Message
from src.domain.enums.message_type import MessageType


class TestThreadEmbedding:
    """Test the ThreadEmbedding dataclass with proper validation."""
    
    def test_thread_embedding_creation_valid_data(self):
        """ThreadEmbedding should be created with valid data."""
        from src.infrastructure.embeddings.generators.thread_embedding import ThreadEmbedding
        
        vector = [0.1] * 768  # 768-dimensional vector
        participant_weights = {"user1": 0.6, "user2": 0.4}
        
        embedding = ThreadEmbedding(
            thread_id="thread_123",
            thread_summary="A discussion about machine learning techniques",
            participant_weights=participant_weights,
            message_count=25,
            vector=vector,
            chat_session_name="AI Research Group"
        )
        
        assert embedding.thread_id == "thread_123"
        assert embedding.thread_summary == "A discussion about machine learning techniques"
        assert embedding.participant_weights == participant_weights
        assert embedding.message_count == 25
        assert len(embedding.vector) == 768
        assert embedding.chat_session_name == "AI Research Group"
    
    def test_thread_embedding_empty_thread_id_raises_error(self):
        """ThreadEmbedding should raise error for empty thread_id."""
        from src.infrastructure.embeddings.generators.thread_embedding import ThreadEmbedding
        
        with pytest.raises(ValueError, match="Thread ID cannot be empty"):
            ThreadEmbedding(
                thread_id="",
                thread_summary="Valid summary",
                participant_weights={"user1": 1.0},
                message_count=1,
                vector=[0.1] * 768,
                chat_session_name="Valid Chat"
            )
    
    def test_thread_embedding_invalid_vector_dimension(self):
        """ThreadEmbedding should validate vector dimension."""
        from src.infrastructure.embeddings.generators.thread_embedding import ThreadEmbedding
        
        with pytest.raises(ValueError, match="Vector must be 768-dimensional"):
            ThreadEmbedding(
                thread_id="thread_123",
                thread_summary="Valid summary",
                participant_weights={"user1": 1.0},
                message_count=1,
                vector=[0.1] * 512,  # Wrong dimension
                chat_session_name="Valid Chat"
            )
    
    def test_thread_embedding_negative_message_count(self):
        """ThreadEmbedding should reject negative message count."""
        from src.infrastructure.embeddings.generators.thread_embedding import ThreadEmbedding
        
        with pytest.raises(ValueError, match="Message count must be positive"):
            ThreadEmbedding(
                thread_id="thread_123",
                thread_summary="Valid summary",
                participant_weights={"user1": 1.0},
                message_count=-1,
                vector=[0.1] * 768,
                chat_session_name="Valid Chat"
            )
    
    def test_thread_embedding_to_thread_vector(self):
        """ThreadEmbedding should convert to ThreadVector for storage."""
        from src.infrastructure.embeddings.generators.thread_embedding import ThreadEmbedding
        
        vector = [0.1] * 768
        participant_weights = {"user1": 0.7, "user2": 0.3}
        
        embedding = ThreadEmbedding(
            thread_id="thread_123",
            thread_summary="Discussion about Python best practices",
            participant_weights=participant_weights,
            message_count=15,
            vector=vector,
            chat_session_name="Python Developers"
        )
        
        thread_vector = embedding.to_thread_vector()
        
        assert thread_vector.thread_id == "thread_123"
        assert thread_vector.topic_summary == "Discussion about Python best practices"
        assert thread_vector.participants == ["user1", "user2"]
        assert thread_vector.message_count == 15
        assert thread_vector.vector_embedding == vector


class TestThreadEmbedder:
    """Test the ThreadEmbedder service class."""
    
    def test_thread_embedder_initialization_with_encoder(self):
        """ThreadEmbedder should initialize with LaBSE encoder dependency."""
        from src.infrastructure.embeddings.generators.thread_embedder import ThreadEmbedder
        
        mock_encoder = Mock()
        mock_encoder.encode.return_value = np.array([0.1] * 768)
        
        embedder = ThreadEmbedder(encoder=mock_encoder)
        
        assert embedder.encoder == mock_encoder
    
    def test_thread_embedder_initialization_without_encoder_raises_error(self):
        """ThreadEmbedder should require encoder dependency."""
        from src.infrastructure.embeddings.generators.thread_embedder import ThreadEmbedder
        
        with pytest.raises(TypeError):
            ThreadEmbedder()
    
    def test_create_thread_summary_basic_functionality(self):
        """create_thread_summary should generate conversation summary."""
        from src.infrastructure.embeddings.generators.thread_embedder import ThreadEmbedder
        
        mock_encoder = Mock()
        embedder = ThreadEmbedder(encoder=mock_encoder)
        
        messages = self._create_test_messages()
        
        summary = embedder.create_thread_summary(messages)
        
        assert isinstance(summary, str)
        assert len(summary) > 0
        assert "discussion" in summary.lower()
    
    def test_create_thread_summary_empty_messages(self):
        """create_thread_summary should handle empty message list."""
        from src.infrastructure.embeddings.generators.thread_embedder import ThreadEmbedder
        
        mock_encoder = Mock()
        embedder = ThreadEmbedder(encoder=mock_encoder)
        
        summary = embedder.create_thread_summary([])
        
        assert summary == "No messages in thread"
    
    def test_weight_participant_contributions_basic(self):
        """weight_participant_contributions should calculate engagement weights."""
        from src.infrastructure.embeddings.generators.thread_embedder import ThreadEmbedder
        
        mock_encoder = Mock()
        embedder = ThreadEmbedder(encoder=mock_encoder)
        
        messages = self._create_test_messages()
        
        weights = embedder.weight_participant_contributions(messages)
        
        assert isinstance(weights, dict)
        assert "alice" in weights
        assert "bob" in weights
        assert abs(sum(weights.values()) - 1.0) < 0.01  # Weights should sum to ~1.0
        assert all(0 <= w <= 1 for w in weights.values())  # All weights between 0 and 1
    
    def test_weight_participant_contributions_single_participant(self):
        """weight_participant_contributions should handle single participant."""
        from src.infrastructure.embeddings.generators.thread_embedder import ThreadEmbedder
        
        mock_encoder = Mock()
        embedder = ThreadEmbedder(encoder=mock_encoder)
        
        messages = [
            Message(
                id="msg1",
                content="Hello everyone",
                timestamp=datetime.now(timezone.utc),
                author="alice",
                message_type=MessageType.USER
            )
        ]
        
        weights = embedder.weight_participant_contributions(messages)
        
        assert weights == {"alice": 1.0}
    
    def test_embed_thread_full_workflow(self):
        """embed_thread should process ChatSession and Messages into ThreadEmbedding."""
        from src.infrastructure.embeddings.generators.thread_embedder import ThreadEmbedder
        
        mock_encoder = Mock()
        mock_vector = np.array([0.2] * 768)
        mock_encoder.encode.return_value = mock_vector
        
        embedder = ThreadEmbedder(encoder=mock_encoder)
        
        chat_session = self._create_test_chat_session()
        messages = self._create_test_messages()
        
        result = embedder.embed_thread(chat_session, messages)
        
        # Verify result structure
        assert hasattr(result, 'thread_id')
        assert hasattr(result, 'thread_summary') 
        assert hasattr(result, 'participant_weights')
        assert hasattr(result, 'message_count')
        assert hasattr(result, 'vector')
        assert hasattr(result, 'chat_session_name')
        
        # Verify data integrity
        assert result.message_count == len(messages)
        assert result.chat_session_name == chat_session.chat_name
        assert len(result.vector) == 768
        assert "alice" in result.participant_weights
        assert "bob" in result.participant_weights
        
        # Verify encoder was called
        mock_encoder.encode.assert_called_once()
    
    def test_embed_thread_empty_messages_raises_error(self):
        """embed_thread should raise error for empty message list."""
        from src.infrastructure.embeddings.generators.thread_embedder import ThreadEmbedder
        
        mock_encoder = Mock()
        embedder = ThreadEmbedder(encoder=mock_encoder)
        
        chat_session = self._create_test_chat_session()
        
        with pytest.raises(ValueError, match="Messages list cannot be empty"):
            embedder.embed_thread(chat_session, [])
    
    def test_embed_thread_invalid_chat_session_raises_error(self):
        """embed_thread should validate ChatSession parameter."""
        from src.infrastructure.embeddings.generators.thread_embedder import ThreadEmbedder
        
        mock_encoder = Mock()
        embedder = ThreadEmbedder(encoder=mock_encoder)
        
        messages = self._create_test_messages()
        
        with pytest.raises(TypeError, match="Expected ChatSession instance"):
            embedder.embed_thread("invalid_session", messages)
    
    # Helper methods for creating test data
    def _create_test_messages(self) -> List[Message]:
        """Create test messages for testing."""
        return [
            Message(
                id="msg1",
                content="Hello everyone, let's discuss machine learning",
                timestamp=datetime(2023, 1, 1, 10, 0, 0, tzinfo=timezone.utc),
                author="alice",
                message_type=MessageType.USER
            ),
            Message(
                id="msg2", 
                content="Great topic! I think neural networks are fascinating",
                timestamp=datetime(2023, 1, 1, 10, 5, 0, tzinfo=timezone.utc),
                author="bob",
                message_type=MessageType.USER,
                reply_to_id="msg1"
            ),
            Message(
                id="msg3",
                content="Agreed! What about deep learning frameworks?",
                timestamp=datetime(2023, 1, 1, 10, 10, 0, tzinfo=timezone.utc),
                author="alice",
                message_type=MessageType.USER,
                reply_to_id="msg2"
            )
        ]
    
    def _create_test_chat_session(self) -> ChatSession:
        """Create test ChatSession for testing."""
        return ChatSession(
            chat_name="AI Research Group",
            start_date=datetime(2023, 1, 1, 9, 0, 0, tzinfo=timezone.utc),
            end_date=datetime(2023, 1, 1, 18, 0, 0, tzinfo=timezone.utc),
            participants={"alice", "bob"},
            message_count=3,
            description="Discussion about AI and machine learning"
        )