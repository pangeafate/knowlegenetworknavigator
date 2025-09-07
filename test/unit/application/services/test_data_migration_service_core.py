"""
Core test module for DataMigrationService.

This module provides comprehensive test coverage for the DataMigrationService class,
focusing on initialization, configuration, basic migration operations, and core functionality.
Following TDD principles with proper mocking of all dependencies.

Consolidated from multiple test files to eliminate duplication while maintaining coverage.
"""
import pytest
from unittest.mock import Mock, patch, call
from datetime import datetime, timezone

from src.application.services.data_migration_service import (
    DataMigrationService,
    MigrationConfig,
    MigrationResult
)
from test.fixtures.data_migration_fixtures import *


class TestMigrationConfig:
    """Test cases for MigrationConfig dataclass."""

    def test_migration_config_default_values(self):
        """Test MigrationConfig with default values."""
        config = MigrationConfig()
        
        assert config.batch_size == 1000
        assert config.clear_existing_data is False
        assert config.create_relationships is True
        assert config.enable_vector_import is True
        assert config.enable_graph_import is True

    def test_migration_config_custom_values(self):
        """Test MigrationConfig with custom values."""
        config = MigrationConfig(
            batch_size=500,
            clear_existing_data=False,
            create_relationships=False,
            enable_vector_import=False,
            enable_graph_import=False
        )
        
        assert config.batch_size == 500
        assert config.clear_existing_data is False
        assert config.create_relationships is False
        assert config.enable_vector_import is False
        assert config.enable_graph_import is False

    def test_migration_config_edge_case_batch_size(self):
        """Test MigrationConfig with edge case batch sizes."""
        # Test minimum valid batch size
        config_min = MigrationConfig(batch_size=1)
        assert config_min.batch_size == 1
        
        # Test large batch size
        config_large = MigrationConfig(batch_size=10000)
        assert config_large.batch_size == 10000


class TestMigrationResult:
    """Test cases for MigrationResult dataclass."""

    def test_migration_result_initialization(self):
        """Test MigrationResult initialization."""
        result = MigrationResult(start_time=datetime.now(timezone.utc))
        
        assert result.graph_result is None
        assert result.vector_result is None
        assert result.processing_time_seconds == 0.0
        assert result.errors == []

    def test_migration_result_post_init_errors_list(self):
        """Test MigrationResult post_init creates errors list."""
        result = MigrationResult(start_time=datetime.now(timezone.utc))
        assert isinstance(result.errors, list)
        assert len(result.errors) == 0

    def test_migration_result_success_property_no_results(self):
        """Test MigrationResult.success with no import results."""
        result = MigrationResult(start_time=datetime.now(timezone.utc))
        assert result.success is True  # No results means no failures

    def test_migration_result_success_property_with_errors(self):
        """Test MigrationResult.success with errors list."""
        result = MigrationResult(start_time=datetime.now(timezone.utc))
        result.errors = ["Test error"]
        assert result.success is False

    def test_migration_result_success_property_with_graph_failure(self):
        """Test MigrationResult.success with graph import failure."""
        from src.infrastructure.importers.graph_importer import GraphImportResult
        
        result = MigrationResult(start_time=datetime.now(timezone.utc))
        result.graph_result = GraphImportResult(total_processed=10, failure_count=5, success_count=5)
        assert result.success is False

    def test_migration_result_success_property_with_vector_failure(self):
        """Test MigrationResult.success with vector import failure."""
        from src.infrastructure.importers.vector_importer import VectorImportResult
        
        result = MigrationResult(start_time=datetime.now(timezone.utc))
        result.vector_result = VectorImportResult(total_processed=10, failure_count=5, success_count=5)
        assert result.success is False

    def test_migration_result_success_property_all_successful(self):
        """Test MigrationResult.success with all imports successful."""
        from src.infrastructure.importers.graph_importer import GraphImportResult
        from src.infrastructure.importers.vector_importer import VectorImportResult
        
        result = MigrationResult(start_time=datetime.now(timezone.utc))
        result.graph_result = GraphImportResult(total_processed=10, failure_count=0, success_count=10)
        result.vector_result = VectorImportResult(total_processed=10, failure_count=0, success_count=10)
        assert result.success is True

    def test_migration_result_mixed_success_scenarios(self):
        """Test MigrationResult.success with mixed scenarios."""
        from src.infrastructure.importers.graph_importer import GraphImportResult
        from src.infrastructure.importers.vector_importer import VectorImportResult
        
        # Only graph successful
        result1 = MigrationResult(start_time=datetime.now(timezone.utc))
        result1.graph_result = GraphImportResult(total_processed=10, failure_count=0, success_count=10)
        assert result1.success is True
        
        # Only vector successful
        result2 = MigrationResult(start_time=datetime.now(timezone.utc))
        result2.vector_result = VectorImportResult(total_processed=10, failure_count=0, success_count=10)
        assert result2.success is True


class TestDataMigrationServiceInitialization:
    """Test cases for DataMigrationService initialization and configuration."""

    def test_init_with_required_params(self, mock_graph_importer, mock_vector_importer):
        """Test DataMigrationService initialization with required parameters."""
        service = DataMigrationService(
            graph_importer=mock_graph_importer,
            vector_importer=mock_vector_importer
        )
        
        assert service.graph_importer == mock_graph_importer
        assert service.vector_importer == mock_vector_importer
        assert isinstance(service.config, MigrationConfig)

    def test_init_with_custom_config(self, mock_graph_importer, mock_vector_importer, basic_migration_config):
        """Test DataMigrationService initialization with custom config."""
        service = DataMigrationService(
            graph_importer=mock_graph_importer,
            vector_importer=mock_vector_importer,
            config=basic_migration_config
        )
        
        assert service.config == basic_migration_config

    @patch('src.application.services.data_migration_service.BatchProcessor')
    def test_init_creates_batch_processor_with_config(self, mock_batch_processor_class, 
                                                     mock_graph_importer, mock_vector_importer):
        """Test DataMigrationService creates BatchProcessor with correct config."""
        config = MigrationConfig(batch_size=250)
        service = DataMigrationService(
            graph_importer=mock_graph_importer,
            vector_importer=mock_vector_importer,
            config=config
        )
        
        # Verify BatchProcessor was called with correct config
        expected_config = {'batch_size': 250}
        mock_batch_processor_class.assert_called_once()
        call_args = mock_batch_processor_class.call_args
        assert call_args[0][0].batch_size == 250

    @patch('src.application.services.data_migration_service.DataTransformer')
    def test_init_creates_data_transformer(self, mock_data_transformer_class,
                                          mock_graph_importer, mock_vector_importer):
        """Test DataMigrationService creates DataTransformer."""
        service = DataMigrationService(
            graph_importer=mock_graph_importer,
            vector_importer=mock_vector_importer
        )
        
        mock_data_transformer_class.assert_called_once()

    def test_init_with_none_graph_importer(self, mock_vector_importer):
        """Test DataMigrationService initialization with None graph_importer."""
        with pytest.raises(TypeError):
            DataMigrationService(
                graph_importer=None,
                vector_importer=mock_vector_importer
            )

    def test_init_with_none_vector_importer(self, mock_graph_importer):
        """Test DataMigrationService initialization with None vector_importer."""
        with pytest.raises(TypeError):
            DataMigrationService(
                graph_importer=mock_graph_importer,
                vector_importer=None
            )

    @patch('src.application.services.data_migration_service.logger')
    def test_init_logs_initialization(self, mock_logger, mock_graph_importer, mock_vector_importer):
        """Test DataMigrationService logs initialization."""
        service = DataMigrationService(
            graph_importer=mock_graph_importer,
            vector_importer=mock_vector_importer
        )
        
        mock_logger.info.assert_called_with("DataMigrationService initialized successfully")

    def test_default_configuration_values(self, mock_graph_importer, mock_vector_importer):
        """Test default configuration is applied correctly."""
        service = DataMigrationService(
            graph_importer=mock_graph_importer,
            vector_importer=mock_vector_importer
        )
        
        assert service.config.batch_size == 1000
        assert service.config.clear_existing_data is True
        assert service.config.enable_relationships is True

    def test_configuration_propagation_to_batch_processor(self, mock_graph_importer, mock_vector_importer):
        """Test configuration is properly propagated to BatchProcessor."""
        config = MigrationConfig(batch_size=777)
        
        with patch('src.application.services.data_migration_service.BatchProcessor') as mock_bp:
            service = DataMigrationService(
                graph_importer=mock_graph_importer,
                vector_importer=mock_vector_importer,
                config=config
            )
            
            # Verify BatchProcessor config
            call_args = mock_bp.call_args[0][0]
            assert call_args.batch_size == 777

    def test_configuration_isolation(self, mock_graph_importer, mock_vector_importer):
        """Test configuration changes don't affect other instances."""
        config1 = MigrationConfig(batch_size=100)
        config2 = MigrationConfig(batch_size=200)
        
        service1 = DataMigrationService(mock_graph_importer, mock_vector_importer, config1)
        service2 = DataMigrationService(mock_graph_importer, mock_vector_importer, config2)
        
        assert service1.config.batch_size == 100
        assert service2.config.batch_size == 200

    def test_configuration_immutability(self, mock_graph_importer, mock_vector_importer):
        """Test configuration immutability after service creation."""
        config = MigrationConfig(batch_size=100)
        service = DataMigrationService(mock_graph_importer, mock_vector_importer, config)
        
        original_batch_size = service.config.batch_size
        
        # Attempt to modify config (should create new instance due to dataclass)
        try:
            service.config.batch_size = 999
        except AttributeError:
            # Expected for frozen dataclass
            pass
        
        # Verify original config unchanged
        assert service.config.batch_size == original_batch_size


class TestDataMigrationServiceCoreOperations:
    """Test cases for core DataMigrationService operations."""

    def test_migrate_complete_dataset_basic_success(self, migration_service, 
                                                   sample_messages, sample_persons, sample_chat_sessions):
        """Test successful complete dataset migration."""
        result = migration_service.migrate_complete_dataset(
            messages=sample_messages,
            persons=sample_persons,
            chat_sessions=sample_chat_sessions
        )
        
        assert result.success is True
        assert result.graph_result is not None
        assert result.vector_result is not None

    def test_migrate_complete_dataset_with_progress_callback(self, migration_service,
                                                           sample_messages, sample_persons, sample_chat_sessions):
        """Test migration with progress callback."""
        progress_calls = []
        
        def progress_callback(message: str):
            progress_calls.append(message)
        
        result = migration_service.migrate_complete_dataset(
            messages=sample_messages,
            persons=sample_persons,
            chat_sessions=sample_chat_sessions,
            progress_callback=progress_callback
        )
        
        assert result.success is True
        assert len(progress_calls) > 0
        assert any("Starting migration" in call for call in progress_calls)

    def test_migrate_complete_dataset_empty_lists(self, migration_service):
        """Test migration with empty input lists."""
        result = migration_service.migrate_complete_dataset(
            messages=[],
            persons=[],
            chat_sessions=[]
        )
        
        assert result.success is True
        assert result.graph_result.processed == 0
        assert result.vector_result.processed == 0

    def test_migrate_complete_dataset_graph_only(self, migration_service,
                                                sample_messages, sample_persons, sample_chat_sessions):
        """Test migration with graph import only."""
        migration_service.config.enable_vector_import = False
        
        result = migration_service.migrate_complete_dataset(
            messages=sample_messages,
            persons=sample_persons,
            chat_sessions=sample_chat_sessions
        )
        
        assert result.success is True
        assert result.graph_result is not None
        assert result.vector_result is None

    def test_migrate_complete_dataset_vector_only(self, migration_service,
                                                 sample_messages, sample_persons, sample_chat_sessions):
        """Test migration with vector import only."""
        migration_service.config.enable_graph_import = False
        
        result = migration_service.migrate_complete_dataset(
            messages=sample_messages,
            persons=sample_persons,
            chat_sessions=sample_chat_sessions
        )
        
        assert result.success is True
        assert result.graph_result is None
        assert result.vector_result is not None

    def test_migrate_complete_dataset_no_relationships(self, migration_service,
                                                      sample_messages, sample_persons, sample_chat_sessions):
        """Test migration without relationship creation."""
        migration_service.config.enable_relationships = False
        
        result = migration_service.migrate_complete_dataset(
            messages=sample_messages,
            persons=sample_persons,
            chat_sessions=sample_chat_sessions
        )
        
        assert result.success is True
        # Verify no relationship creation was attempted
        migration_service.graph_importer.batch_create_relationships.assert_not_called()

    @patch('src.application.services.data_migration_service.logger')
    def test_migrate_complete_dataset_logging(self, mock_logger, migration_service,
                                            sample_messages, sample_persons, sample_chat_sessions):
        """Test migration logging behavior."""
        result = migration_service.migrate_complete_dataset(
            messages=sample_messages,
            persons=sample_persons,
            chat_sessions=sample_chat_sessions
        )
        
        # Verify logging calls
        mock_logger.info.assert_any_call("Starting complete dataset migration")
        mock_logger.info.assert_any_call("Migration completed successfully")

    def test_migrate_complete_dataset_with_clear_data(self, migration_service,
                                                     sample_messages, sample_persons, sample_chat_sessions):
        """Test migration with data clearing enabled."""
        migration_service.config.clear_existing_data = True
        
        result = migration_service.migrate_complete_dataset(
            messages=sample_messages,
            persons=sample_persons,
            chat_sessions=sample_chat_sessions
        )
        
        # Verify clear operations were called
        migration_service.graph_importer.clear_database.assert_called_once()
        migration_service.vector_importer.clear_all_collections.assert_called_once()

    def test_migrate_complete_dataset_without_clear_data(self, migration_service,
                                                        sample_messages, sample_persons, sample_chat_sessions):
        """Test migration with data clearing disabled."""
        migration_service.config.clear_existing_data = False
        
        result = migration_service.migrate_complete_dataset(
            messages=sample_messages,
            persons=sample_persons,
            chat_sessions=sample_chat_sessions
        )
        
        # Verify clear operations were not called
        migration_service.graph_importer.clear_database.assert_not_called()
        migration_service.vector_importer.clear_all_collections.assert_not_called()


class TestDataMigrationServiceDatabaseOperations:
    """Test cases for database operations."""

    @patch('src.application.services.data_migration_service.logger')
    def test_clear_databases_with_vector_import_enabled(self, mock_logger, migration_service):
        """Test clearing databases with vector import enabled."""
        migration_service.config.enable_vector_import = True
        
        migration_service._clear_databases()
        
        migration_service.graph_importer.clear_database.assert_called_once()
        migration_service.vector_importer.clear_all_collections.assert_called_once()
        mock_logger.info.assert_any_call("Clearing existing databases")

    @patch('src.application.services.data_migration_service.logger')
    def test_clear_databases_with_vector_import_disabled(self, mock_logger, migration_service):
        """Test clearing databases with vector import disabled."""
        migration_service.config.enable_vector_import = False
        
        migration_service._clear_databases()
        
        migration_service.graph_importer.clear_database.assert_called_once()
        migration_service.vector_importer.clear_all_collections.assert_not_called()

    def test_clear_databases_vector_importer_exception(self, migration_service):
        """Test clearing databases with vector importer exception."""
        migration_service.vector_importer.clear_all_collections.side_effect = Exception("Clear failed")
        
        with pytest.raises(Exception, match="Clear failed"):
            migration_service._clear_databases()

    def test_ensure_database_setup_with_vector_import_enabled(self, migration_service):
        """Test ensuring database setup with vector import enabled."""
        migration_service.config.enable_vector_import = True
        
        migration_service._ensure_database_setup()
        
        migration_service.vector_importer.ensure_collections_exist.assert_called_once()

    def test_ensure_database_setup_with_vector_import_disabled(self, migration_service):
        """Test ensuring database setup with vector import disabled."""
        migration_service.config.enable_vector_import = False
        
        migration_service._ensure_database_setup()
        
        migration_service.vector_importer.ensure_collections_exist.assert_not_called()

    def test_ensure_database_setup_vector_importer_exception(self, migration_service):
        """Test ensuring database setup with vector importer exception."""
        migration_service.vector_importer.ensure_collections_exist.side_effect = Exception("Setup failed")
        
        with pytest.raises(Exception, match="Setup failed"):
            migration_service._ensure_database_setup()