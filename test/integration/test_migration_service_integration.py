"""
Integration test for refactored migration service components.

Tests that domain, I/O, and utility components work together correctly
after splitting from the original monolithic service.
"""
import pytest
from datetime import datetime
from unittest.mock import Mock, MagicMock

from src.application.services.data_migration_service import (
    RefactoredDataMigrationService,
    MigrationConfig,
    MigrationResult
)
from src.application.workflows.migration_workflow import MigrationWorkflow
from src.infrastructure.database_ops.migration_database_ops import MigrationDatabaseOps
from src.application.utils.migration_progress_utils import MigrationProgressUtils

from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession
from src.domain.enums.message_type import MessageType


class TestMigrationServiceIntegration:
    """Test suite for migration service component integration."""
    
    def setup_method(self):
        """Set up test fixtures and mocks."""
        # Create real components
        self.workflow = MigrationWorkflow()
        self.progress_utils = MigrationProgressUtils()
        
        # Mock database operations
        self.mock_graph_importer = Mock()
        self.mock_vector_importer = Mock()
        self.db_ops = MigrationDatabaseOps(
            graph_importer=self.mock_graph_importer,
            vector_importer=self.mock_vector_importer
        )
        
        # Create service with real and mocked components
        self.config = MigrationConfig(
            enable_graph_import=True,
            enable_vector_import=True,
            create_relationships=True
        )
        
        self.service = RefactoredDataMigrationService(
            workflow=self.workflow,
            db_ops=self.db_ops,
            progress_utils=self.progress_utils,
            config=self.config
        )
        
        # Create test data
        self.test_person = Person(
            name="Test User",
            user_id="person_1",
            first_seen=datetime(2023, 1, 1),
            last_seen=datetime(2023, 1, 2),
            message_count=1
        )
        
        self.test_message = Message(
            id="msg_1",
            content="Test message",
            timestamp=datetime(2023, 1, 1, 12, 0),
            author="person_1",
            message_type=MessageType.USER,
            thread_id="Test Chat"
        )
        
        self.test_chat_session = ChatSession(
            chat_name="Test Chat",
            start_date=datetime(2023, 1, 1),
            end_date=datetime(2023, 1, 2),
            participants={"person_1"},
            message_count=1
        )
    
    def test_successful_full_migration_integration(self):
        """Test complete successful migration through all components."""
        # Setup mock returns for database operations
        mock_clear_result = Mock()
        mock_clear_result.success = True
        mock_clear_result.databases_cleared = 2
        
        mock_import_result = Mock()
        mock_import_result.success = True
        mock_import_result.total_imported = 2  # 1 person + 1 message
        mock_import_result.total_failed = 0
        mock_import_result.errors = []
        
        mock_rel_result = Mock()
        mock_rel_result.success = True
        mock_rel_result.relationships_created = 2
        mock_rel_result.errors = []
        
        # Configure mocks
        self.db_ops.clear_all_databases = Mock(return_value=mock_clear_result)
        self.db_ops.ensure_database_setup = Mock(return_value=True)
        self.db_ops.import_data_batch = Mock(return_value=mock_import_result)
        self.db_ops.create_relationships_batch = Mock(return_value=mock_rel_result)
        
        # Set clear_existing_data to trigger full workflow
        self.service.config.clear_existing_data = True
        
        # Execute migration
        result = self.service.migrate_complete_dataset(
            messages=[self.test_message],
            persons=[self.test_person],
            chat_sessions=[self.test_chat_session]
        )
        
        # Verify results
        assert result.success is True
        assert len(result.errors) == 0
        assert result.total_messages == 1
        assert result.total_persons == 1
        assert result.total_threads == 1
        assert result.processing_time_seconds > 0
        
        # Verify all components were called
        self.db_ops.clear_all_databases.assert_called_once()
        self.db_ops.ensure_database_setup.assert_called_once()
        assert self.db_ops.import_data_batch.call_count >= 1
        self.db_ops.create_relationships_batch.assert_called_once()
    
    def test_domain_validation_prevents_invalid_migration(self):
        """Test that domain validation component prevents invalid migrations."""
        # Create invalid data (message with unknown author)
        invalid_message = Message(
            id="msg_invalid",
            content="Invalid message",
            timestamp=datetime(2023, 1, 1, 12, 0),
            author="unknown_author",  # Unknown author
            message_type=MessageType.USER,
            thread_id="Test Chat"
        )
        
        # Execute migration with invalid data
        result = self.service.migrate_complete_dataset(
            messages=[invalid_message],
            persons=[self.test_person],  # person_1, not unknown_author
            chat_sessions=[self.test_chat_session]
        )
        
        # Verify domain validation caught the error
        assert result.success is False
        assert len(result.errors) > 0
        assert "unknown author" in result.errors[0].lower()
        
        # Verify database operations were not called due to validation failure
        assert not hasattr(self.db_ops, 'clear_all_databases') or not self.db_ops.clear_all_databases.called
    
    def test_database_failure_handling(self):
        """Test handling of database operation failures."""
        # Setup database failure
        mock_import_result = Mock()
        mock_import_result.success = False
        mock_import_result.total_imported = 0
        mock_import_result.total_failed = 1
        mock_import_result.errors = ["Database connection failed"]
        
        self.db_ops.ensure_database_setup = Mock(return_value=True)
        self.db_ops.import_data_batch = Mock(return_value=mock_import_result)
        
        # Execute migration
        result = self.service.migrate_complete_dataset(
            messages=[self.test_message],
            persons=[self.test_person],
            chat_sessions=[self.test_chat_session]
        )
        
        # Verify failure was handled properly
        assert result.success is False
        assert "Database connection failed" in result.errors
    
    def test_progress_tracking_integration(self):
        """Test progress tracking throughout migration process."""
        progress_calls = []
        
        def progress_callback(stage, current, total):
            progress_calls.append((stage, current, total))
        
        # Setup successful mocks
        self.db_ops.ensure_database_setup = Mock(return_value=True)
        
        mock_import_result = Mock()
        mock_import_result.success = True
        mock_import_result.total_imported = 1
        mock_import_result.total_failed = 0
        mock_import_result.errors = []
        
        mock_rel_result = Mock()
        mock_rel_result.success = True
        mock_rel_result.relationships_created = 1
        mock_rel_result.errors = []
        
        self.db_ops.import_data_batch = Mock(return_value=mock_import_result)
        self.db_ops.create_relationships_batch = Mock(return_value=mock_rel_result)
        
        # Execute with progress callback
        result = self.service.migrate_complete_dataset(
            messages=[self.test_message],
            persons=[self.test_person],
            chat_sessions=[self.test_chat_session],
            progress_callback=progress_callback
        )
        
        # Verify progress was tracked
        assert result.success is True
        assert len(progress_calls) > 0
        
        # Verify we got calls for different stages
        stage_names = [call[0] for call in progress_calls]
        assert any("import" in stage for stage in stage_names)
    
    def test_workflow_step_determination_integration(self):
        """Test that workflow steps are properly determined and executed."""
        # Configure for graph-only migration
        self.service.config.enable_vector_import = False
        
        # Setup mocks
        self.db_ops.ensure_database_setup = Mock(return_value=True)
        
        mock_import_result = Mock()
        mock_import_result.success = True
        mock_import_result.total_imported = 1
        mock_import_result.errors = []
        
        mock_rel_result = Mock()
        mock_rel_result.success = True
        mock_rel_result.relationships_created = 1
        mock_rel_result.errors = []
        
        self.db_ops.import_data_batch = Mock(return_value=mock_import_result)
        self.db_ops.create_relationships_batch = Mock(return_value=mock_rel_result)
        
        # Execute migration
        result = self.service.migrate_complete_dataset(
            messages=[self.test_message],
            persons=[self.test_person],
            chat_sessions=[self.test_chat_session]
        )
        
        # Verify workflow determined correct steps (graph only, no vector)
        assert result.success is True
        
        # Check that import was called (for graph operations)
        assert self.db_ops.import_data_batch.called
        
        # Check that relationships were created
        assert self.db_ops.create_relationships_batch.called
    
    def test_statistics_calculation_integration(self):
        """Test that statistics are properly calculated using workflow component."""
        # Setup successful migration results
        mock_graph_result = Mock()
        mock_graph_result.success = True
        mock_graph_result.success_count = 2
        mock_graph_result.failure_count = 0
        mock_graph_result.total_processed = 2
        
        mock_vector_result = Mock()
        mock_vector_result.success = True
        mock_vector_result.success_count = 2
        mock_vector_result.failure_count = 0
        mock_vector_result.total_processed = 2
        
        # Test statistics calculation directly through workflow
        stats = self.workflow.calculate_migration_statistics(
            mock_graph_result, 
            mock_vector_result
        )
        
        assert stats.graph_success_rate == 1.0
        assert stats.vector_success_rate == 1.0
        assert stats.overall_success_rate == 1.0
        assert stats.total_processed == 4
        assert stats.total_successful == 4
        assert stats.total_failed == 0