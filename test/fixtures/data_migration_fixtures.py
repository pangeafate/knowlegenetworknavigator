"""
Shared fixtures for DataMigrationService tests.

This module contains common fixtures, mock objects, and test data used across
all DataMigrationService test modules to eliminate duplication and ensure
consistency across tests.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timezone
from typing import List, Optional

from src.application.services.data_migration_service import (
    DataMigrationService,
    MigrationConfig,
    MigrationResult
)
from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession
from src.domain.enums.message_type import MessageType
from src.infrastructure.importers.graph_importer import GraphImporter, GraphImportResult
from src.infrastructure.importers.vector_importer import VectorImporter, VectorImportResult
from src.infrastructure.importers.data_transformer import DataTransformer
from src.infrastructure.importers.batch_processor import BatchProcessor, BatchProcessorConfig


# Mock objects
@pytest.fixture
def mock_graph_importer():
    """Mock GraphImporter for testing."""
    mock = Mock(spec=GraphImporter)
    mock.batch_import_persons = Mock(return_value=GraphImportResult(10, 0, 10))
    mock.batch_import_messages = Mock(return_value=GraphImportResult(20, 0, 20))
    mock.batch_create_relationships = Mock(return_value=True)
    mock.clear_database = Mock()
    return mock


@pytest.fixture
def mock_vector_importer():
    """Mock VectorImporter for testing."""
    mock = Mock(spec=VectorImporter)
    mock.batch_import_person_vectors = Mock(return_value=VectorImportResult(10, 0, 10))
    mock.batch_import_message_vectors = Mock(return_value=VectorImportResult(20, 0, 20))
    mock.clear_all_collections = Mock()
    mock.ensure_collections_exist = Mock()
    return mock


@pytest.fixture
def mock_data_transformer():
    """Mock DataTransformer for testing."""
    mock = Mock(spec=DataTransformer)
    mock.batch_persons_to_nodes = Mock(return_value=[Mock() for _ in range(3)])
    mock.batch_persons_to_vectors = Mock(return_value=[Mock() for _ in range(3)])
    mock.batch_messages_to_nodes = Mock(return_value=[Mock() for _ in range(5)])
    mock.batch_messages_to_vectors = Mock(return_value=[Mock() for _ in range(5)])
    mock.batch_chat_sessions_to_relationships = Mock(return_value=[Mock() for _ in range(2)])
    return mock


@pytest.fixture
def mock_batch_processor():
    """Mock BatchProcessor for testing."""
    mock = Mock(spec=BatchProcessor)
    mock.process_in_batches = Mock(side_effect=lambda items, processor, *args: processor(items))
    return mock


@pytest.fixture
def migration_service(mock_graph_importer, mock_vector_importer):
    """Create DataMigrationService with mocked dependencies."""
    with patch('src.application.services.data_migration_service.DataTransformer') as mock_transformer_class, \
         patch('src.application.services.data_migration_service.BatchProcessor') as mock_processor_class:
        
        mock_transformer = Mock(spec=DataTransformer)
        mock_transformer.batch_persons_to_nodes = Mock(return_value=[Mock() for _ in range(3)])
        mock_transformer.batch_persons_to_vectors = Mock(return_value=[Mock() for _ in range(3)])
        mock_transformer.batch_messages_to_nodes = Mock(return_value=[Mock() for _ in range(5)])
        mock_transformer.batch_messages_to_vectors = Mock(return_value=[Mock() for _ in range(5)])
        mock_transformer.batch_chat_sessions_to_relationships = Mock(return_value=[Mock() for _ in range(2)])
        mock_transformer_class.return_value = mock_transformer
        
        mock_processor = Mock(spec=BatchProcessor)
        mock_processor.process_in_batches = Mock(side_effect=lambda items, processor, *args: processor(items))
        mock_processor_class.return_value = mock_processor
        
        service = DataMigrationService(
            graph_importer=mock_graph_importer,
            vector_importer=mock_vector_importer
        )
        service._data_transformer = mock_transformer
        service._batch_processor = mock_processor
        return service


# Test data fixtures
@pytest.fixture
def sample_person():
    """Sample person for testing."""
    return Person(
        id="test_person_1",
        name="John Doe",
        username="johndoe",
        bio="Test bio",
        created_at=datetime.now(timezone.utc)
    )


@pytest.fixture
def sample_persons(sample_person):
    """Sample list of persons for testing."""
    return [sample_person] + [
        Person(
            id=f"test_person_{i}",
            name=f"Person {i}",
            username=f"person{i}",
            bio=f"Bio for person {i}",
            created_at=datetime.now(timezone.utc)
        )
        for i in range(2, 6)
    ]


@pytest.fixture
def sample_message():
    """Sample message for testing."""
    return Message(
        id="test_message_1",
        text="Test message content",
        sender_id="test_person_1",
        message_type=MessageType.USER,
        timestamp=datetime.now(timezone.utc)
    )


@pytest.fixture
def sample_messages(sample_message):
    """Sample list of messages for testing."""
    return [sample_message] + [
        Message(
            id=f"test_message_{i}",
            text=f"Test message content {i}",
            sender_id=f"test_person_{i % 3 + 1}",
            message_type=MessageType.USER,
            timestamp=datetime.now(timezone.utc)
        )
        for i in range(2, 8)
    ]


@pytest.fixture
def sample_chat_session():
    """Sample chat session for testing."""
    return ChatSession(
        id="test_session_1",
        name="Test Session",
        created_at=datetime.now(timezone.utc),
        participant_ids=["test_person_1", "test_person_2"]
    )


@pytest.fixture
def sample_chat_sessions(sample_chat_session):
    """Sample list of chat sessions for testing."""
    return [sample_chat_session] + [
        ChatSession(
            id=f"test_session_{i}",
            name=f"Test Session {i}",
            created_at=datetime.now(timezone.utc),
            participant_ids=[f"test_person_{i}", f"test_person_{i+1}"]
        )
        for i in range(2, 5)
    ]


# Configuration fixtures
@pytest.fixture
def basic_migration_config():
    """Basic migration configuration."""
    return MigrationConfig(
        batch_size=100,
        clear_existing_data=True,
        create_relationships=True,
        enable_vector_import=True,
        enable_graph_import=True
    )


@pytest.fixture
def migration_config_no_clear():
    """Migration configuration without clearing data."""
    return MigrationConfig(
        batch_size=100,
        clear_existing_data=False,
        create_relationships=True,
        enable_vector_import=True,
        enable_graph_import=True
    )


@pytest.fixture
def migration_config_graph_only():
    """Migration configuration for graph import only."""
    return MigrationConfig(
        batch_size=100,
        clear_existing_data=True,
        create_relationships=True,
        enable_vector_import=False,
        enable_graph_import=True
    )


@pytest.fixture
def migration_config_vector_only():
    """Migration configuration for vector import only."""
    return MigrationConfig(
        batch_size=100,
        clear_existing_data=True,
        create_relationships=False,
        enable_vector_import=True,
        enable_graph_import=False
    )


# Mock result fixtures
@pytest.fixture
def successful_graph_result():
    """Successful graph import result."""
    return GraphImportResult(processed=30, failed=0, imported=30)


@pytest.fixture
def failed_graph_result():
    """Failed graph import result."""
    return GraphImportResult(processed=30, failed=10, imported=20)


@pytest.fixture
def successful_vector_result():
    """Successful vector import result."""
    return VectorImportResult(processed=30, failed=0, imported=30)


@pytest.fixture
def failed_vector_result():
    """Failed vector import result."""
    return VectorImportResult(processed=30, failed=10, imported=20)