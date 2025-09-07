"""
Unit tests for Qdrant vector models.

This module tests the vector data models for Qdrant operations,
following TDD principles.
"""
import pytest
from datetime import datetime
from typing import List, Dict, Any
import numpy as np

from src.infrastructure.databases.qdrant.vector_models import (
    VectorRecord,
    MessageVector,
    PersonVector,
    ThreadVector,
    VectorPayload
)


class TestVectorPayload:
    """Test cases for VectorPayload base class."""

    def test_vector_payload_creation(self):
        """Test VectorPayload creation with basic data."""
        payload = VectorPayload(
            data={"id": "test_1", "name": "Test Item"},
            metadata={"source": "test", "timestamp": 1234567890}
        )
        
        assert payload.data["id"] == "test_1"
        assert payload.metadata["source"] == "test"

    def test_vector_payload_to_dict(self):
        """Test VectorPayload serialization to dictionary."""
        payload = VectorPayload(
            data={"content": "test content"},
            metadata={"created_at": datetime(2023, 1, 1)}
        )
        
        result = payload.to_dict()
        
        assert "content" in result
        assert result["content"] == "test content"
        # Metadata should be merged into the main dict
        assert "created_at" in result

    def test_vector_payload_from_dict(self):
        """Test VectorPayload creation from dictionary."""
        data = {
            "id": "test_123",
            "content": "test content",
            "timestamp": 1234567890
        }
        
        payload = VectorPayload.from_dict(data)
        
        assert payload.data["id"] == "test_123"
        assert payload.data["content"] == "test content"

    def test_vector_payload_validation_empty_data(self):
        """Test VectorPayload validation with empty data."""
        with pytest.raises(ValueError):
            VectorPayload(data={})


class TestVectorRecord:
    """Test cases for VectorRecord."""

    def test_vector_record_creation(self):
        """Test VectorRecord creation with valid parameters."""
        vector = np.random.rand(768).tolist()
        payload = VectorPayload(data={"id": "test_1"})
        
        record = VectorRecord(
            id="test_1",
            vector=vector,
            payload=payload
        )
        
        assert record.id == "test_1"
        assert len(record.vector) == 768
        assert record.payload.data["id"] == "test_1"

    def test_vector_record_validation_invalid_id(self):
        """Test VectorRecord validation with invalid ID."""
        vector = np.random.rand(768).tolist()
        payload = VectorPayload(data={"content": "test"})
        
        with pytest.raises(ValueError):
            VectorRecord(id="", vector=vector, payload=payload)

    def test_vector_record_validation_invalid_vector_size(self):
        """Test VectorRecord validation with wrong vector size."""
        vector = [0.1, 0.2, 0.3]  # Wrong size
        payload = VectorPayload(data={"id": "test_1"})
        
        with pytest.raises(ValueError):
            VectorRecord(id="test_1", vector=vector, payload=payload)

    def test_vector_record_validation_invalid_vector_type(self):
        """Test VectorRecord validation with invalid vector type."""
        payload = VectorPayload(data={"id": "test_1"})
        
        with pytest.raises(ValueError):
            VectorRecord(id="test_1", vector="not_a_vector", payload=payload)

    def test_vector_record_to_qdrant_format(self):
        """Test conversion to Qdrant point format."""
        vector = np.random.rand(768).tolist()
        payload = VectorPayload(data={"content": "test content"})
        
        record = VectorRecord(
            id="test_1",
            vector=vector,
            payload=payload
        )
        
        qdrant_point = record.to_qdrant_point()
        
        assert qdrant_point.id == "test_1"
        assert len(qdrant_point.vector) == 768
        assert qdrant_point.payload["content"] == "test content"


class TestMessageVector:
    """Test cases for MessageVector."""

    def test_message_vector_creation(self):
        """Test MessageVector creation with valid parameters."""
        vector = MessageVector(
            message_id="msg_123",
            author="john_doe",
            content="Hello world",
            timestamp=datetime(2023, 1, 1),
            thread_id="thread_1",
            vector_embedding=np.random.rand(768).tolist()
        )
        
        assert vector.message_id == "msg_123"
        assert vector.author == "john_doe"
        assert vector.content == "Hello world"
        assert vector.thread_id == "thread_1"
        assert len(vector.vector_embedding) == 768

    def test_message_vector_to_vector_record(self):
        """Test conversion to VectorRecord."""
        embedding = np.random.rand(768).tolist()
        
        vector = MessageVector(
            message_id="msg_123",
            author="john_doe",
            content="Hello world",
            timestamp=datetime(2023, 1, 1),
            thread_id="thread_1",
            vector_embedding=embedding
        )
        
        record = vector.to_vector_record()
        
        assert record.id == "msg_123"
        assert record.vector == embedding
        assert record.payload.data["author"] == "john_doe"
        assert record.payload.data["content_preview"] == "Hello world"[:100]

    def test_message_vector_validation_empty_message_id(self):
        """Test MessageVector validation with empty message ID."""
        with pytest.raises(ValueError):
            MessageVector(
                message_id="",
                author="john_doe",
                content="Hello",
                timestamp=datetime.now(),
                thread_id="thread_1",
                vector_embedding=[0.1] * 768
            )

    def test_message_vector_validation_empty_author(self):
        """Test MessageVector validation with empty author."""
        with pytest.raises(ValueError):
            MessageVector(
                message_id="msg_123",
                author="",
                content="Hello",
                timestamp=datetime.now(),
                thread_id="thread_1",
                vector_embedding=[0.1] * 768
            )


class TestPersonVector:
    """Test cases for PersonVector."""

    def test_person_vector_creation(self):
        """Test PersonVector creation with valid parameters."""
        vector = PersonVector(
            person_id="person_123",
            name="John Doe",
            message_count=42,
            expertise_areas=["python", "machine learning"],
            vector_embedding=np.random.rand(768).tolist()
        )
        
        assert vector.person_id == "person_123"
        assert vector.name == "John Doe"
        assert vector.message_count == 42
        assert "python" in vector.expertise_areas
        assert len(vector.vector_embedding) == 768

    def test_person_vector_to_vector_record(self):
        """Test conversion to VectorRecord."""
        embedding = np.random.rand(768).tolist()
        
        vector = PersonVector(
            person_id="person_123",
            name="John Doe",
            message_count=42,
            expertise_areas=["python", "ai"],
            vector_embedding=embedding
        )
        
        record = vector.to_vector_record()
        
        assert record.id == "person_123"
        assert record.vector == embedding
        assert record.payload.data["name"] == "John Doe"
        assert record.payload.data["message_count"] == 42
        assert record.payload.data["expertise_areas"] == ["python", "ai"]

    def test_person_vector_validation_negative_message_count(self):
        """Test PersonVector validation with negative message count."""
        with pytest.raises(ValueError):
            PersonVector(
                person_id="person_123",
                name="John Doe",
                message_count=-1,  # Invalid
                expertise_areas=["python"],
                vector_embedding=[0.1] * 768
            )


class TestThreadVector:
    """Test cases for ThreadVector."""

    def test_thread_vector_creation(self):
        """Test ThreadVector creation with valid parameters."""
        vector = ThreadVector(
            thread_id="thread_123",
            participants=["john_doe", "jane_smith"],
            message_count=15,
            topic_summary="Discussion about Python programming",
            vector_embedding=np.random.rand(768).tolist()
        )
        
        assert vector.thread_id == "thread_123"
        assert len(vector.participants) == 2
        assert vector.message_count == 15
        assert "Python" in vector.topic_summary
        assert len(vector.vector_embedding) == 768

    def test_thread_vector_to_vector_record(self):
        """Test conversion to VectorRecord."""
        embedding = np.random.rand(768).tolist()
        
        vector = ThreadVector(
            thread_id="thread_123",
            participants=["john_doe", "jane_smith"],
            message_count=15,
            topic_summary="Discussion about Python",
            vector_embedding=embedding
        )
        
        record = vector.to_vector_record()
        
        assert record.id == "thread_123"
        assert record.vector == embedding
        assert record.payload.data["participants"] == ["john_doe", "jane_smith"]
        assert record.payload.data["message_count"] == 15
        assert record.payload.data["topic_summary"] == "Discussion about Python"

    def test_thread_vector_validation_empty_participants(self):
        """Test ThreadVector validation with empty participants."""
        with pytest.raises(ValueError):
            ThreadVector(
                thread_id="thread_123",
                participants=[],  # Invalid
                message_count=5,
                topic_summary="Some topic",
                vector_embedding=[0.1] * 768
            )

    def test_thread_vector_validation_zero_message_count(self):
        """Test ThreadVector validation with zero message count."""
        with pytest.raises(ValueError):
            ThreadVector(
                thread_id="thread_123",
                participants=["user1"],
                message_count=0,  # Invalid
                topic_summary="Some topic",
                vector_embedding=[0.1] * 768
            )