"""
Test suite for GraphImporter component.

Following TDD principles, this test suite defines the expected behavior
of the graph import layer that imports Neo4j nodes and relationships
using the existing infrastructure integration layer.
"""
import pytest
from datetime import datetime, timezone
from typing import List
from unittest.mock import Mock, MagicMock, call

from src.infrastructure.databases.neo4j.node_models import PersonNode, MessageNode, ThreadNode
from src.infrastructure.databases.neo4j.core_repository import CoreRepository
from src.infrastructure.importers.graph_importer import GraphImporter, GraphImportResult


class TestGraphImporterBasic:
    """Test basic graph importer functionality."""

    @pytest.fixture
    def mock_repository(self) -> Mock:
        """Create a mock CoreRepository for testing."""
        return Mock(spec=CoreRepository)

    @pytest.fixture
    def sample_person_nodes(self) -> List[PersonNode]:
        """Create sample PersonNode list for testing."""
        return [
            PersonNode(
                id="user_001",
                name="Alice Smith",
                first_seen=datetime(2024, 1, 1, tzinfo=timezone.utc),
                last_seen=datetime(2025, 1, 1, tzinfo=timezone.utc),
                message_count=100
            ),
            PersonNode(
                id="user_002", 
                name="Bob Johnson",
                first_seen=datetime(2024, 2, 1, tzinfo=timezone.utc),
                last_seen=datetime(2025, 1, 1, tzinfo=timezone.utc),
                message_count=50
            )
        ]

    @pytest.fixture
    def sample_message_nodes(self) -> List[MessageNode]:
        """Create sample MessageNode list for testing."""
        return [
            MessageNode(
                id="msg_001",
                content="First test message",
                timestamp=datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
                type="user",
                language="en"
            ),
            MessageNode(
                id="msg_002",
                content="Second test message",
                timestamp=datetime(2025, 1, 1, 12, 5, 0, tzinfo=timezone.utc),
                type="user", 
                language="en"
            )
        ]

    def test_importer_initialization(self, mock_repository):
        """Test that GraphImporter can be instantiated."""
        importer = GraphImporter(mock_repository)
        assert importer is not None
        assert importer.repository == mock_repository

    def test_import_single_person_node(self, mock_repository, sample_person_nodes):
        """Test importing a single person node."""
        mock_repository.create_person.return_value = sample_person_nodes[0]
        importer = GraphImporter(mock_repository)
        
        result = importer.import_person_node(sample_person_nodes[0])
        
        assert result is True
        mock_repository.create_person.assert_called_once_with(sample_person_nodes[0])

    def test_import_single_message_node(self, mock_repository, sample_message_nodes):
        """Test importing a single message node."""
        mock_repository.create_message.return_value = sample_message_nodes[0]
        importer = GraphImporter(mock_repository)
        
        result = importer.import_message_node(sample_message_nodes[0])
        
        assert result is True
        mock_repository.create_message.assert_called_once_with(sample_message_nodes[0])


class TestGraphImporterBatchOperations:
    """Test batch import functionality."""

    @pytest.fixture
    def mock_repository(self) -> Mock:
        """Create a mock CoreRepository for testing."""
        return Mock(spec=CoreRepository)

    @pytest.fixture
    def large_person_batch(self) -> List[PersonNode]:
        """Create a large batch of person nodes for testing."""
        return [
            PersonNode(
                id=f"user_{i:03d}",
                name=f"User {i}",
                first_seen=datetime(2024, 1, 1, tzinfo=timezone.utc),
                last_seen=datetime(2025, 1, 1, tzinfo=timezone.utc),
                message_count=i * 10
            )
            for i in range(100)
        ]

    def test_batch_import_person_nodes(self, mock_repository, large_person_batch):
        """Test batch import of person nodes."""
        mock_repository.create_person.side_effect = large_person_batch
        importer = GraphImporter(mock_repository, batch_size=10)
        
        result = importer.batch_import_persons(large_person_batch)
        
        assert isinstance(result, GraphImportResult)
        assert result.success_count == 100
        assert result.failure_count == 0
        assert result.total_processed == 100
        assert result.success is True

    def test_batch_import_with_failures(self, mock_repository):
        """Test batch import handling failures gracefully."""
        # Create a batch where some imports fail
        person_nodes = [
            PersonNode(f"user_{i:03d}", f"User {i}", datetime.now(timezone.utc), 
                      datetime.now(timezone.utc), i) for i in range(5)
        ]
        
        # Mock repository to fail on every other person
        def mock_create(person):
            if int(person.id.split('_')[1]) % 2 == 0:
                return person
            else:
                raise Exception("Mock failure")
                
        mock_repository.create_person.side_effect = mock_create
        importer = GraphImporter(mock_repository)
        
        result = importer.batch_import_persons(person_nodes)
        
        assert result.success_count == 3  # persons 0, 2, 4
        assert result.failure_count == 2  # persons 1, 3
        assert result.total_processed == 5
        assert result.success is False  # Mixed results

    def test_empty_batch_returns_success(self, mock_repository):
        """Test that empty batch is handled correctly."""
        importer = GraphImporter(mock_repository)
        
        result = importer.batch_import_persons([])
        
        assert result.success_count == 0
        assert result.failure_count == 0
        assert result.total_processed == 0
        assert result.success is True


class TestGraphImporterRelationships:
    """Test relationship creation functionality."""

    @pytest.fixture
    def mock_repository(self) -> Mock:
        """Create a mock CoreRepository for testing."""
        return Mock(spec=CoreRepository)

    def test_create_sent_relationship(self, mock_repository):
        """Test creating SENT relationship between person and message."""
        importer = GraphImporter(mock_repository)
        
        result = importer.create_sent_relationship("user_001", "msg_001")
        
        assert result is True
        mock_repository.create_relationship.assert_called_once_with(
            "Person", "user_001", "SENT", "Message", "msg_001"
        )

    def test_create_reply_to_relationship(self, mock_repository):
        """Test creating REPLIED_TO relationship between messages."""
        importer = GraphImporter(mock_repository)
        
        result = importer.create_reply_to_relationship("msg_002", "msg_001")
        
        assert result is True
        mock_repository.create_relationship.assert_called_once_with(
            "Message", "msg_002", "REPLIED_TO", "Message", "msg_001"
        )

    def test_create_belongs_to_relationship(self, mock_repository):
        """Test creating BELONGS_TO relationship between message and thread."""
        importer = GraphImporter(mock_repository)
        
        result = importer.create_belongs_to_relationship("msg_001", "thread_001")
        
        assert result is True
        mock_repository.create_relationship.assert_called_once_with(
            "Message", "msg_001", "BELONGS_TO", "Thread", "thread_001"
        )

    def test_batch_create_relationships(self, mock_repository):
        """Test batch creation of relationships."""
        relationships = [
            ("user_001", "msg_001", "SENT"),
            ("user_002", "msg_002", "SENT"),
            ("msg_002", "msg_001", "REPLIED_TO")
        ]
        
        importer = GraphImporter(mock_repository)
        
        result = importer.batch_create_relationships(relationships)
        
        assert isinstance(result, GraphImportResult)
        assert result.success_count == 3
        assert result.total_processed == 3


class TestGraphImporterPerformance:
    """Test performance-related functionality."""

    @pytest.fixture
    def mock_repository(self) -> Mock:
        """Create a mock CoreRepository for testing."""
        return Mock(spec=CoreRepository)

    def test_progress_callback_called(self, mock_repository):
        """Test that progress callback is called during import."""
        progress_calls = []
        
        def progress_callback(current, total):
            progress_calls.append((current, total))
            
        person_nodes = [
            PersonNode(f"user_{i}", f"User {i}", datetime.now(timezone.utc),
                      datetime.now(timezone.utc), i) for i in range(10)
        ]
        
        mock_repository.create_person.side_effect = person_nodes
        importer = GraphImporter(mock_repository, batch_size=5)
        
        result = importer.batch_import_persons(person_nodes, progress_callback=progress_callback)
        
        assert len(progress_calls) >= 2  # At least start and end calls
        assert progress_calls[0] == (0, 10)  # Start
        assert progress_calls[-1] == (10, 10)  # End

    def test_configurable_batch_size(self, mock_repository):
        """Test that batch size configuration works."""
        importer = GraphImporter(mock_repository, batch_size=3)
        
        person_nodes = [
            PersonNode(f"user_{i}", f"User {i}", datetime.now(timezone.utc),
                      datetime.now(timezone.utc), i) for i in range(10)
        ]
        
        mock_repository.create_person.side_effect = person_nodes
        
        result = importer.batch_import_persons(person_nodes)
        
        # Should have processed 10 items in batches of 3 (4 batches total)
        assert mock_repository.create_person.call_count == 10


class TestGraphImporterErrorHandling:
    """Test error handling and recovery."""

    @pytest.fixture
    def mock_repository(self) -> Mock:
        """Create a mock CoreRepository for testing.""" 
        return Mock(spec=CoreRepository)

    def test_repository_error_handling(self, mock_repository):
        """Test handling of repository errors."""
        mock_repository.create_person.side_effect = Exception("Database error")
        
        importer = GraphImporter(mock_repository)
        
        person = PersonNode("user_001", "Test User", datetime.now(timezone.utc),
                           datetime.now(timezone.utc), 1)
        
        result = importer.import_person_node(person)
        
        assert result is False

    def test_invalid_input_handling(self, mock_repository):
        """Test handling of invalid input."""
        importer = GraphImporter(mock_repository)
        
        with pytest.raises(ValueError):
            importer.import_person_node(None)

    def test_rollback_on_batch_failure(self, mock_repository):
        """Test rollback behavior on batch failure."""
        # This would be implementation-specific
        # For now, just test that failures are recorded
        importer = GraphImporter(mock_repository, enable_rollback=True)
        
        mock_repository.create_person.side_effect = Exception("Batch failed")
        
        person_nodes = [
            PersonNode(f"user_{i}", f"User {i}", datetime.now(timezone.utc),
                      datetime.now(timezone.utc), i) for i in range(3)
        ]
        
        result = importer.batch_import_persons(person_nodes)
        
        assert result.failure_count == 3
        assert result.success is False