"""
Test suite for EmbeddingRepository I/O component.

Tests vector storage operations and external integration logic.
"""
import pytest
from unittest.mock import Mock, MagicMock, call
from typing import List

from src.infrastructure.embedding_ops.embedding_repository import (
    EmbeddingRepository,
    EmbeddingStorageResult,
    ProfileStorageResult
)


class TestEmbeddingRepository:
    """Test suite for embedding repository I/O operations."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.mock_message_embedder = Mock()
        self.mock_profile_builder = Mock()
        self.mock_vector_repository = Mock()
        self.mock_collection_manager = Mock()
        
        self.repository = EmbeddingRepository(
            message_embedder=self.mock_message_embedder,
            profile_builder=self.mock_profile_builder,
            vector_repository=self.mock_vector_repository,
            collection_manager=self.mock_collection_manager
        )
    
    @pytest.mark.parametrize("scenario,mock_response,expected_outcome", [
        (
            "success",
            {
                "success": True,
                "stored_count": 2,
                "failed_count": 0,
                "errors": []
            },
            {
                "success": True,
                "embeddings_stored": 2,
                "total_failed": 0
            }
        ),
        (
            "failure",
            {
                "success": False,
                "stored_count": 0,
                "failed_count": 1,
                "errors": ["Vector storage failed"]
            },
            {
                "success": False,
                "embeddings_stored": 0,
                "total_failed": 1,
                "error_contains": "Vector storage failed"
            }
        )
    ])
    def test_message_embedding_storage(self, scenario, mock_response, expected_outcome):
        """Test message embedding storage in success and failure scenarios."""
        test_embeddings = [
            Mock(message_id="msg_1", vector=[0.1, 0.2, 0.3]),
            Mock(message_id="msg_2", vector=[0.4, 0.5, 0.6]) if scenario == "success" else Mock(message_id="msg_1", vector=[0.1, 0.2, 0.3])
        ]
        
        # Setup mock response
        self.mock_vector_repository.batch_store_embeddings.return_value = Mock(**mock_response)
        
        result = self.repository.store_message_embeddings(test_embeddings[:1 if scenario == "failure" else 2])
        
        assert result.success == expected_outcome["success"]
        assert result.embeddings_stored == expected_outcome["embeddings_stored"]
        assert result.total_failed == expected_outcome["total_failed"]
        
        if "error_contains" in expected_outcome:
            assert expected_outcome["error_contains"] in result.errors
        
        # Verify vector repository was called
        self.mock_vector_repository.batch_store_embeddings.assert_called_once()
    
    @pytest.mark.parametrize("operation_type,test_input,expected_calls", [
        (
            "generate_and_store_messages",
            {
                "test_messages": [Mock(id="msg_1", content="Test message")],
                "mock_generated_embeddings": [Mock(message_id="msg_1", vector=[0.1, 0.2, 0.3])]
            },
            {
                "embedder_method": "embed_batch",
                "storage_method": "batch_store_embeddings",
                "storage_collection": "messages",
                "expected_stored": 1
            }
        ),
        (
            "build_and_store_profiles",
            {
                "test_persons": [Mock(user_id="person_1", name="Test User")],
                "test_embeddings": [Mock(message_id="msg_1", author_id="person_1")],
                "mock_profiles": [Mock(person_id="person_1", aggregated_embedding=[0.1, 0.2, 0.3])]
            },
            {
                "builder_method": "build_profiles",
                "storage_method": "batch_store_profiles",
                "storage_collection": "persons",
                "expected_stored": 1
            }
        )
    ])
    def test_end_to_end_operations(self, operation_type, test_input, expected_calls):
        """Test end-to-end generation/building and storage operations."""
        # Setup common storage mock response
        storage_response = Mock(
            success=True,
            stored_count=expected_calls["expected_stored"],
            failed_count=0,
            errors=[]
        )
        
        if operation_type == "generate_and_store_messages":
            # Setup embedding generation mock
            self.mock_message_embedder.embed_batch.return_value = test_input["mock_generated_embeddings"]
            self.mock_vector_repository.batch_store_embeddings.return_value = storage_response
            
            result = self.repository.generate_and_store_message_embeddings(test_input["test_messages"])
            
            assert result.success is True
            assert result.embeddings_stored == expected_calls["expected_stored"]
            
            # Verify calls
            self.mock_message_embedder.embed_batch.assert_called_once_with(test_input["test_messages"])
            self.mock_vector_repository.batch_store_embeddings.assert_called_once_with(
                test_input["mock_generated_embeddings"], collection=expected_calls["storage_collection"]
            )
            
        elif operation_type == "build_and_store_profiles":
            # Setup profile building mock
            self.mock_profile_builder.build_profiles.return_value = test_input["mock_profiles"]
            self.mock_vector_repository.batch_store_profiles.return_value = storage_response
            
            result = self.repository.build_and_store_person_profiles(
                test_input["test_persons"], test_input["test_embeddings"]
            )
            
            assert result.success is True
            assert result.profiles_stored == expected_calls["expected_stored"]
            
            # Verify calls
            self.mock_profile_builder.build_profiles.assert_called_once_with(
                test_input["test_persons"], test_input["test_embeddings"]
            )
            self.mock_vector_repository.batch_store_profiles.assert_called_once_with(
                test_input["mock_profiles"], collection=expected_calls["storage_collection"]
            )
    
    @pytest.mark.parametrize("scenario,collection_exists_side_effect,create_collection_response,expected_result", [
        (
            "success_creation",
            [False, False],  # Both collections don't exist
            True,  # Creation succeeds
            True
        ),
        (
            "failure_creation",
            [False, False],  # Both collections don't exist
            Exception("Creation failed"),  # Creation fails
            False
        )
    ])
    def test_collection_management(self, scenario, collection_exists_side_effect, create_collection_response, expected_result):
        """Test collection setup, validation, and error handling."""
        self.mock_collection_manager.collection_exists.side_effect = collection_exists_side_effect
        
        if isinstance(create_collection_response, Exception):
            self.mock_collection_manager.create_collection.side_effect = create_collection_response
        else:
            self.mock_collection_manager.create_collection.return_value = create_collection_response
        
        result = self.repository.ensure_collections_exist()
        
        assert result is expected_result
        
        if scenario == "success_creation":
            # Verify collection checks and creation for both collections
            expected_calls = [call("messages"), call("persons")]
            self.mock_collection_manager.collection_exists.assert_has_calls(expected_calls)
            self.mock_collection_manager.create_collection.assert_has_calls(expected_calls)
        elif scenario == "failure_creation":
            # Should still attempt to check and create
            self.mock_collection_manager.collection_exists.assert_called()
            self.mock_collection_manager.create_collection.assert_called()
    
    def test_repository_operations(self):
        """Test retrieval and clearing operations."""
        # Test retrieval
        expected_embeddings = [Mock(message_id="msg_1", vector=[0.1, 0.2, 0.3])]
        self.mock_vector_repository.retrieve_embeddings.return_value = expected_embeddings
        
        result = self.repository.retrieve_message_embeddings(["msg_1"])
        
        assert result == expected_embeddings
        self.mock_vector_repository.retrieve_embeddings.assert_called_once_with(
            ["msg_1"], collection="messages"
        )
        
        # Test clearing
        self.mock_collection_manager.clear_collection.return_value = True
        
        clear_result = self.repository.clear_all_embeddings()
        
        assert clear_result is True
        # Verify both collections were cleared
        expected_calls = [call("messages"), call("persons")]
        self.mock_collection_manager.clear_collection.assert_has_calls(expected_calls)
    
    def test_error_handling_and_edge_cases(self):
        """Test error handling, validation, and concurrent operations."""
        # Test embedding generation errors
        test_messages = [Mock(id="msg_1", content="Test")]
        self.mock_message_embedder.embed_batch.side_effect = Exception("Generation failed")
        
        result = self.repository.generate_and_store_message_embeddings(test_messages)
        
        assert result.success is False
        assert len(result.errors) > 0
        assert "Generation failed" in result.errors[0]
        
        # Reset mock for next test
        self.mock_message_embedder.embed_batch.side_effect = None
        
        # Test dimension validation
        invalid_embeddings = [
            Mock(message_id="msg_1", vector=[0.1, 0.2, 0.3]),  # 3 dimensions
            Mock(message_id="msg_2", vector=[0.4, 0.5])        # 2 dimensions
        ]
        
        dimension_result = self.repository.store_message_embeddings(invalid_embeddings)
        
        assert dimension_result.success is False
        assert "dimension mismatch" in dimension_result.errors[0].lower()
        
        # Test concurrent storage operations
        test_embeddings_batch1 = [Mock(message_id="msg_1", vector=[0.1, 0.2, 0.3])]
        test_embeddings_batch2 = [Mock(message_id="msg_2", vector=[0.4, 0.5, 0.6])]
        
        # Setup successful storage response
        self.mock_vector_repository.batch_store_embeddings.return_value = Mock(
            success=True, stored_count=1, failed_count=0, errors=[]
        )
        
        result1 = self.repository.store_message_embeddings(test_embeddings_batch1)
        result2 = self.repository.store_message_embeddings(test_embeddings_batch2)
        
        assert result1.success is True
        assert result2.success is True
        
        # Verify both batches were processed
        assert self.mock_vector_repository.batch_store_embeddings.call_count >= 2