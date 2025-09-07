"""
Test suite for DataTransformer component.

Following TDD principles, this test suite defines the expected behavior
of the data transformation layer that maps domain entities to database formats.
"""
import pytest
from datetime import datetime, timezone
from typing import List, Dict
from unittest.mock import Mock

from src.domain.entities.message import Message  
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession
from src.domain.enums.message_type import MessageType
from src.infrastructure.databases.neo4j.node_models import PersonNode, MessageNode, ThreadNode
from src.infrastructure.databases.qdrant.vector_models import MessageVector, PersonVector
from src.infrastructure.importers.data_transformer import DataTransformer


class TestDataTransformerBasic:
    """Test basic data transformer functionality."""

    @pytest.fixture
    def sample_message(self) -> Message:
        """Create a sample domain Message for testing."""
        return Message(
            id="msg_001",
            content="Hello world test message",
            timestamp=datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
            author="user_123",
            message_type=MessageType.USER,
            reply_to_id=None,
            thread_id="thread_001"
        )

    @pytest.fixture  
    def sample_person(self) -> Person:
        """Create a sample domain Person for testing."""
        return Person(
            name="John Doe",
            user_id="user_123",
            first_seen=datetime(2024, 12, 1, tzinfo=timezone.utc),
            last_seen=datetime(2025, 1, 1, tzinfo=timezone.utc),
            message_count=42
        )

    @pytest.fixture
    def sample_chat_session(self) -> ChatSession:
        """Create a sample domain ChatSession for testing."""
        return ChatSession(
            chat_name="Test Chat",
            start_date=datetime(2024, 12, 1, tzinfo=timezone.utc),
            end_date=datetime(2025, 1, 1, tzinfo=timezone.utc),
            participants={"user_123", "user_456"},
            message_count=100,
            description="Test conversation"
        )

    def test_transformer_initialization(self):
        """Test that DataTransformer can be instantiated."""
        transformer = DataTransformer()
        assert transformer is not None

    def test_transform_message_to_message_node(self, sample_message):
        """Test transformation of domain Message to Neo4j MessageNode."""
        transformer = DataTransformer()
        
        result = transformer.message_to_node(sample_message)
        
        assert isinstance(result, MessageNode)
        assert result.id == sample_message.id
        assert result.content == sample_message.content
        assert result.timestamp == sample_message.timestamp
        assert result.type == sample_message.message_type.value
        assert result.language == "en"  # English language detection

    def test_transform_person_to_person_node(self, sample_person):
        """Test transformation of domain Person to Neo4j PersonNode."""
        transformer = DataTransformer()
        
        result = transformer.person_to_node(sample_person)
        
        assert isinstance(result, PersonNode)
        assert result.id == sample_person.user_id
        assert result.name == sample_person.name
        assert result.first_seen == sample_person.first_seen
        assert result.last_seen == sample_person.last_seen
        assert result.message_count == sample_person.message_count

    def test_transform_chat_session_to_thread_node(self, sample_chat_session):
        """Test transformation of domain ChatSession to Neo4j ThreadNode."""
        transformer = DataTransformer()
        
        result = transformer.chat_session_to_thread_node(sample_chat_session)
        
        assert isinstance(result, ThreadNode)
        assert result.id.startswith("thread_")
        assert result.started_at == sample_chat_session.start_date
        assert result.last_activity == sample_chat_session.end_date
        assert result.participant_count == len(sample_chat_session.participants)
        assert result.message_count == sample_chat_session.message_count


class TestDataTransformerVectorMapping:
    """Test vector transformation functionality."""

    @pytest.fixture
    def transformer(self) -> DataTransformer:
        """Create DataTransformer instance for testing."""
        return DataTransformer()

    def test_message_to_message_vector(self, transformer):
        """Test transformation of Message to MessageVector with placeholder embedding."""
        message = Message(
            id="msg_002", 
            content="Test message for vector transformation",
            timestamp=datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
            author="user_456",
            message_type=MessageType.USER,
            thread_id="thread_002"
        )
        
        result = transformer.message_to_vector(message)
        
        assert isinstance(result, MessageVector)
        assert result.message_id == message.id
        assert result.author == message.author
        assert result.content == message.content
        assert result.timestamp == message.timestamp
        assert result.thread_id == message.thread_id
        assert len(result.vector_embedding) == 768
        assert all(x == 0.0 for x in result.vector_embedding)  # Placeholder zeros

    def test_person_to_person_vector(self, transformer):
        """Test transformation of Person to PersonVector with placeholder embedding."""
        person = Person(
            name="Alice Smith",
            user_id="user_789",
            first_seen=datetime(2024, 6, 1, tzinfo=timezone.utc),
            last_seen=datetime(2025, 1, 1, tzinfo=timezone.utc),
            message_count=156
        )
        
        result = transformer.person_to_vector(person)
        
        assert isinstance(result, PersonVector)
        assert result.person_id == person.user_id
        assert result.name == person.name
        assert result.message_count == person.message_count
        assert result.expertise_areas == []  # Placeholder empty list
        assert len(result.vector_embedding) == 768
        assert all(x == 0.0 for x in result.vector_embedding)  # Placeholder zeros


class TestDataTransformerBatch:
    """Test batch transformation operations."""

    @pytest.fixture
    def sample_messages(self) -> List[Message]:
        """Create list of sample messages for batch testing."""
        return [
            Message(
                id=f"msg_{i:03d}",
                content=f"Test message {i}",
                timestamp=datetime(2025, 1, 1, 12, i, 0, tzinfo=timezone.utc),
                author=f"user_{i % 3}",
                message_type=MessageType.USER,
                thread_id="thread_batch"
            )
            for i in range(5)
        ]

    def test_batch_transform_messages_to_nodes(self, sample_messages):
        """Test batch transformation of messages to Neo4j nodes."""
        transformer = DataTransformer()
        
        results = transformer.batch_messages_to_nodes(sample_messages)
        
        assert len(results) == len(sample_messages)
        assert all(isinstance(node, MessageNode) for node in results)
        assert results[0].id == "msg_000"
        assert results[4].id == "msg_004"

    def test_batch_transform_messages_to_vectors(self, sample_messages):
        """Test batch transformation of messages to vectors."""
        transformer = DataTransformer()
        
        results = transformer.batch_messages_to_vectors(sample_messages)
        
        assert len(results) == len(sample_messages)
        assert all(isinstance(vector, MessageVector) for vector in results)
        assert all(len(v.vector_embedding) == 768 for v in results)


class TestDataTransformerErrorHandling:
    """Test error handling and edge cases."""

    def test_transform_message_with_missing_thread_id(self):
        """Test handling of message without thread_id."""
        message = Message(
            id="msg_no_thread",
            content="Message without thread",
            timestamp=datetime.now(timezone.utc),
            author="user_test",
            message_type=MessageType.USER,
            thread_id=None
        )
        
        transformer = DataTransformer()
        
        with pytest.raises(ValueError, match="Message must have thread_id"):
            transformer.message_to_vector(message)

    def test_transform_empty_batch_returns_empty_list(self):
        """Test that empty batch returns empty list."""
        transformer = DataTransformer()
        
        result = transformer.batch_messages_to_nodes([])
        
        assert result == []

    def test_transform_invalid_message_raises_error(self):
        """Test that invalid input raises appropriate error."""
        transformer = DataTransformer()
        
        with pytest.raises(AttributeError):
            transformer.message_to_node(None)


class TestDataTransformerLanguageDetection:
    """Test language detection functionality."""

    def test_detect_russian_content(self):
        """Test detection of Russian language content."""
        message = Message(
            id="msg_ru",
            content="Привет мир, это тестовое сообщение",
            timestamp=datetime.now(timezone.utc),
            author="user_ru",
            message_type=MessageType.USER,
            thread_id="thread_ru"
        )
        
        transformer = DataTransformer()
        result = transformer.message_to_node(message)
        
        assert result.language == "ru"

    def test_detect_english_content(self):
        """Test detection of English language content.""" 
        message = Message(
            id="msg_en",
            content="Hello world, this is a test message",
            timestamp=datetime.now(timezone.utc),
            author="user_en",
            message_type=MessageType.USER,
            thread_id="thread_en"
        )
        
        transformer = DataTransformer()
        result = transformer.message_to_node(message)
        
        assert result.language == "en"