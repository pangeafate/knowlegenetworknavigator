"""
Unit tests for Neo4j Schema Manager.

This module tests the schema management functionality including
constraints, indexes, and schema validation for the Knowledge Network Navigator.
"""
import pytest
from unittest.mock import Mock, patch
from typing import Dict, List, Any

from src.infrastructure.databases.neo4j.schema_manager import (
    SchemaManager,
    SchemaError,
    ConstraintError,
    IndexError
)


class TestSchemaManager:
    """Test cases for Neo4j Schema Manager."""

    def setup_method(self):
        """Set up test fixtures."""
        mock_client = Mock()
        self.schema_manager = SchemaManager(mock_client)

    def test_schema_manager_initialization(self):
        """Test SchemaManager initialization with Neo4j client."""
        mock_client = Mock()
        manager = SchemaManager(mock_client)
        assert manager.client == mock_client

    def test_create_person_constraints(self):
        """Test creation of Person node constraints."""
        mock_client = Mock()
        mock_client.write_query.return_value = []
        manager = SchemaManager(mock_client)
        
        result = manager.create_person_constraints()
        
        assert result is True
        # Should call write_query with constraint creation
        assert mock_client.write_query.called
        constraint_query = mock_client.write_query.call_args[0][0]
        assert "CONSTRAINT person_id" in constraint_query
        assert "Person" in constraint_query
        assert "id IS UNIQUE" in constraint_query

    def test_create_message_constraints(self):
        """Test creation of Message node constraints."""
        mock_client = Mock()
        mock_client.write_query.return_value = []
        manager = SchemaManager(mock_client)
        
        result = manager.create_message_constraints()
        
        assert result is True
        constraint_query = mock_client.write_query.call_args[0][0]
        assert "CONSTRAINT message_id" in constraint_query
        assert "Message" in constraint_query
        assert "id IS UNIQUE" in constraint_query

    def test_create_thread_constraints(self):
        """Test creation of Thread node constraints."""
        mock_client = Mock()
        mock_client.write_query.return_value = []
        manager = SchemaManager(mock_client)
        
        result = manager.create_thread_constraints()
        
        assert result is True
        constraint_query = mock_client.write_query.call_args[0][0]
        assert "CONSTRAINT thread_id" in constraint_query
        assert "Thread" in constraint_query
        assert "id IS UNIQUE" in constraint_query

    def test_create_all_constraints(self):
        """Test creation of all node constraints."""
        mock_client = Mock()
        mock_client.write_query.return_value = []
        manager = SchemaManager(mock_client)
        
        result = manager.create_all_constraints()
        
        assert result is True
        # Should be called 3 times (Person, Message, Thread)
        assert mock_client.write_query.call_count == 3

    def test_create_constraint_failure(self):
        """Test constraint creation failure."""
        mock_client = Mock()
        mock_client.write_query.side_effect = Exception("Constraint already exists")
        manager = SchemaManager(mock_client)
        
        with pytest.raises(ConstraintError):
            manager.create_person_constraints()

    def test_create_indexes_for_performance(self):
        """Test creation of performance indexes."""
        mock_client = Mock()
        mock_client.write_query.return_value = []
        manager = SchemaManager(mock_client)
        
        result = manager.create_indexes()
        
        assert result is True
        # Should create indexes for timestamp, name, etc.
        assert mock_client.write_query.call_count >= 3

    def test_create_index_failure(self):
        """Test index creation failure."""
        mock_client = Mock()
        mock_client.write_query.side_effect = Exception("Index creation failed")
        manager = SchemaManager(mock_client)
        
        with pytest.raises(IndexError):
            manager.create_indexes()

    def test_validate_schema_success(self):
        """Test successful schema validation."""
        mock_client = Mock()
        # Mock successful constraint and index queries
        mock_client.read_query.side_effect = [
            [{"name": "person_id"}],  # Person constraints
            [{"name": "message_id"}],  # Message constraints
            [{"name": "thread_id"}],  # Thread constraints
            [{"name": "idx_message_timestamp"}, {"name": "idx_person_name"}, {"name": "idx_message_content"}]  # Indexes
        ]
        manager = SchemaManager(mock_client)
        
        result = manager.validate_schema()
        
        assert result is True

    def test_validate_schema_missing_constraints(self):
        """Test schema validation with missing constraints."""
        mock_client = Mock()
        # Mock missing constraints
        mock_client.read_query.side_effect = [
            [],  # No Person constraints
            [{"name": "message_id"}],  # Message constraints
            [{"name": "thread_id"}],  # Thread constraints
            []  # No indexes
        ]
        manager = SchemaManager(mock_client)
        
        result = manager.validate_schema()
        
        assert result is False

    def test_drop_all_constraints(self):
        """Test dropping all constraints."""
        mock_client = Mock()
        mock_client.read_query.return_value = [
            {"name": "person_id"},
            {"name": "message_id"}, 
            {"name": "thread_id"}
        ]
        mock_client.write_query.return_value = []
        manager = SchemaManager(mock_client)
        
        result = manager.drop_all_constraints()
        
        assert result is True
        # Should call write_query to drop each constraint
        assert mock_client.write_query.call_count >= 3

    def test_drop_all_indexes(self):
        """Test dropping all indexes."""
        mock_client = Mock()
        mock_client.read_query.return_value = [
            {"name": "idx_person_name"},
            {"name": "idx_message_timestamp"}
        ]
        mock_client.write_query.return_value = []
        manager = SchemaManager(mock_client)
        
        result = manager.drop_all_indexes()
        
        assert result is True
        # Should call write_query to drop each index
        assert mock_client.write_query.call_count >= 2

    def test_get_schema_info(self):
        """Test retrieving schema information."""
        mock_client = Mock()
        mock_client.get_schema.return_value = {
            "nodes": ["Person", "Message", "Thread"],
            "relationships": ["SENT", "REPLIED_TO"],
            "constraints": ["person_id", "message_id"],
            "indexes": ["idx_person_name"]
        }
        manager = SchemaManager(mock_client)
        
        schema_info = manager.get_schema_info()
        
        assert "nodes" in schema_info
        assert "relationships" in schema_info
        assert len(schema_info["nodes"]) == 3

    def test_setup_complete_schema(self):
        """Test complete schema setup."""
        mock_client = Mock()
        mock_client.write_query.return_value = []
        manager = SchemaManager(mock_client)
        
        result = manager.setup_complete_schema()
        
        assert result is True
        # Should create constraints and indexes
        assert mock_client.write_query.call_count >= 6

    def test_reset_schema(self):
        """Test complete schema reset."""
        mock_client = Mock()
        mock_client.read_query.return_value = [{"name": "test_constraint"}]
        mock_client.write_query.return_value = []
        manager = SchemaManager(mock_client)
        
        result = manager.reset_schema()
        
        assert result is True
        # Should drop constraints, indexes, then recreate them
        assert mock_client.write_query.call_count >= 2

    def test_verify_constraints_exist(self):
        """Test constraint existence verification."""
        mock_client = Mock()
        mock_client.read_query.return_value = [
            {"name": "person_id"},
            {"name": "message_id"},
            {"name": "thread_id"}
        ]
        manager = SchemaManager(mock_client)
        
        result = manager.verify_constraints_exist()
        
        assert result is True

    def test_verify_indexes_exist(self):
        """Test index existence verification."""
        mock_client = Mock()
        mock_client.read_query.return_value = [
            {"name": "idx_person_name"},
            {"name": "idx_message_timestamp"},
            {"name": "idx_message_content"}
        ]
        manager = SchemaManager(mock_client)
        
        result = manager.verify_indexes_exist()
        
        assert result is True


class TestSchemaError:
    """Test cases for SchemaError exception."""

    def test_schema_error_creation(self):
        """Test SchemaError creation."""
        error = SchemaError("Schema validation failed")
        assert str(error) == "Schema validation failed"


class TestConstraintError:
    """Test cases for ConstraintError exception."""

    def test_constraint_error_creation(self):
        """Test ConstraintError creation."""
        error = ConstraintError("Failed to create constraint")
        assert str(error) == "Failed to create constraint"


class TestIndexError:
    """Test cases for IndexError exception."""

    def test_index_error_creation(self):
        """Test IndexError creation."""
        error = IndexError("Failed to create index")
        assert str(error) == "Failed to create index"