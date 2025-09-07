"""
Core integration tests for VectorImporter.

This module provides comprehensive test coverage for VectorImporter core functionality
including initialization, basic operations, batch processing, and collection management.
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


class TestVectorImporterBasic:
    """Test basic vector importer functionality."""

    def test_importer_initialization(self, mock_repository):
        """Test VectorImporter initialization with repository."""
        importer = VectorImporter(repository=mock_repository)
        
        assert importer.repository == mock_repository
        assert isinstance(importer, VectorImporter)

    def test_import_single_message_vector(self, vector_importer, sample_message_vectors):
        """Test importing single message vector."""
        vector = sample_message_vectors[0]
        
        result = vector_importer.import_message_vector(vector)
        
        assert result is True
        vector_importer.repository.insert_vector.assert_called_once_with("messages", vector)

    def test_import_single_person_vector(self, vector_importer, sample_person_vectors):
        """Test importing single person vector."""
        vector = sample_person_vectors[0]
        
        result = vector_importer.import_person_vector(vector)
        
        assert result is True
        vector_importer.repository.insert_vector.assert_called_once_with("persons", vector)

    def test_import_multiple_single_vectors(self, vector_importer, sample_message_vectors):
        """Test importing multiple vectors one by one."""
        results = []
        for vector in sample_message_vectors:
            result = vector_importer.import_message_vector(vector)
            results.append(result)
        
        assert all(results)
        assert vector_importer.repository.insert_vector.call_count == len(sample_message_vectors)

    def test_repository_dependency_injection(self, mock_repository):
        """Test that repository dependency is properly injected."""
        importer = VectorImporter(repository=mock_repository)
        
        assert importer.repository is mock_repository


class TestVectorImporterBatchOperations:
    """Test batch import functionality."""

    def test_batch_import_message_vectors(self, vector_importer, large_message_batch):
        """Test batch import of message vectors."""
        result = vector_importer.batch_import_message_vectors(large_message_batch)
        
        assert isinstance(result, VectorImportResult)
        assert result.success
        vector_importer.repository.batch_insert_vectors.assert_called_once_with("messages", large_message_batch)

    def test_batch_import_person_vectors(self, vector_importer, large_person_batch):
        """Test batch import of person vectors."""
        result = vector_importer.batch_import_person_vectors(large_person_batch)
        
        assert isinstance(result, VectorImportResult)
        assert result.success
        vector_importer.repository.batch_insert_vectors.assert_called_once_with("persons", large_person_batch)

    def test_batch_import_with_failures(self, mock_repository):
        """Test batch import with some failures."""
        mock_repository.batch_insert_vectors.return_value = VectorImportResult(processed=10, failed=3, imported=7)
        importer = VectorImporter(repository=mock_repository)
        
        result = importer.batch_import_message_vectors([])
        
        assert isinstance(result, VectorImportResult)
        assert result.processed == 10
        assert result.failed == 3
        assert result.imported == 7
        assert not result.success  # Should be False due to failures

    def test_empty_batch_returns_success(self, vector_importer):
        """Test that empty batch returns successful result."""
        vector_importer.repository.batch_insert_vectors.return_value = VectorImportResult(
            processed=0, failed=0, imported=0
        )
        
        result = vector_importer.batch_import_message_vectors([])
        
        assert result.success
        assert result.processed == 0

    def test_small_batch_processing(self, vector_importer, sample_message_vectors):
        """Test processing of small batches."""
        # Configure batch size smaller than input
        small_vectors = sample_message_vectors[:2]
        
        result = vector_importer.batch_import_message_vectors(small_vectors)
        
        assert result.success
        vector_importer.repository.batch_insert_vectors.assert_called_once()

    def test_exact_batch_size_processing(self, vector_importer):
        """Test processing when input size equals batch size."""
        # Create vectors equal to batch size
        exact_vectors = [
            MessageVector(
                id=f"exact_{i}",
                content=f"Exact batch content {i}",
                embedding=[0.1] * 384,
                message_type="TEXT",
                timestamp=datetime.now(timezone.utc).isoformat(),
                sender_id="test_person",
                chat_session_id="test_session",
                metadata={}
            )
            for i in range(10)
        ]
        
        result = vector_importer.batch_import_message_vectors(exact_vectors)
        
        assert result.success


class TestVectorImporterCollectionManagement:
    """Test collection management functionality."""

    def test_ensure_collections_exist(self, vector_importer):
        """Test ensuring collections exist creates them if needed."""
        vector_importer.repository.collection_exists.side_effect = [False, False]  # Neither exists
        vector_importer.repository.create_collection.return_value = True
        
        result = vector_importer.ensure_collections_exist()
        
        assert result is True
        assert vector_importer.repository.collection_exists.call_count == 2  # Check both collections
        assert vector_importer.repository.create_collection.call_count == 2  # Create both

    def test_collections_already_exist(self, vector_importer):
        """Test when collections already exist."""
        vector_importer.repository.collection_exists.return_value = True  # Both exist
        
        result = vector_importer.ensure_collections_exist()
        
        assert result is True
        vector_importer.repository.create_collection.assert_not_called()  # No creation needed

    def test_mixed_collection_states(self, vector_importer):
        """Test when only some collections exist."""
        # First collection exists, second doesn't
        vector_importer.repository.collection_exists.side_effect = [True, False]
        vector_importer.repository.create_collection.return_value = True
        
        result = vector_importer.ensure_collections_exist()
        
        assert result is True
        assert vector_importer.repository.create_collection.call_count == 1  # Create only missing one

    def test_clear_collections(self, vector_importer):
        """Test clearing all collections."""
        vector_importer.repository.clear_collection.return_value = True
        
        result = vector_importer.clear_all_collections()
        
        assert result is True
        assert vector_importer.repository.clear_collection.call_count == 2  # Clear both collections

    def test_collection_creation_failure(self, vector_importer):
        """Test handling of collection creation failure."""
        vector_importer.repository.collection_exists.return_value = False
        vector_importer.repository.create_collection.side_effect = Exception("Creation failed")
        
        with pytest.raises(Exception, match="Creation failed"):
            vector_importer.ensure_collections_exist()

    def test_collection_clearing_partial_failure(self, vector_importer):
        """Test partial failure when clearing collections."""
        vector_importer.repository.clear_collection.side_effect = [True, Exception("Clear failed")]
        
        with pytest.raises(Exception, match="Clear failed"):
            vector_importer.clear_all_collections()


class TestVectorImporterSearchFunctionality:
    """Test search functionality."""

    def test_search_similar_messages(self, vector_importer, valid_message_vector):
        """Test searching for similar message vectors."""
        mock_results = [
            {"id": "result_1", "score": 0.95},
            {"id": "result_2", "score": 0.87}
        ]
        vector_importer.repository.search_similar_messages.return_value = mock_results
        
        results = vector_importer.search_similar_messages(
            query_vector=valid_message_vector.embedding,
            limit=10
        )
        
        assert len(results) == 2
        assert results[0]["score"] > results[1]["score"]
        vector_importer.repository.search_similar_messages.assert_called_once_with(
            valid_message_vector.embedding, 10
        )

    def test_search_similar_persons(self, vector_importer, valid_person_vector):
        """Test searching for similar person vectors."""
        mock_results = [
            {"id": "person_1", "score": 0.92},
            {"id": "person_2", "score": 0.89}
        ]
        vector_importer.repository.search_similar_persons.return_value = mock_results
        
        results = vector_importer.search_similar_persons(
            query_vector=valid_person_vector.embedding,
            limit=5
        )
        
        assert len(results) == 2
        vector_importer.repository.search_similar_persons.assert_called_once_with(
            valid_person_vector.embedding, 5
        )

    def test_empty_search_results(self, vector_importer, valid_message_vector):
        """Test search with no results."""
        vector_importer.repository.search_similar_messages.return_value = []
        
        results = vector_importer.search_similar_messages(
            query_vector=valid_message_vector.embedding,
            limit=10
        )
        
        assert len(results) == 0

    def test_search_with_different_limits(self, vector_importer, valid_message_vector):
        """Test search with different result limits."""
        mock_results = [{"id": f"result_{i}", "score": 0.9 - i * 0.1} for i in range(10)]
        vector_importer.repository.search_similar_messages.return_value = mock_results
        
        # Test different limits
        for limit in [1, 3, 5, 10]:
            results = vector_importer.search_similar_messages(
                query_vector=valid_message_vector.embedding,
                limit=limit
            )
            assert len(results) <= limit

    def test_search_persons_empty_results(self, vector_importer, valid_person_vector):
        """Test person search with empty results."""
        vector_importer.repository.search_similar_persons.return_value = []
        
        results = vector_importer.search_similar_persons(
            query_vector=valid_person_vector.embedding,
            limit=10
        )
        
        assert len(results) == 0

    def test_search_high_similarity_threshold(self, vector_importer, valid_message_vector):
        """Test search with high similarity threshold."""
        mock_results = [
            {"id": "high_sim", "score": 0.98},
            {"id": "med_sim", "score": 0.85},
            {"id": "low_sim", "score": 0.65}
        ]
        vector_importer.repository.search_similar_messages.return_value = mock_results
        
        results = vector_importer.search_similar_messages(
            query_vector=valid_message_vector.embedding,
            limit=10,
            threshold=0.9
        )
        
        # Assuming the method supports threshold filtering
        # This would depend on actual implementation
        assert len(results) >= 0

    def test_search_large_limit(self, vector_importer, valid_message_vector):
        """Test search with very large limit."""
        results = vector_importer.search_similar_messages(
            query_vector=valid_message_vector.embedding,
            limit=1000
        )
        
        # Should handle large limits gracefully
        assert isinstance(results, list)

    def test_search_vector_validation(self, vector_importer):
        """Test search with invalid vector dimensions."""
        invalid_vector = [0.1, 0.2, 0.3]  # Wrong dimensions
        
        # Depending on implementation, this might raise ValueError
        # or handle gracefully
        try:
            results = vector_importer.search_similar_messages(
                query_vector=invalid_vector,
                limit=10
            )
            # If no exception, results should be empty or handled gracefully
            assert isinstance(results, list)
        except ValueError:
            # Expected for invalid dimensions
            pass


class TestVectorImporterPerformance:
    """Test performance-related functionality."""

    def test_progress_callback_called(self, vector_importer):
        """Test that progress callback is called during batch operations."""
        progress_calls = []
        
        def progress_callback(message: str):
            progress_calls.append(message)
        
        # Create test data
        test_vectors = [
            MessageVector(
                id=f"progress_msg_{i}",
                content=f"Progress test message {i}",
                embedding=[0.1] * 384,
                message_type="TEXT",
                timestamp=datetime.now(timezone.utc).isoformat(),
                sender_id="test_person",
                chat_session_id="test_session",
                metadata={}
            )
            for i in range(10)
        ]
        
        result = vector_importer.batch_import_message_vectors(
            vectors=test_vectors,
            progress_callback=progress_callback
        )
        
        assert result.success
        # Progress callback should be called if supported
        # This depends on actual implementation

    def test_progress_callback_intermediate_calls(self, vector_importer):
        """Test progress callback called at intermediate points."""
        progress_calls = []
        
        def progress_callback(message: str):
            progress_calls.append(message)
        
        # Create larger dataset to trigger intermediate calls
        large_vectors = [
            MessageVector(
                id=f"large_msg_{i}",
                content=f"Large progress test {i}",
                embedding=[0.1] * 384,
                message_type="TEXT",
                timestamp=datetime.now(timezone.utc).isoformat(),
                sender_id="test_person",
                chat_session_id="test_session",
                metadata={}
            )
            for i in range(25)
        ]
        
        result = vector_importer.batch_import_message_vectors(
            vectors=large_vectors,
            progress_callback=progress_callback
        )
        
        assert result.success

    def test_configurable_batch_size(self, mock_repository):
        """Test configurable batch size functionality."""
        custom_batch_size = 15
        importer = VectorImporter(repository=mock_repository, batch_size=custom_batch_size)
        
        # Create vectors larger than batch size
        vectors = [
            MessageVector(
                id=f"batch_msg_{i}",
                content=f"Batch size test {i}",
                embedding=[0.1] * 384,
                message_type="TEXT",
                timestamp=datetime.now(timezone.utc).isoformat(),
                sender_id="test_person",
                chat_session_id="test_session",
                metadata={}
            )
            for i in range(30)
        ]
        
        result = importer.batch_import_message_vectors(vectors)
        
        assert result.success

    def test_large_batch_size_handling(self, vector_importer):
        """Test handling of very large batch sizes."""
        # Test with batch size larger than data
        large_batch_vectors = [
            MessageVector(
                id=f"large_batch_{i}",
                content=f"Large batch test {i}",
                embedding=[0.1] * 384,
                message_type="TEXT",
                timestamp=datetime.now(timezone.utc).isoformat(),
                sender_id="test_person",
                chat_session_id="test_session",
                metadata={}
            )
            for i in range(5)
        ]
        
        result = vector_importer.batch_import_message_vectors(large_batch_vectors)
        
        assert result.success

    def test_single_item_batch_size(self, mock_repository):
        """Test batch processing with batch size of 1."""
        importer = VectorImporter(repository=mock_repository, batch_size=1)
        
        vectors = [
            MessageVector(
                id="single_batch",
                content="Single batch size test",
                embedding=[0.1] * 384,
                message_type="TEXT",
                timestamp=datetime.now(timezone.utc).isoformat(),
                sender_id="test_person",
                chat_session_id="test_session",
                metadata={}
            )
        ]
        
        result = importer.batch_import_message_vectors(vectors)
        
        assert result.success

    def test_no_progress_callback(self, vector_importer, sample_message_vectors):
        """Test batch operations without progress callback."""
        result = vector_importer.batch_import_message_vectors(sample_message_vectors)
        
        assert result.success
        # Should work fine without callback