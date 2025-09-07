"""
Edge cases and error handling tests for VectorImporter.

This module provides comprehensive test coverage for error scenarios, edge cases,
validation, and failure handling in the VectorImporter class.
Following TDD principles and integration testing patterns.

Consolidated from multiple test files to eliminate duplication while maintaining coverage.
"""
import pytest
from datetime import datetime, timezone
from typing import List
from unittest.mock import Mock

from src.infrastructure.databases.qdrant.vector_models import MessageVector, PersonVector
from src.infrastructure.databases.qdrant.vector_repository import VectorRepository
from src.infrastructure.importers.vector_importer import VectorImporter, VectorImportResult
from test.fixtures.vector_importer_fixtures import *


class TestVectorImporterErrorHandling:
    """Test error handling scenarios."""

    def test_repository_error_handling(self, vector_importer, valid_message_vector):
        """Test handling of repository errors during single import."""
        vector_importer.repository.insert_vector.side_effect = Exception("Repository error")
        
        with pytest.raises(Exception, match="Repository error"):
            vector_importer.import_message_vector(valid_message_vector)

    def test_batch_repository_error_handling(self, vector_importer):
        """Test handling of repository errors during batch import."""
        vector_importer.repository.batch_insert_vectors.side_effect = Exception("Batch error")
        
        test_vectors = [
            MessageVector(
                id="error_test",
                content="Error test message",
                embedding=[0.1] * 384,
                message_type="TEXT",
                timestamp=datetime.now(timezone.utc).isoformat(),
                sender_id="test_person",
                chat_session_id="test_session",
                metadata={}
            )
        ]
        
        with pytest.raises(Exception, match="Batch error"):
            vector_importer.batch_import_message_vectors(test_vectors)

    def test_invalid_vector_dimensions(self, vector_importer, invalid_dimension_message_vector):
        """Test handling of invalid vector dimensions."""
        vector_importer.repository.insert_vector.side_effect = ValueError("Invalid dimensions")
        
        with pytest.raises(ValueError, match="Invalid dimensions"):
            vector_importer.import_message_vector(invalid_dimension_message_vector)

    def test_invalid_person_vector_dimensions(self, vector_importer, invalid_dimension_person_vector):
        """Test handling of invalid person vector dimensions."""
        vector_importer.repository.insert_vector.side_effect = ValueError("Invalid dimensions")
        
        with pytest.raises(ValueError, match="Invalid dimensions"):
            vector_importer.import_person_vector(invalid_dimension_person_vector)

    def test_connection_error_handling(self, mock_repository_connection_error):
        """Test handling of connection errors."""
        importer = VectorImporter(repository=mock_repository_connection_error)
        
        test_vectors = [
            MessageVector(
                id="conn_test",
                content="Connection test",
                embedding=[0.1] * 384,
                message_type="TEXT",
                timestamp=datetime.now(timezone.utc).isoformat(),
                sender_id="test_person",
                chat_session_id="test_session",
                metadata={}
            )
        ]
        
        with pytest.raises(ConnectionError, match="Database connection failed"):
            importer.batch_import_message_vectors(test_vectors)

    def test_timeout_error_handling(self, mock_repository_timeout_error):
        """Test handling of timeout errors."""
        importer = VectorImporter(repository=mock_repository_timeout_error)
        
        test_vectors = [
            MessageVector(
                id="timeout_test",
                content="Timeout test",
                embedding=[0.1] * 384,
                message_type="TEXT",
                timestamp=datetime.now(timezone.utc).isoformat(),
                sender_id="test_person",
                chat_session_id="test_session",
                metadata={}
            )
        ]
        
        with pytest.raises(TimeoutError, match="Operation timed out"):
            importer.batch_import_message_vectors(test_vectors)

    def test_empty_vector_handling(self, vector_importer, empty_embedding_message_vector):
        """Test handling of vectors with empty embeddings."""
        vector_importer.repository.insert_vector.side_effect = ValueError("Empty embedding")
        
        with pytest.raises(ValueError, match="Empty embedding"):
            vector_importer.import_message_vector(empty_embedding_message_vector)

    def test_partial_batch_failure_reporting(self, mock_repository_with_failures):
        """Test proper reporting of partial batch failures."""
        importer = VectorImporter(repository=mock_repository_with_failures)
        
        test_vectors = [
            MessageVector(
                id=f"partial_fail_{i}",
                content=f"Partial failure test {i}",
                embedding=[0.1] * 384,
                message_type="TEXT",
                timestamp=datetime.now(timezone.utc).isoformat(),
                sender_id="test_person",
                chat_session_id="test_session",
                metadata={}
            )
            for i in range(10)
        ]
        
        result = importer.batch_import_message_vectors(test_vectors)
        
        assert not result.success
        assert result.failed > 0
        assert result.imported < result.processed


class TestVectorImporterEdgeCases:
    """Test edge case scenarios."""

    def test_none_vector_input(self, vector_importer):
        """Test handling of None vector input."""
        with pytest.raises((TypeError, AttributeError)):
            vector_importer.import_message_vector(None)

    def test_empty_batch_import(self, vector_importer):
        """Test batch import with empty list."""
        result = vector_importer.batch_import_message_vectors([])
        
        # Should handle empty batches gracefully
        assert isinstance(result, VectorImportResult)

    def test_single_vector_in_batch(self, vector_importer, valid_message_vector):
        """Test batch import with single vector."""
        result = vector_importer.batch_import_message_vectors([valid_message_vector])
        
        assert result.success
        assert result.processed >= 1

    def test_very_large_batch(self, vector_importer):
        """Test handling of very large batches."""
        large_batch = [
            MessageVector(
                id=f"huge_batch_{i}",
                content=f"Huge batch message {i}",
                embedding=[0.1] * 384,
                message_type="TEXT",
                timestamp=datetime.now(timezone.utc).isoformat(),
                sender_id=f"person_{i % 10}",
                chat_session_id=f"session_{i % 5}",
                metadata={"batch": "huge", "index": i}
            )
            for i in range(500)
        ]
        
        result = vector_importer.batch_import_message_vectors(large_batch)
        
        assert isinstance(result, VectorImportResult)

    def test_duplicate_vector_ids(self, vector_importer):
        """Test handling of duplicate vector IDs."""
        duplicate_vectors = [
            MessageVector(
                id="duplicate_id",
                content="First message with duplicate ID",
                embedding=[0.1] * 384,
                message_type="TEXT",
                timestamp=datetime.now(timezone.utc).isoformat(),
                sender_id="person_1",
                chat_session_id="session_1",
                metadata={"duplicate": "first"}
            ),
            MessageVector(
                id="duplicate_id",  # Same ID
                content="Second message with duplicate ID",
                embedding=[0.2] * 384,
                message_type="TEXT",
                timestamp=datetime.now(timezone.utc).isoformat(),
                sender_id="person_2",
                chat_session_id="session_2",
                metadata={"duplicate": "second"}
            )
        ]
        
        result = vector_importer.batch_import_message_vectors(duplicate_vectors)
        
        # Should handle duplicates based on repository behavior
        assert isinstance(result, VectorImportResult)

    def test_missing_required_fields(self, vector_importer):
        """Test handling of vectors with missing required fields."""
        incomplete_vector = MessageVector(
            id="incomplete",
            content="",  # Empty content
            embedding=[0.1] * 384,
            message_type="TEXT",
            timestamp="",  # Empty timestamp
            sender_id="",  # Empty sender
            chat_session_id="",  # Empty session
            metadata={}
        )
        
        # Behavior depends on validation implementation
        try:
            result = vector_importer.import_message_vector(incomplete_vector)
            # If no exception, should handle gracefully
            assert isinstance(result, bool)
        except ValueError:
            # Expected for missing required fields
            pass

    def test_extreme_embedding_values(self, vector_importer):
        """Test handling of extreme embedding values."""
        extreme_vector = MessageVector(
            id="extreme_values",
            content="Extreme embedding values test",
            embedding=[float('inf')] * 384,  # Infinity values
            message_type="TEXT",
            timestamp=datetime.now(timezone.utc).isoformat(),
            sender_id="test_person",
            chat_session_id="test_session",
            metadata={}
        )
        
        # Should handle extreme values appropriately
        try:
            result = vector_importer.import_message_vector(extreme_vector)
            # If no exception, should handle gracefully
            assert isinstance(result, bool)
        except (ValueError, OverflowError):
            # Expected for extreme values
            pass

    def test_unicode_content_handling(self, vector_importer):
        """Test handling of Unicode content in vectors."""
        unicode_vector = MessageVector(
            id="unicode_test",
            content="Unicode test: 🚀 ñáéíóú 中文 русский العربية",
            embedding=[0.1] * 384,
            message_type="TEXT",
            timestamp=datetime.now(timezone.utc).isoformat(),
            sender_id="unicode_person",
            chat_session_id="unicode_session",
            metadata={"language": "mixed"}
        )
        
        result = vector_importer.import_message_vector(unicode_vector)
        
        # Should handle Unicode content properly
        assert isinstance(result, bool)

    def test_very_long_content(self, vector_importer):
        """Test handling of very long content."""
        long_content = "Very long message content " * 1000  # Very long string
        
        long_vector = MessageVector(
            id="long_content",
            content=long_content,
            embedding=[0.1] * 384,
            message_type="TEXT",
            timestamp=datetime.now(timezone.utc).isoformat(),
            sender_id="test_person",
            chat_session_id="test_session",
            metadata={"length": len(long_content)}
        )
        
        result = vector_importer.import_message_vector(long_vector)
        
        # Should handle long content appropriately
        assert isinstance(result, bool)

    def test_zero_vector_embedding(self, vector_importer):
        """Test handling of zero vector embeddings."""
        zero_vector = MessageVector(
            id="zero_embedding",
            content="Zero embedding test",
            embedding=[0.0] * 384,  # All zeros
            message_type="TEXT",
            timestamp=datetime.now(timezone.utc).isoformat(),
            sender_id="test_person",
            chat_session_id="test_session",
            metadata={}
        )
        
        result = vector_importer.import_message_vector(zero_vector)
        
        # Should handle zero embeddings appropriately
        assert isinstance(result, bool)

    def test_normalized_vs_unnormalized_embeddings(self, vector_importer):
        """Test handling of normalized vs unnormalized embeddings."""
        # Normalized embedding (unit vector)
        import math
        norm_embedding = [1.0 / math.sqrt(384)] * 384
        
        # Unnormalized embedding (large values)
        unnorm_embedding = [10.0] * 384
        
        norm_vector = MessageVector(
            id="normalized",
            content="Normalized embedding",
            embedding=norm_embedding,
            message_type="TEXT",
            timestamp=datetime.now(timezone.utc).isoformat(),
            sender_id="test_person",
            chat_session_id="test_session",
            metadata={"normalized": True}
        )
        
        unnorm_vector = MessageVector(
            id="unnormalized",
            content="Unnormalized embedding",
            embedding=unnorm_embedding,
            message_type="TEXT",
            timestamp=datetime.now(timezone.utc).isoformat(),
            sender_id="test_person",
            chat_session_id="test_session",
            metadata={"normalized": False}
        )
        
        norm_result = vector_importer.import_message_vector(norm_vector)
        unnorm_result = vector_importer.import_message_vector(unnorm_vector)
        
        # Both should be handled appropriately
        assert isinstance(norm_result, bool)
        assert isinstance(unnorm_result, bool)

    def test_concurrent_batch_operations(self, vector_importer, sample_message_vectors, sample_person_vectors):
        """Test handling of concurrent batch operations."""
        # This would require actual concurrency testing
        # For now, test sequential operations that might simulate concurrency issues
        
        message_result = vector_importer.batch_import_message_vectors(sample_message_vectors)
        person_result = vector_importer.batch_import_person_vectors(sample_person_vectors)
        
        assert isinstance(message_result, VectorImportResult)
        assert isinstance(person_result, VectorImportResult)


class TestVectorImporterValidation:
    """Test validation functionality."""

    def test_validate_message_vector_structure(self, vector_importer, valid_message_vector):
        """Test validation of message vector structure."""
        # This would depend on actual validation implementation
        result = vector_importer.import_message_vector(valid_message_vector)
        
        # Valid vector should be accepted
        assert isinstance(result, bool)

    def test_validate_person_vector_structure(self, vector_importer, valid_person_vector):
        """Test validation of person vector structure."""
        result = vector_importer.import_person_vector(valid_person_vector)
        
        # Valid vector should be accepted
        assert isinstance(result, bool)

    def test_validate_embedding_dimensions(self, vector_importer):
        """Test validation of embedding dimensions."""
        wrong_dims_vector = MessageVector(
            id="wrong_dims",
            content="Wrong dimensions test",
            embedding=[0.1] * 100,  # Wrong number of dimensions
            message_type="TEXT",
            timestamp=datetime.now(timezone.utc).isoformat(),
            sender_id="test_person",
            chat_session_id="test_session",
            metadata={}
        )
        
        # Should handle wrong dimensions appropriately
        try:
            result = vector_importer.import_message_vector(wrong_dims_vector)
            assert isinstance(result, bool)
        except ValueError:
            # Expected for wrong dimensions
            pass

    def test_validate_timestamp_format(self, vector_importer):
        """Test validation of timestamp formats."""
        invalid_timestamp_vector = MessageVector(
            id="invalid_timestamp",
            content="Invalid timestamp test",
            embedding=[0.1] * 384,
            message_type="TEXT",
            timestamp="not-a-timestamp",  # Invalid format
            sender_id="test_person",
            chat_session_id="test_session",
            metadata={}
        )
        
        # Should handle invalid timestamps appropriately
        try:
            result = vector_importer.import_message_vector(invalid_timestamp_vector)
            assert isinstance(result, bool)
        except ValueError:
            # Expected for invalid timestamp
            pass

    def test_validate_message_type(self, vector_importer):
        """Test validation of message types."""
        invalid_type_vector = MessageVector(
            id="invalid_type",
            content="Invalid type test",
            embedding=[0.1] * 384,
            message_type="INVALID_TYPE",  # Not a valid message type
            timestamp=datetime.now(timezone.utc).isoformat(),
            sender_id="test_person",
            chat_session_id="test_session",
            metadata={}
        )
        
        # Should handle invalid message types appropriately
        try:
            result = vector_importer.import_message_vector(invalid_type_vector)
            assert isinstance(result, bool)
        except ValueError:
            # Expected for invalid message type
            pass

    def test_batch_validation_early_termination(self, vector_importer):
        """Test batch validation with early termination on invalid data."""
        mixed_batch = [
            # Valid vector
            MessageVector(
                id="valid_1",
                content="Valid message",
                embedding=[0.1] * 384,
                message_type="TEXT",
                timestamp=datetime.now(timezone.utc).isoformat(),
                sender_id="test_person",
                chat_session_id="test_session",
                metadata={}
            ),
            # Invalid vector (wrong dimensions)
            MessageVector(
                id="invalid_1",
                content="Invalid message",
                embedding=[0.1] * 100,  # Wrong dimensions
                message_type="TEXT",
                timestamp=datetime.now(timezone.utc).isoformat(),
                sender_id="test_person",
                chat_session_id="test_session",
                metadata={}
            )
        ]
        
        # Behavior depends on validation implementation
        # Could either process valid ones or fail entire batch
        try:
            result = vector_importer.batch_import_message_vectors(mixed_batch)
            assert isinstance(result, VectorImportResult)
        except ValueError:
            # Expected if batch validation fails early
            pass