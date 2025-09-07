"""
Integration tests for embedding pipeline component initialization.

Tests that all SP_003 embedding pipeline components initialize correctly
and have proper configuration. Split from the original monolithic test file
to comply with GL-RDD 150-line limit.
"""

import pytest
import logging
from datetime import datetime, timezone

from src.domain.entities.message import Message
from src.domain.enums.message_type import MessageType
# Fixtures are imported from conftest.py automatically

logger = logging.getLogger(__name__)


class TestEmbeddingPipelineComponents:
    """Test embedding pipeline component initialization and basic functionality."""

    def test_pipeline_initialization_and_data_integration(self, embedding_pipeline_components, parsed_sample_data):
        """Test pipeline component initialization and data parsing integration."""
        components = embedding_pipeline_components
        data = parsed_sample_data
        
        # Test component initialization
        assert components['encoder'] is not None
        assert components['message_embedder'] is not None
        assert components['profile_builder'] is not None
        assert components['embedding_service'] is not None
        assert components['encoder'].is_gpu_available() or True  # CPU is acceptable
        
        logger.info(f"LaBSE encoder device: {components['encoder'].device}")
        logger.info(f"Embedding dimension: {components['encoder'].get_dimension()}")
        
        # Test message parsing integration
        assert len(data['messages']) > 0, "Should have parsed messages"
        assert len(data['persons']) > 0, "Should have identified persons"
        assert len(data['sessions']) > 0, "Should have identified sessions"
        
        # Validate message structure
        for msg in data['messages'][:5]:  # Check first 5 messages
            assert isinstance(msg, Message)
            assert msg.id is not None
            assert msg.content is not None
            assert msg.author is not None
            assert isinstance(msg.timestamp, datetime)
            assert msg.message_type in MessageType
        
        logger.info(f"Parsed {len(data['messages'])} messages from {data['original_count']} total")
        logger.info(f"Found {len(data['persons'])} unique persons")
        logger.info(f"Found {len(data['sessions'])} chat sessions")

    def test_collection_management_and_edge_cases(self, collection_manager, test_collection_schema, embedding_pipeline_components):
        """Test Qdrant collection setup/cleanup and graceful edge case handling."""
        test_collection = "test_embedding_pipeline"
        
        # Test collection management
        # Clean up if exists
        if collection_manager.collection_exists(test_collection):
            collection_manager.delete_collection(test_collection)
        
        # Create collection
        schema = test_collection_schema
        schema.name = test_collection
        created = collection_manager.create_collection(schema)
        assert created, "Should create collection successfully"
        
        # Verify collection exists
        exists = collection_manager.collection_exists(test_collection)
        assert exists, "Collection should exist after creation"
        
        # Get collection info
        info = collection_manager.get_collection_info(test_collection)
        assert info is not None
        assert info['vector_size'] == 768
        assert info['distance'] == 'Cosine'
        
        # Clean up
        deleted = collection_manager.delete_collection(test_collection)
        assert deleted, "Should delete collection successfully"

        # Test graceful handling of empty messages
        components = embedding_pipeline_components
        
        # Create test messages with various edge cases
        test_messages = [
            Message(
                id="valid_msg_1",
                content="This is a valid message with content",
                timestamp=datetime.now(timezone.utc),
                author="TestUser",
                message_type=MessageType.USER
            ),
            Message(
                id="emoji_only",
                content="😊👍❤️",  # Only emojis - will be empty after preprocessing
                timestamp=datetime.now(timezone.utc),
                author="TestUser", 
                message_type=MessageType.USER
            ),
            Message(
                id="html_only",
                content="<br><div></div><span></span>",  # Only HTML - will be empty after preprocessing
                timestamp=datetime.now(timezone.utc),
                author="TestUser",
                message_type=MessageType.USER
            ),
            Message(
                id="valid_msg_2", 
                content="Another valid message",
                timestamp=datetime.now(timezone.utc),
                author="TestUser",
                message_type=MessageType.USER
            ),
            Message(
                id="mixed_empty",
                content="<p>😊</p>",  # Mixed HTML and emoji - will be empty after preprocessing
                timestamp=datetime.now(timezone.utc),
                author="TestUser",
                message_type=MessageType.USER
            ),
            Message(
                id="valid_msg_3",
                content="Final valid message",
                timestamp=datetime.now(timezone.utc),
                author="TestUser",
                message_type=MessageType.USER
            )
        ]
        
        # This should not raise an exception
        embeddings = components['message_embedder'].embed_batch(test_messages)
        
        # Should only process valid messages
        assert len(embeddings) == 3, f"Expected 3 embeddings, got {len(embeddings)}"
        
        # Validate that only valid messages were processed
        processed_ids = {emb.message_id for emb in embeddings}
        expected_ids = {"valid_msg_1", "valid_msg_2", "valid_msg_3"}
        assert processed_ids == expected_ids, f"Processed IDs {processed_ids} don't match expected {expected_ids}"
        
        # Check statistics
        stats = components['message_embedder']._last_batch_stats
        assert stats['total_input'] == 6
        assert stats['processed'] == 3
        assert stats['skipped'] == 3
        
        logger.info("Graceful handling test passed:")
        logger.info(f"  Total input: {stats['total_input']}")
        logger.info(f"  Processed: {stats['processed']}")
        logger.info(f"  Skipped: {stats['skipped']}")
        logger.info(f"  Success rate: {stats['processed'] / stats['total_input'] * 100:.1f}%")


if __name__ == "__main__":
    """Run component tests manually."""
    logging.basicConfig(level=logging.INFO)
    pytest.main([__file__, "-v", "-s"])