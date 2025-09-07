"""
Tests for EmbeddingService - main orchestration service for embedding pipeline.

Following TDD principles with comprehensive test coverage for the main 
orchestration service that coordinates the entire embedding pipeline.
"""
import pytest
from unittest.mock import Mock, MagicMock, patch, call
from datetime import datetime, timezone
from typing import List

from src.application.services.embedding_service import EmbeddingService
from src.application.services.embedding_models import EmbeddingResult, QualityReport
from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession
from src.domain.enums.message_type import MessageType
from src.infrastructure.embeddings.generators.message_embedding import MessageEmbedding
from src.infrastructure.embeddings.generators.profile_models import PersonProfile


class TestEmbeddingService:
    """Test suite for EmbeddingService orchestration functionality."""

    @pytest.fixture
    def mock_message_embedder(self):
        """Mock MessageEmbedder dependency."""
        return Mock()
    
    @pytest.fixture
    def mock_profile_builder(self):
        """Mock ProfileBuilder dependency.""" 
        return Mock()
    
    @pytest.fixture
    def mock_vector_repository(self):
        """Mock VectorRepository dependency."""
        return Mock()
    
    @pytest.fixture
    def mock_collection_manager(self):
        """Mock CollectionManager dependency."""
        return Mock()

    @pytest.fixture
    def embedding_service(self, mock_message_embedder, mock_profile_builder, 
                         mock_vector_repository, mock_collection_manager):
        """Create EmbeddingService with mocked dependencies."""
        return EmbeddingService(
            message_embedder=mock_message_embedder,
            profile_builder=mock_profile_builder,
            vector_repository=mock_vector_repository,
            collection_manager=mock_collection_manager
        )

    @pytest.fixture
    def sample_messages(self):
        """Create sample Message objects for testing."""
        return [
            Message(
                id="msg_1",
                content="Hello world, this is a test message",
                timestamp=datetime(2023, 1, 1, tzinfo=timezone.utc),
                author="user1",
                message_type=MessageType.USER
            ),
            Message(
                id="msg_2", 
                content="Another message with different content",
                timestamp=datetime(2023, 1, 2, tzinfo=timezone.utc),
                author="user2",
                message_type=MessageType.USER
            )
        ]

    @pytest.fixture
    def sample_persons(self):
        """Create sample Person objects for testing."""
        return [
            Person(
                name="User One",
                user_id="user1",
                first_seen=datetime(2023, 1, 1, tzinfo=timezone.utc),
                last_seen=datetime(2023, 1, 10, tzinfo=timezone.utc),
                message_count=5
            ),
            Person(
                name="User Two", 
                user_id="user2",
                first_seen=datetime(2023, 1, 2, tzinfo=timezone.utc),
                last_seen=datetime(2023, 1, 15, tzinfo=timezone.utc),
                message_count=3
            )
        ]

    @pytest.fixture
    def sample_sessions(self):
        """Create sample ChatSession objects for testing."""
        return [
            ChatSession(
                chat_name="Test Chat",
                start_date=datetime(2023, 1, 1, tzinfo=timezone.utc),
                end_date=datetime(2023, 1, 15, tzinfo=timezone.utc),
                participants={"user1", "user2"},
                message_count=8
            )
        ]

    def test_service_initialization_and_orchestration(self, embedding_service, sample_messages, sample_persons, sample_sessions):
        """Test service initialization and end-to-end orchestration."""
        # Test initialization
        assert embedding_service.message_embedder is not None
        assert embedding_service.profile_builder is not None
        assert embedding_service.vector_repository is not None
        assert embedding_service.collection_manager is not None

        # Test end-to-end orchestration
        mock_message_embeddings = [
            MessageEmbedding(
                message_id="msg_1",
                vector=[0.1] * 768,
                preprocessed_text="hello world test message",
                original_text="Hello world, this is a test message"
            )
        ]
        
        mock_person_profiles = [
            PersonProfile(
                person_id="user1",
                name="User One",
                expertise_areas=["general"],
                expertise_scores={"general": 0.8},
                aggregated_embedding=[0.2] * 768,
                activity_weight=0.7,
                message_count=1,
                recency_score=0.9
            )
        ]

        embedding_service.process_message_embeddings = Mock(return_value=mock_message_embeddings)
        embedding_service.process_person_profiles = Mock(return_value=mock_person_profiles)

        result = embedding_service.generate_all_embeddings(
            messages=sample_messages,
            persons=sample_persons,
            sessions=sample_sessions
        )

        assert isinstance(result, EmbeddingResult)
        assert len(result.message_embeddings) == 1
        assert len(result.person_profiles) == 1
        assert result.quality_report.successful == 2  # 1 message + 1 profile embedding

    @pytest.mark.parametrize("processing_type,test_setup,expected_result", [
        (
            "message_embeddings",
            {
                "mock_embeddings": [
                    MessageEmbedding(
                        message_id="msg_1",
                        vector=[0.1] * 768,
                        preprocessed_text="hello world test message",
                        original_text="Hello world, this is a test message"
                    ),
                    MessageEmbedding(
                        message_id="msg_2",
                        vector=[0.2] * 768,
                        preprocessed_text="another message different content",
                        original_text="Another message with different content"
                    )
                ]
            },
            {"result_type": list, "result_length": 2, "element_type": MessageEmbedding}
        ),
        (
            "person_profiles",
            {
                "mock_embeddings": [
                    MessageEmbedding(
                        message_id="msg_1",
                        vector=[0.1] * 768,
                        preprocessed_text="test message from user1",
                        original_text="test message from user1"
                    )
                ],
                "mock_profiles": [
                    PersonProfile(
                        person_id="user1",
                        name="User One",
                        expertise_areas=["general"],
                        expertise_scores={"general": 0.8},
                        aggregated_embedding=[0.1] * 768,
                        activity_weight=0.7,
                        message_count=1,
                        recency_score=0.9
                    )
                ]
            },
            {"result_type": list, "result_length": 1, "element_type": PersonProfile}
        )
    ])
    def test_processing_operations(self, processing_type, test_setup, expected_result, embedding_service, sample_messages, sample_persons):
        """Test message embedding and person profile processing operations."""
        if processing_type == "message_embeddings":
            embedding_service.message_embedder.embed_batch.return_value = test_setup["mock_embeddings"]
            result = embedding_service.process_message_embeddings(sample_messages)
            
            assert isinstance(result, expected_result["result_type"])
            assert len(result) == len(sample_messages)
            assert all(isinstance(emb, expected_result["element_type"]) for emb in result)
            
        elif processing_type == "person_profiles":
            def build_profile_side_effect(person, embeddings):
                return test_setup["mock_profiles"][0] if person.user_id == "user1" else None
                
            embedding_service.profile_builder.build_profile.side_effect = build_profile_side_effect
            result = embedding_service.process_person_profiles(sample_persons[:1], test_setup["mock_embeddings"])
            
            assert isinstance(result, expected_result["result_type"])
            assert len(result) == expected_result["result_length"]
            assert all(isinstance(profile, expected_result["element_type"]) for profile in result)

    def test_quality_validation_and_error_handling(self, embedding_service):
        """Test quality validation and error handling scenarios."""
        # Test quality validation
        embeddings = [[0.1] * 768, [0.2] * 768]
        result = embedding_service._quality_validator.validate_embedding_quality(embeddings)
        assert isinstance(result, QualityReport)
        assert result.total_processed == 2
        
        # Test error handling for empty messages
        with pytest.raises(ValueError, match="Must provide at least one message"):
            embedding_service.process_message_embeddings([])
            
        # Test error handling for invalid message type
        invalid_messages = ["not a message object"]
        with pytest.raises(TypeError, match="Expected Message instance"):
            embedding_service.process_message_embeddings(invalid_messages)

    def test_monitoring_and_optimization(self, embedding_service, sample_messages):
        """Test progress reporting, performance monitoring, and batch optimization."""
        # Setup mock embeddings
        mock_embeddings = [
            MessageEmbedding(
                message_id="msg_1",
                vector=[0.1] * 768,
                preprocessed_text="test",
                original_text="test"
            )
        ]
        embedding_service.message_embedder.embed_batch.return_value = mock_embeddings
        
        # Test progress reporting
        with patch('src.application.services.embedding_service.logger') as mock_logger:
            embedding_service.process_message_embeddings(sample_messages)
            # Should log progress information
            mock_logger.info.assert_called()
        
        # Test performance monitoring
        result = embedding_service.process_message_embeddings(sample_messages)
        # Should capture performance metrics
        assert hasattr(embedding_service, '_last_processing_time')
        
        # Test batch processing optimization
        embedding_service.message_embedder.embed_message = Mock()
        embedding_service.process_message_embeddings(sample_messages)
        
        # Should use batch processing, not individual calls
        embedding_service.message_embedder.embed_batch.assert_called()
        embedding_service.message_embedder.embed_message.assert_not_called()