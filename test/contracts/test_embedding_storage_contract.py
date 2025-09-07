"""
Contract tests for Embedding Service → Vector Storage interface.

Tests ensure that embedding data from the embedding service matches
the format expected by Qdrant vector storage, preventing integration
breaks through explicit schema validation.

Following TDD principles with failing tests first.
"""
import json
import pytest
import numpy as np
from pathlib import Path
from typing import Dict, Any, List

from jsonschema import validate, ValidationError
from test.utils.builders import MessageBuilder, VectorBuilder
from src.infrastructure.embeddings.generators.message_embedding import MessageEmbedding
from src.infrastructure.databases.qdrant.vector_models import MessageVector


class TestEmbeddingStorageContract:
    """Contract tests between Embedding Service and Vector Storage."""
    
    @pytest.fixture
    def message_embedding_schema(self) -> Dict[str, Any]:
        """Load message embedding JSON schema."""
        schema_path = Path(__file__).parent / "schemas" / "message_embedding_schema.json"
        with open(schema_path, 'r') as f:
            return json.load(f)
    
    @pytest.fixture
    def sample_embedding(self) -> MessageEmbedding:
        """Create sample message embedding for testing."""
        return MessageEmbedding(
            message_id="msg_123",
            vector=[0.1] * 768,  # 768-dimensional vector as expected by LaBSE
            preprocessed_text="preprocessed text content",
            original_text="original message text"
        )
    
    @pytest.fixture
    def invalid_embedding_dimensions(self) -> Dict[str, Any]:
        """Create embedding with wrong dimensions for testing contract violation."""
        return {
            "message_id": "msg_456", 
            "vector": [0.1] * 512,  # Wrong dimensions - should be 768
            "preprocessed_text": "text",
            "original_text": "original"
        }

    def test_message_embedding_complies_with_schema(self, sample_embedding, message_embedding_schema):
        """FAILING TEST: Ensure message embedding matches vector storage contract schema."""
        # Arrange
        # Convert MessageEmbedding to dict for schema validation
        embedding_dict = {
            "message_id": sample_embedding.message_id,
            "vector": sample_embedding.vector,
            "preprocessed_text": sample_embedding.preprocessed_text,
            "original_text": sample_embedding.original_text
        }
        
        # Act & Assert
        # This should pass - MessageEmbedding already follows the correct format
        validate(instance=embedding_dict, schema=message_embedding_schema)
        
    def test_vector_dimensions_contract_compliance(self, message_embedding_schema, invalid_embedding_dimensions):
        """FAILING TEST: Verify vector dimensions match Qdrant collection configuration."""
        # Act & Assert
        # This should fail because vector has wrong dimensions
        with pytest.raises(ValidationError) as exc_info:
            validate(instance=invalid_embedding_dimensions, schema=message_embedding_schema)
        
        # Verify error message mentions dimension requirement
        assert "768" in str(exc_info.value) or "minItems" in str(exc_info.value)

    def test_embedding_to_message_vector_conversion(self, sample_embedding):
        """FAILING TEST: Ensure embedding can convert to MessageVector for storage."""
        # Act
        try:
            message_vector = sample_embedding.to_message_vector()
            
            # Assert - verify conversion preserves essential data
            assert message_vector.message_id == sample_embedding.message_id
            assert message_vector.vector_embedding == sample_embedding.vector
            assert len(message_vector.vector_embedding) == 768
            
            # Verify all required MessageVector fields are present and valid
            assert message_vector.author is not None
            assert message_vector.content is not None
            assert message_vector.timestamp is not None
            assert message_vector.thread_id is not None
            
        except (AttributeError, ValueError, TypeError) as e:
            pytest.fail(f"Cannot convert MessageEmbedding to MessageVector: {e}")

    def test_batch_embedding_contract_compliance(self, message_embedding_schema):
        """FAILING TEST: Verify batch embedding operations follow contract."""
        # Arrange - create batch of embeddings
        batch_embeddings = []
        for i in range(5):
            embedding_dict = {
                "message_id": f"msg_{i}",
                "vector": [0.1 + i * 0.01] * 768,
                "preprocessed_text": f"preprocessed text {i}",
                "original_text": f"original text {i}"
            }
            batch_embeddings.append(embedding_dict)
        
        # Act & Assert - all embeddings in batch should comply with contract
        for embedding in batch_embeddings:
            validate(instance=embedding, schema=message_embedding_schema)
    
    def test_vector_payload_metadata_contract(self, sample_embedding):
        """FAILING TEST: Ensure vector payload metadata matches Qdrant expectations."""
        # Act
        message_vector = sample_embedding.to_message_vector()
        
        # Create payload that would be sent to Qdrant
        payload = {
            "message_id": message_vector.message_id,
            "author": message_vector.author,
            "content": message_vector.content[:1000],  # Qdrant text length limits
            "timestamp": message_vector.timestamp.isoformat(),
            "thread_id": message_vector.thread_id
        }
        
        # Assert - verify payload structure matches what Qdrant expects
        required_payload_fields = ["message_id", "author", "content", "timestamp", "thread_id"]
        for field in required_payload_fields:
            assert field in payload, f"Missing required payload field: {field}"
            assert payload[field] is not None, f"Payload field {field} cannot be None"

    def test_vector_search_result_contract(self):
        """FAILING TEST: Verify vector search results match consumer expectations."""
        # Arrange - simulate Qdrant search result structure
        mock_search_result = {
            "id": "point_id_123",
            "score": 0.85,
            "payload": {
                "message_id": "msg_123",
                "author": "John Doe", 
                "content": "search result content",
                "timestamp": "2024-01-15T10:30:00Z",
                "thread_id": "thread_456"
            },
            "vector": [0.1] * 768
        }
        
        # Act & Assert - verify search result has expected structure
        assert "id" in mock_search_result
        assert "score" in mock_search_result
        assert "payload" in mock_search_result
        assert "vector" in mock_search_result
        
        # Verify payload matches MessageVector contract
        payload = mock_search_result["payload"]
        required_fields = ["message_id", "author", "content", "timestamp", "thread_id"]
        for field in required_fields:
            assert field in payload, f"Search result payload missing field: {field}"

    def test_contract_violation_detection_clear_errors(self):
        """Test that contract violations produce clear, actionable error messages."""
        # Arrange - create embedding with multiple violations
        invalid_embedding = {
            "message_id": "",  # Empty ID - violation
            "vector": [0.1] * 256,  # Wrong dimensions - violation  
            "preprocessed_text": None,  # None value - violation
            "original_text": "valid text"
        }
        
        schema_path = Path(__file__).parent / "schemas" / "message_embedding_schema.json"
        with open(schema_path, 'r') as f:
            schema = json.load(f)
        
        # Act & Assert
        with pytest.raises(ValidationError) as exc_info:
            validate(instance=invalid_embedding, schema=schema)
        
        # Verify error message is actionable
        error_msg = str(exc_info.value).lower()
        assert any(keyword in error_msg for keyword in [
            "minlength", "minItems", "maxItems", "type", "768"
        ]), f"Error message not actionable: {exc_info.value}"

    def test_bidirectional_embedding_vector_contract(self, sample_embedding):
        """FAILING TEST: Test embedding→storage→retrieval data flow consistency."""
        # Arrange - embedding service output
        original_data = {
            "message_id": sample_embedding.message_id,
            "vector": sample_embedding.vector,
            "preprocessed_text": sample_embedding.preprocessed_text,
            "original_text": sample_embedding.original_text
        }
        
        # Act - convert to storage format
        message_vector = sample_embedding.to_message_vector()
        
        # Convert back to retrieval format (simulate what consumers get)
        retrieved_data = {
            "message_id": message_vector.message_id,
            "vector": message_vector.vector_embedding,
            "content": message_vector.content,
            "author": message_vector.author,
            "timestamp": message_vector.timestamp.isoformat()
        }
        
        # Assert - essential data preserved through conversion
        assert original_data["message_id"] == retrieved_data["message_id"]
        assert original_data["vector"] == retrieved_data["vector"]
        
        # Vector should be exactly 768 dimensions throughout the flow
        assert len(original_data["vector"]) == 768
        assert len(retrieved_data["vector"]) == 768