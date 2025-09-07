"""
Unit tests for Qdrant collection manager.

This module tests the collection management functionality for Qdrant,
following TDD principles.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from typing import Dict, Any
from qdrant_client.models import Distance, VectorParams, CollectionInfo

from src.infrastructure.databases.qdrant.collection_manager import (
    CollectionManager,
    CollectionSchema,
    QdrantOperationError
)


class TestCollectionSchema:
    """Test cases for CollectionSchema data model."""

    def test_collection_schema_creation(self):
        """Test CollectionSchema creation with valid parameters."""
        schema = CollectionSchema(
            name="test_collection",
            vector_size=768,
            distance="Cosine",
            payload_schema={
                "message_id": "string",
                "content": "string",
                "timestamp": "integer"
            }
        )
        
        assert schema.name == "test_collection"
        assert schema.vector_size == 768
        assert schema.distance == "Cosine"
        assert schema.payload_schema["message_id"] == "string"

    def test_collection_schema_to_dict(self):
        """Test CollectionSchema serialization to dictionary."""
        schema = CollectionSchema(
            name="messages",
            vector_size=768,
            distance="Cosine",
            payload_schema={"content": "string"}
        )
        
        result = schema.to_dict()
        
        assert result["name"] == "messages"
        assert result["vector_size"] == 768
        assert result["distance"] == "Cosine"
        assert result["payload_schema"]["content"] == "string"

    def test_collection_schema_validation_invalid_distance(self):
        """Test CollectionSchema validation with invalid distance metric."""
        with pytest.raises(ValueError):
            CollectionSchema(
                name="test",
                vector_size=768,
                distance="InvalidDistance",
                payload_schema={}
            )

    def test_collection_schema_validation_invalid_vector_size(self):
        """Test CollectionSchema validation with invalid vector size."""
        with pytest.raises(ValueError):
            CollectionSchema(
                name="test",
                vector_size=0,
                distance="Cosine",
                payload_schema={}
            )


class TestCollectionManager:
    """Test cases for CollectionManager."""

    def setup_method(self):
        """Set up test fixtures."""
        self.mock_client = Mock()
        self.manager = CollectionManager(self.mock_client)

    def test_collection_manager_initialization(self):
        """Test CollectionManager initialization."""
        client = Mock()
        manager = CollectionManager(client)
        
        assert manager.client == client

    def test_get_default_schemas(self):
        """Test getting default collection schemas."""
        schemas = self.manager.get_default_schemas()
        
        assert len(schemas) == 3
        assert "messages" in schemas
        assert "persons" in schemas
        assert "threads" in schemas
        
        # Verify messages schema
        messages_schema = schemas["messages"]
        assert messages_schema.name == "messages"
        assert messages_schema.vector_size == 768
        assert messages_schema.distance == "Cosine"
        assert "message_id" in messages_schema.payload_schema

    def test_collection_exists_true(self):
        """Test checking if collection exists when it does."""
        mock_info = Mock(spec=CollectionInfo)
        self.mock_client.get_collection.return_value = mock_info
        
        exists = self.manager.collection_exists("test_collection")
        
        assert exists is True
        self.mock_client.get_collection.assert_called_once_with("test_collection")

    def test_collection_exists_false(self):
        """Test checking if collection exists when it doesn't."""
        self.mock_client.get_collection.side_effect = Exception("Collection not found")
        
        exists = self.manager.collection_exists("nonexistent_collection")
        
        assert exists is False

    def test_create_collection_success(self):
        """Test successful collection creation."""
        schema = CollectionSchema(
            name="test_collection",
            vector_size=768,
            distance="Cosine",
            payload_schema={"field": "string"}
        )
        
        self.mock_client.create_collection.return_value = True
        
        result = self.manager.create_collection(schema)
        
        assert result is True
        self.mock_client.create_collection.assert_called_once()

    def test_create_collection_failure(self):
        """Test collection creation failure."""
        schema = CollectionSchema(
            name="test_collection",
            vector_size=768,
            distance="Cosine",
            payload_schema={}
        )
        
        self.mock_client.create_collection.side_effect = Exception("Creation failed")
        
        with pytest.raises(QdrantOperationError):
            self.manager.create_collection(schema)

    def test_delete_collection_success(self):
        """Test successful collection deletion."""
        self.mock_client.delete_collection.return_value = True
        
        result = self.manager.delete_collection("test_collection")
        
        assert result is True
        self.mock_client.delete_collection.assert_called_once_with("test_collection")

    def test_delete_collection_failure(self):
        """Test collection deletion failure."""
        self.mock_client.delete_collection.side_effect = Exception("Deletion failed")
        
        with pytest.raises(QdrantOperationError):
            self.manager.delete_collection("test_collection")

    def test_get_collection_info_success(self):
        """Test successful collection info retrieval."""
        mock_info = Mock(spec=CollectionInfo)
        self.mock_client.get_collection.return_value = mock_info
        
        info = self.manager.get_collection_info("test_collection")
        
        assert info == mock_info
        self.mock_client.get_collection.assert_called_once_with("test_collection")

    def test_get_collection_info_not_found(self):
        """Test collection info retrieval when collection doesn't exist."""
        self.mock_client.get_collection.side_effect = Exception("Not found")
        
        info = self.manager.get_collection_info("nonexistent")
        
        assert info is None

    def test_setup_all_collections_success(self):
        """Test setting up all default collections successfully."""
        # Mock collection existence checks - none exist
        self.mock_client.get_collection.side_effect = Exception("Not found")
        self.mock_client.create_collection.return_value = True
        
        result = self.manager.setup_all_collections()
        
        assert result is True
        assert self.mock_client.create_collection.call_count == 3  # messages, persons, threads

    def test_setup_all_collections_skip_existing(self):
        """Test setting up collections skips existing ones."""
        # Mock messages collection exists, others don't
        def mock_get_collection(name):
            if name == "messages":
                return Mock(spec=CollectionInfo)
            raise Exception("Not found")
        
        self.mock_client.get_collection.side_effect = mock_get_collection
        self.mock_client.create_collection.return_value = True
        
        result = self.manager.setup_all_collections()
        
        assert result is True
        assert self.mock_client.create_collection.call_count == 2  # Only persons and threads

    def test_setup_all_collections_partial_failure(self):
        """Test setup with partial failures raises error."""
        self.mock_client.get_collection.side_effect = Exception("Not found")
        self.mock_client.create_collection.side_effect = [True, Exception("Failed"), True]
        
        with pytest.raises(QdrantOperationError):
            self.manager.setup_all_collections()

    def test_list_collections(self):
        """Test listing all collections."""
        mock_collection_1 = Mock()
        mock_collection_1.name = "messages"
        mock_collection_2 = Mock()
        mock_collection_2.name = "persons"
        mock_collection_3 = Mock()
        mock_collection_3.name = "threads"
        
        mock_response = Mock()
        mock_response.collections = [mock_collection_1, mock_collection_2, mock_collection_3]
        self.mock_client.get_collections.return_value = mock_response
        
        collections = self.manager.list_collections()
        
        assert len(collections) == 3
        assert any(c.name == "messages" for c in collections)
        self.mock_client.get_collections.assert_called_once()

    def test_validate_collection_schema_valid(self):
        """Test schema validation with valid schema."""
        schema = CollectionSchema(
            name="valid_collection",
            vector_size=768,
            distance="Cosine",
            payload_schema={"field": "string"}
        )
        
        # Should not raise any exception
        is_valid = self.manager.validate_collection_schema(schema)
        assert is_valid is True

    def test_validate_collection_schema_invalid_name(self):
        """Test schema validation with invalid collection name."""
        # The validation is done in __post_init__, so the exception is raised during creation
        with pytest.raises(ValueError):
            CollectionSchema(
                name="",  # Invalid empty name
                vector_size=768,
                distance="Cosine",
                payload_schema={}
            )