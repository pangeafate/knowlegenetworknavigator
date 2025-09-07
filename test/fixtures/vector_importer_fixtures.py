"""
Shared fixtures for VectorImporter tests.

This module contains common fixtures, mock objects, and test data used across
all VectorImporter test modules to eliminate duplication and ensure consistency.
"""

import pytest
from datetime import datetime, timezone
from typing import List
from unittest.mock import Mock
import numpy as np

from src.infrastructure.databases.qdrant.vector_models import MessageVector, PersonVector, VectorRecord
from src.infrastructure.databases.qdrant.vector_repository import VectorRepository
from src.infrastructure.importers.vector_importer import VectorImporter, VectorImportResult


@pytest.fixture
def mock_repository() -> Mock:
    """Create a mock VectorRepository for testing."""
    mock = Mock(spec=VectorRepository)
    mock.create_collection.return_value = True
    mock.collection_exists.return_value = False
    mock.insert_vector.return_value = True
    mock.batch_insert_vectors.return_value = VectorImportResult(processed=10, failed=0, imported=10)
    mock.clear_collection.return_value = True
    mock.search_similar_messages.return_value = []
    mock.search_similar_persons.return_value = []
    return mock


@pytest.fixture
def vector_importer(mock_repository) -> VectorImporter:
    """Create VectorImporter with mocked repository."""
    return VectorImporter(repository=mock_repository)


@pytest.fixture
def sample_message_vectors() -> List[MessageVector]:
    """Create sample MessageVector list for testing."""
    return [
        MessageVector(
            id="msg_1",
            content="Test message content 1",
            embedding=np.random.rand(384).tolist(),
            message_type="TEXT",
            timestamp=datetime.now(timezone.utc).isoformat(),
            sender_id="person_1",
            chat_session_id="session_1",
            metadata={"source": "test"}
        ),
        MessageVector(
            id="msg_2", 
            content="Test message content 2",
            embedding=np.random.rand(384).tolist(),
            message_type="TEXT",
            timestamp=datetime.now(timezone.utc).isoformat(),
            sender_id="person_2",
            chat_session_id="session_1",
            metadata={"source": "test"}
        ),
        MessageVector(
            id="msg_3",
            content="Test message content 3",
            embedding=np.random.rand(384).tolist(),
            message_type="MEDIA",
            timestamp=datetime.now(timezone.utc).isoformat(),
            sender_id="person_1",
            chat_session_id="session_2",
            metadata={"source": "test"}
        )
    ]


@pytest.fixture
def sample_person_vectors() -> List[PersonVector]:
    """Create sample PersonVector list for testing."""
    return [
        PersonVector(
            id="person_1",
            name="John Doe",
            username="johndoe",
            bio="Software engineer with AI interests",
            embedding=np.random.rand(384).tolist(),
            created_at=datetime.now(timezone.utc).isoformat(),
            metadata={"expertise": ["AI", "Python"]}
        ),
        PersonVector(
            id="person_2",
            name="Jane Smith", 
            username="janesmith",
            bio="Data scientist and researcher",
            embedding=np.random.rand(384).tolist(),
            created_at=datetime.now(timezone.utc).isoformat(),
            metadata={"expertise": ["ML", "Statistics"]}
        ),
        PersonVector(
            id="person_3",
            name="Bob Johnson",
            username="bobjohnson",
            bio="Product manager focused on tech",
            embedding=np.random.rand(384).tolist(),
            created_at=datetime.now(timezone.utc).isoformat(),
            metadata={"expertise": ["Product", "Strategy"]}
        )
    ]


@pytest.fixture
def large_message_batch() -> List[MessageVector]:
    """Create a large batch of message vectors for testing."""
    return [
        MessageVector(
            id=f"large_msg_{i}",
            content=f"Large batch message content {i}",
            embedding=np.random.rand(384).tolist(),
            message_type="TEXT",
            timestamp=datetime.now(timezone.utc).isoformat(),
            sender_id=f"person_{i % 5 + 1}",
            chat_session_id=f"session_{i % 3 + 1}",
            metadata={"batch": "large", "index": i}
        )
        for i in range(50)
    ]


@pytest.fixture
def large_person_batch() -> List[PersonVector]:
    """Create a large batch of person vectors for testing."""
    return [
        PersonVector(
            id=f"large_person_{i}",
            name=f"Person {i}",
            username=f"person{i}",
            bio=f"Bio for person {i} in large batch test",
            embedding=np.random.rand(384).tolist(),
            created_at=datetime.now(timezone.utc).isoformat(),
            metadata={"batch": "large", "index": i}
        )
        for i in range(30)
    ]


@pytest.fixture
def valid_message_vector() -> MessageVector:
    """Create a single valid MessageVector for testing."""
    return MessageVector(
        id="valid_msg",
        content="Valid message content",
        embedding=np.random.rand(384).tolist(),
        message_type="TEXT",
        timestamp=datetime.now(timezone.utc).isoformat(),
        sender_id="valid_person",
        chat_session_id="valid_session",
        metadata={"validity": "test"}
    )


@pytest.fixture
def valid_person_vector() -> PersonVector:
    """Create a single valid PersonVector for testing."""
    return PersonVector(
        id="valid_person",
        name="Valid Person",
        username="validperson",
        bio="Valid person bio for testing",
        embedding=np.random.rand(384).tolist(),
        created_at=datetime.now(timezone.utc).isoformat(),
        metadata={"validity": "test"}
    )


@pytest.fixture
def invalid_dimension_message_vector() -> MessageVector:
    """Create MessageVector with invalid embedding dimensions."""
    return MessageVector(
        id="invalid_msg",
        content="Invalid dimension message",
        embedding=[0.1, 0.2],  # Wrong dimensions (should be 384)
        message_type="TEXT",
        timestamp=datetime.now(timezone.utc).isoformat(),
        sender_id="test_person",
        chat_session_id="test_session",
        metadata={"invalid": "dimensions"}
    )


@pytest.fixture
def invalid_dimension_person_vector() -> PersonVector:
    """Create PersonVector with invalid embedding dimensions."""
    return PersonVector(
        id="invalid_person",
        name="Invalid Person",
        username="invalidperson",
        bio="Invalid dimension person bio",
        embedding=[0.1, 0.2, 0.3],  # Wrong dimensions (should be 384)
        created_at=datetime.now(timezone.utc).isoformat(),
        metadata={"invalid": "dimensions"}
    )


@pytest.fixture
def empty_embedding_message_vector() -> MessageVector:
    """Create MessageVector with empty embedding."""
    return MessageVector(
        id="empty_msg",
        content="Empty embedding message",
        embedding=[],  # Empty embedding
        message_type="TEXT",
        timestamp=datetime.now(timezone.utc).isoformat(),
        sender_id="test_person",
        chat_session_id="test_session",
        metadata={"empty": "embedding"}
    )


@pytest.fixture
def successful_import_result() -> VectorImportResult:
    """Create successful VectorImportResult."""
    return VectorImportResult(processed=10, failed=0, imported=10)


@pytest.fixture
def failed_import_result() -> VectorImportResult:
    """Create failed VectorImportResult."""
    return VectorImportResult(processed=10, failed=5, imported=5)


@pytest.fixture
def partial_failure_import_result() -> VectorImportResult:
    """Create VectorImportResult with partial failures."""
    return VectorImportResult(processed=20, failed=3, imported=17)


# Mock configuration fixtures
@pytest.fixture
def mock_repository_with_failures(mock_repository):
    """Configure mock repository to simulate failures."""
    mock_repository.batch_insert_vectors.return_value = VectorImportResult(processed=10, failed=3, imported=7)
    return mock_repository


@pytest.fixture
def mock_repository_connection_error(mock_repository):
    """Configure mock repository to simulate connection errors."""
    mock_repository.batch_insert_vectors.side_effect = ConnectionError("Database connection failed")
    return mock_repository


@pytest.fixture
def mock_repository_timeout_error(mock_repository):
    """Configure mock repository to simulate timeout errors."""
    mock_repository.batch_insert_vectors.side_effect = TimeoutError("Operation timed out")
    return mock_repository


@pytest.fixture
def mock_repository_validation_error(mock_repository):
    """Configure mock repository to simulate validation errors."""
    mock_repository.batch_insert_vectors.side_effect = ValueError("Invalid vector dimensions")
    return mock_repository