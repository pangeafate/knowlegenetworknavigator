"""
Enhanced unit tests for Neo4j Schema Manager.

Additional comprehensive test cases to achieve 85%+ coverage including
edge cases, error handling, and complex scenarios.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from typing import Dict, List, Any

from src.infrastructure.databases.neo4j.schema_manager import (
    SchemaManager,
    SchemaError,
    ConstraintError,
    IndexError
)
from src.infrastructure.databases.neo4j.neo4j_client import Neo4jQueryError


class TestSchemaManagerErrorScenarios:
    """Test error handling and edge cases for SchemaManager."""
    
    def test_create_person_constraints_with_query_error(self):
        """Test person constraints creation with Neo4jQueryError."""
        # Arrange
        mock_client = Mock()
        mock_client.write_query.side_effect = Neo4jQueryError("Database error")
        manager = SchemaManager(mock_client)
        
        # Act & Assert
        with pytest.raises(ConstraintError) as excinfo:
            manager.create_person_constraints()
        
        assert "Failed to create Person constraints" in str(excinfo.value)
        assert "Database error" in str(excinfo.value)
    
    def test_create_message_constraints_with_generic_exception(self):
        """Test message constraints creation with generic exception."""
        # Arrange
        mock_client = Mock()
        mock_client.write_query.side_effect = RuntimeError("Unexpected error")
        manager = SchemaManager(mock_client)
        
        # Act & Assert
        with pytest.raises(ConstraintError) as excinfo:
            manager.create_message_constraints()
        
        assert "Failed to create Message constraints" in str(excinfo.value)
    
    def test_create_thread_constraints_client_failure(self):
        """Test thread constraints with client communication failure."""
        # Arrange
        mock_client = Mock()
        mock_client.write_query.side_effect = ConnectionError("Connection lost")
        manager = SchemaManager(mock_client)
        
        # Act & Assert
        with pytest.raises(ConstraintError):
            manager.create_thread_constraints()
    
    def test_create_all_constraints_partial_failure(self):
        """Test all constraints creation with partial failure."""
        # Arrange
        mock_client = Mock()
        # First call succeeds, second fails
        mock_client.write_query.side_effect = [None, Exception("Message constraint failed"), None]
        manager = SchemaManager(mock_client)
        
        # Act & Assert
        with pytest.raises(ConstraintError):
            manager.create_all_constraints()
        
        # First constraint should have been called
        assert mock_client.write_query.call_count >= 1
    
    def test_create_indexes_database_connection_error(self):
        """Test index creation with database connection error."""
        # Arrange
        mock_client = Mock()
        mock_client.write_query.side_effect = ConnectionError("Database unreachable")
        manager = SchemaManager(mock_client)
        
        # Act & Assert
        with pytest.raises(IndexError) as excinfo:
            manager.create_indexes()
        
        assert "Failed to create indexes" in str(excinfo.value)
        assert "Database unreachable" in str(excinfo.value)
    
    def test_validate_schema_with_exception(self):
        """Test schema validation when exceptions occur during validation."""
        # Arrange
        mock_client = Mock()
        mock_client.read_query.side_effect = Exception("Query failed")
        manager = SchemaManager(mock_client)
        
        # Act
        result = manager.validate_schema()
        
        # Assert
        assert result is False
    
    def test_check_constraints_exist_query_failure(self):
        """Test constraint checking with query failure."""
        # Arrange
        mock_client = Mock()
        mock_client.read_query.side_effect = RuntimeError("Query execution failed")
        manager = SchemaManager(mock_client)
        
        # Act
        result = manager._check_constraints_exist()
        
        # Assert
        assert result is False
    
    def test_check_indexes_exist_query_failure(self):
        """Test index checking with query failure."""
        # Arrange
        mock_client = Mock()
        mock_client.read_query.side_effect = Exception("Index query failed")
        manager = SchemaManager(mock_client)
        
        # Act
        result = manager._check_indexes_exist()
        
        # Assert
        assert result is False
    
    def test_drop_all_constraints_with_failure(self):
        """Test dropping constraints with some failures."""
        # Arrange
        mock_client = Mock()
        mock_client.read_query.return_value = [
            {"name": "person_id"},
            {"name": "message_id"}
        ]
        mock_client.write_query.side_effect = Exception("Drop failed")
        manager = SchemaManager(mock_client)
        
        # Act
        result = manager.drop_all_constraints()
        
        # Assert
        assert result is False
    
    def test_drop_all_constraints_with_none_name(self):
        """Test dropping constraints when some have None names."""
        # Arrange
        mock_client = Mock()
        mock_client.read_query.return_value = [
            {"name": "person_id"},
            {"name": None},  # Invalid constraint
            {"name": "message_id"}
        ]
        mock_client.write_query.return_value = []
        manager = SchemaManager(mock_client)
        
        # Act
        result = manager.drop_all_constraints()
        
        # Assert
        assert result is True
        # Should only drop 2 constraints (skip the None one)
        assert mock_client.write_query.call_count == 2
    
    def test_drop_all_indexes_with_mixed_types(self):
        """Test dropping indexes with mixed index types."""
        # Arrange
        mock_client = Mock()
        mock_client.read_query.return_value = [
            {"name": "idx_person_name", "type": "BTREE"},
            {"name": "system_index", "type": "LOOKUP"},  # Should be skipped
            {"name": "idx_message_content", "type": "BTREE"},
            {"name": "other_index"}  # No type specified
        ]
        mock_client.write_query.return_value = []
        manager = SchemaManager(mock_client)
        
        # Act
        result = manager.drop_all_indexes()
        
        # Assert
        assert result is True
        # Should only drop indexes starting with idx_
        assert mock_client.write_query.call_count == 2
    
    def test_drop_all_indexes_exception_handling(self):
        """Test index dropping with exception handling."""
        # Arrange
        mock_client = Mock()
        mock_client.read_query.side_effect = Exception("Cannot list indexes")
        manager = SchemaManager(mock_client)
        
        # Act
        result = manager.drop_all_indexes()
        
        # Assert
        assert result is False
    
    def test_get_schema_info_with_client_error(self):
        """Test schema info retrieval with client error."""
        # Arrange
        mock_client = Mock()
        mock_client.get_schema.side_effect = Exception("Schema query failed")
        manager = SchemaManager(mock_client)
        
        # Act
        result = manager.get_schema_info()
        
        # Assert
        assert result == {}
    
    def test_setup_complete_schema_constraint_failure(self):
        """Test complete schema setup with constraint failure."""
        # Arrange
        mock_client = Mock()
        # First few calls succeed (constraints), then indexes fail
        mock_client.write_query.side_effect = [None, None, None, Exception("Index failed")]
        manager = SchemaManager(mock_client)
        
        # Act & Assert
        with pytest.raises(SchemaError) as excinfo:
            manager.setup_complete_schema()
        
        assert "Schema setup failed" in str(excinfo.value)
    
    def test_setup_complete_schema_index_failure(self):
        """Test complete schema setup with index creation failure."""
        # Arrange
        mock_client = Mock()
        
        def side_effect(*args):
            query = args[0] if args else ""
            if "INDEX" in query:
                raise Exception("Index creation failed")
            return None
        
        mock_client.write_query.side_effect = side_effect
        manager = SchemaManager(mock_client)
        
        # Act & Assert
        with pytest.raises(SchemaError):
            manager.setup_complete_schema()
    
    def test_reset_schema_drop_failure(self):
        """Test schema reset with drop operation failure."""
        # Arrange
        mock_client = Mock()
        mock_client.read_query.return_value = [{"name": "test_constraint"}]
        mock_client.write_query.side_effect = Exception("Drop operation failed")
        manager = SchemaManager(mock_client)
        
        # Act
        result = manager.reset_schema()
        
        # Assert
        assert result is False
    
    def test_reset_schema_recreation_failure(self):
        """Test schema reset with recreation failure."""
        # Arrange
        mock_client = Mock()
        
        def side_effect(*args):
            query = args[0] if args else ""
            if "DROP" in query:
                return None  # Drop succeeds
            else:
                raise Exception("Recreation failed")  # Recreation fails
        
        mock_client.read_query.return_value = []  # No existing constraints/indexes
        mock_client.write_query.side_effect = side_effect
        manager = SchemaManager(mock_client)
        
        # Act
        result = manager.reset_schema()
        
        # Assert
        assert result is False


class TestSchemaManagerEdgeCases:
    """Test edge cases and boundary conditions."""
    
    def test_validate_schema_empty_database(self):
        """Test schema validation on empty database."""
        # Arrange
        mock_client = Mock()
        mock_client.read_query.return_value = []  # No constraints or indexes
        manager = SchemaManager(mock_client)
        
        # Act
        result = manager.validate_schema()
        
        # Assert
        assert result is False
    
    def test_check_constraints_exist_partial_constraints(self):
        """Test constraint checking with only some constraints present."""
        # Arrange
        mock_client = Mock()
        mock_client.read_query.side_effect = [
            [{"name": "person_id"}],  # Person constraints exist
            [],  # No Message constraints
            [{"name": "thread_id"}]   # Thread constraints exist
        ]
        manager = SchemaManager(mock_client)
        
        # Act
        result = manager._check_constraints_exist()
        
        # Assert
        assert result is False  # Not all required constraints exist
    
    def test_check_indexes_exist_missing_required_indexes(self):
        """Test index checking with missing required indexes."""
        # Arrange
        mock_client = Mock()
        mock_client.read_query.return_value = [
            {"name": "idx_person_name"},
            {"name": "some_other_index"},
            # Missing: idx_message_timestamp, idx_message_content
        ]
        manager = SchemaManager(mock_client)
        
        # Act
        result = manager._check_indexes_exist()
        
        # Assert
        assert result is False
    
    def test_drop_all_constraints_empty_result(self):
        """Test dropping constraints when none exist."""
        # Arrange
        mock_client = Mock()
        mock_client.read_query.return_value = []
        mock_client.write_query.return_value = []
        manager = SchemaManager(mock_client)
        
        # Act
        result = manager.drop_all_constraints()
        
        # Assert
        assert result is True
        mock_client.write_query.assert_not_called()
    
    def test_drop_all_indexes_empty_result(self):
        """Test dropping indexes when none exist."""
        # Arrange
        mock_client = Mock()
        mock_client.read_query.return_value = []
        mock_client.write_query.return_value = []
        manager = SchemaManager(mock_client)
        
        # Act
        result = manager.drop_all_indexes()
        
        # Assert
        assert result is True
        mock_client.write_query.assert_not_called()
    
    def test_verify_constraints_exist_all_present(self):
        """Test verification when all constraints are present."""
        # Arrange
        mock_client = Mock()
        mock_client.read_query.side_effect = [
            [{"name": "person_id"}],
            [{"name": "message_id"}],
            [{"name": "thread_id"}]
        ]
        manager = SchemaManager(mock_client)
        
        # Act
        result = manager.verify_constraints_exist()
        
        # Assert
        assert result is True
    
    def test_verify_indexes_exist_all_present(self):
        """Test verification when all required indexes are present."""
        # Arrange
        mock_client = Mock()
        mock_client.read_query.return_value = [
            {"name": "idx_message_timestamp"},
            {"name": "idx_person_name"},
            {"name": "idx_message_content"},
            {"name": "other_index"}  # Extra index is fine
        ]
        manager = SchemaManager(mock_client)
        
        # Act
        result = manager.verify_indexes_exist()
        
        # Assert
        assert result is True