"""
Test suite for MigrationDatabaseOps I/O component.

Tests database clearing, import operations, and persistence logic.
"""
import pytest
from unittest.mock import Mock, MagicMock, call
from datetime import datetime

from src.infrastructure.database_ops.migration_database_ops import (
    MigrationDatabaseOps,
    DatabaseClearResult,
    DatabaseImportResult
)


class TestMigrationDatabaseOps:
    """Test suite for migration database operations."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.mock_graph_importer = Mock()
        self.mock_vector_importer = Mock()
        
        self.db_ops = MigrationDatabaseOps(
            graph_importer=self.mock_graph_importer,
            vector_importer=self.mock_vector_importer
        )
    
    def test_clears_all_databases_successfully(self):
        """Test successful clearing of all databases."""
        # Setup mocks
        self.mock_vector_importer.clear_all_collections.return_value = True
        self.mock_graph_importer.clear_all_nodes.return_value = True
        
        result = self.db_ops.clear_all_databases()
        
        assert result.success is True
        assert result.databases_cleared == 2
        assert "graph" in result.cleared_databases
        assert "vector" in result.cleared_databases
        
        # Verify calls
        self.mock_vector_importer.clear_all_collections.assert_called_once()
        self.mock_graph_importer.clear_all_nodes.assert_called_once()
    
    def test_clears_databases_with_partial_failure(self):
        """Test database clearing with partial failure."""
        # Setup mocks - vector fails, graph succeeds
        self.mock_vector_importer.clear_all_collections.side_effect = Exception("Vector clear failed")
        self.mock_graph_importer.clear_all_nodes.return_value = True
        
        result = self.db_ops.clear_all_databases()
        
        assert result.success is False
        assert result.databases_cleared == 1
        assert "graph" in result.cleared_databases
        assert "vector" not in result.cleared_databases
        assert len(result.errors) == 1
        assert "Vector clear failed" in result.errors[0]
    
    def test_imports_data_batch_successfully(self):
        """Test successful batch import of mixed data types."""
        # Setup test data
        test_persons = [Mock()]
        test_messages = [Mock(), Mock()]
        test_threads = [Mock()]
        
        # Setup mock returns
        mock_person_result = Mock()
        mock_person_result.success_count = 1
        mock_person_result.failure_count = 0
        
        mock_message_result = Mock()
        mock_message_result.success_count = 2
        mock_message_result.failure_count = 0
        
        self.mock_graph_importer.batch_import_persons.return_value = mock_person_result
        self.mock_graph_importer.batch_import_messages.return_value = mock_message_result
        self.mock_vector_importer.batch_import_person_vectors.return_value = mock_person_result
        self.mock_vector_importer.batch_import_message_vectors.return_value = mock_message_result
        
        result = self.db_ops.import_data_batch(
            persons=test_persons,
            messages=test_messages,
            threads=test_threads
        )
        
        assert result.success is True
        assert result.total_imported == 6  # 1 person + 2 messages imported to both DBs
        assert result.graph_imported == 3
        assert result.vector_imported == 3
        
        # Verify import calls
        self.mock_graph_importer.batch_import_persons.assert_called_once_with(test_persons)
        self.mock_graph_importer.batch_import_messages.assert_called_once_with(test_messages)
        self.mock_vector_importer.batch_import_person_vectors.assert_called_once_with(test_persons)
        self.mock_vector_importer.batch_import_message_vectors.assert_called_once_with(test_messages)
    
    def test_imports_data_batch_with_failures(self):
        """Test batch import with some failures."""
        # Setup test data
        test_persons = [Mock()]
        test_messages = [Mock(), Mock()]
        
        # Setup mock returns with failures
        mock_person_result = Mock()
        mock_person_result.success_count = 1
        mock_person_result.failure_count = 0
        
        mock_message_result_fail = Mock()
        mock_message_result_fail.success_count = 1
        mock_message_result_fail.failure_count = 1
        
        self.mock_graph_importer.batch_import_persons.return_value = mock_person_result
        self.mock_graph_importer.batch_import_messages.return_value = mock_message_result_fail
        self.mock_vector_importer.batch_import_person_vectors.return_value = mock_person_result
        self.mock_vector_importer.batch_import_message_vectors.return_value = mock_message_result_fail
        
        result = self.db_ops.import_data_batch(
            persons=test_persons,
            messages=test_messages,
            threads=[]
        )
        
        assert result.success is False  # Has failures
        assert result.total_imported == 4  # 1+1 for persons, 1+1 for messages (successful ones)
        assert result.total_failed == 2   # 1 message failed in each DB
    
    def test_ensures_database_setup(self):
        """Test database setup verification."""
        # Setup mocks
        self.mock_vector_importer.ensure_collections_exist.return_value = True
        self.mock_graph_importer.ensure_constraints_exist.return_value = True
        
        result = self.db_ops.ensure_database_setup()
        
        assert result is True
        
        # Verify setup calls
        self.mock_vector_importer.ensure_collections_exist.assert_called_once()
        self.mock_graph_importer.ensure_constraints_exist.assert_called_once()
    
    def test_creates_relationships_batch(self):
        """Test batch relationship creation."""
        test_relationships = [
            ("person_1", "msg_1", "SENT"),
            ("msg_1", "msg_2", "REPLIED_TO"),
            ("msg_1", "thread_1", "BELONGS_TO")
        ]
        
        # Setup mock
        mock_relationship_result = Mock()
        mock_relationship_result.success_count = 3
        mock_relationship_result.failure_count = 0
        
        self.mock_graph_importer.batch_create_relationships.return_value = mock_relationship_result
        
        result = self.db_ops.create_relationships_batch(test_relationships)
        
        assert result.success is True
        assert result.relationships_created == 3
        
        # Verify call
        self.mock_graph_importer.batch_create_relationships.assert_called_once_with(test_relationships)
    
    def test_handles_database_connection_errors(self):
        """Test handling of database connection errors."""
        # Setup connection failure
        self.mock_graph_importer.batch_import_persons.side_effect = ConnectionError("Database unreachable")
        
        test_persons = [Mock()]
        
        result = self.db_ops.import_data_batch(persons=test_persons, messages=[], threads=[])
        
        assert result.success is False
        assert len(result.errors) == 1
        assert "Database unreachable" in result.errors[0]
    
    def test_validates_database_health_before_operations(self):
        """Test database health validation before operations."""
        # Setup health check mocks
        self.mock_graph_importer.health_check.return_value = True
        self.mock_vector_importer.health_check.return_value = False
        
        health_result = self.db_ops.validate_database_health()
        
        assert health_result.graph_healthy is True
        assert health_result.vector_healthy is False
        assert health_result.overall_healthy is False
        
        # Verify health check calls
        self.mock_graph_importer.health_check.assert_called_once()
        self.mock_vector_importer.health_check.assert_called_once()
    
    def test_rolls_back_on_critical_failures(self):
        """Test rollback mechanism on critical failures."""
        # Setup critical failure during message import
        test_persons = [Mock()]
        test_messages = [Mock(), Mock()]
        
        mock_person_result = Mock()
        mock_person_result.success_count = 1
        mock_person_result.failure_count = 0
        
        self.mock_graph_importer.batch_import_persons.return_value = mock_person_result
        self.mock_graph_importer.batch_import_messages.side_effect = Exception("Critical failure")
        
        result = self.db_ops.import_data_batch_with_rollback(
            persons=test_persons,
            messages=test_messages,
            threads=[]
        )
        
        assert result.success is False
        assert result.rolled_back is True
        
        # Verify rollback was called
        self.mock_graph_importer.rollback_transaction.assert_called_once()
        self.mock_vector_importer.rollback_transaction.assert_called_once()