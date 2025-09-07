"""
Unit tests for Qdrant vector repository.

This module tests the vector repository functionality for Qdrant operations,
following TDD principles.
"""
import pytest
from unittest.mock import Mock, MagicMock
from typing import List, Dict, Any
import numpy as np
from datetime import datetime

from src.infrastructure.databases.qdrant.vector_repository import (
    VectorRepository,
    SearchResult,
    QdrantOperationError
)
from src.infrastructure.databases.qdrant.vector_models import (
    VectorRecord,
    VectorPayload,
    MessageVector,
    PersonVector,
    ThreadVector
)


class TestSearchResult:
    """Test cases for SearchResult data model."""

    def test_search_result_creation(self):
        """Test SearchResult creation with valid parameters."""
        result = SearchResult(
            id="test_id",
            score=0.85,
            payload={"content": "test content", "author": "john"}
        )
        
        assert result.id == "test_id"
        assert result.score == 0.85
        assert result.payload["content"] == "test content"

    def test_search_result_ordering(self):
        """Test SearchResult ordering by score."""
        result1 = SearchResult("id1", 0.7, {})
        result2 = SearchResult("id2", 0.9, {})
        result3 = SearchResult("id3", 0.8, {})
        
        results = [result1, result2, result3]
        results.sort(reverse=True)  # Sort by score descending
        
        assert results[0].score == 0.9
        assert results[1].score == 0.8
        assert results[2].score == 0.7


class TestVectorRepository:
    """Test cases for VectorRepository."""

    def setup_method(self):
        """Set up test fixtures."""
        self.mock_client = Mock()
        self.repository = VectorRepository(self.mock_client)

    def test_vector_repository_initialization(self):
        """Test VectorRepository initialization."""
        client = Mock()
        repo = VectorRepository(client)
        
        assert repo.client == client

    def test_upsert_single_vector_success(self):
        """Test successful single vector upsert."""
        vector_record = VectorRecord(
            id="test_1",
            vector=np.random.rand(768).tolist(),
            payload=VectorPayload(data={"content": "test"})
        )
        
        self.mock_client.upsert.return_value = Mock(status="completed")
        
        result = self.repository.upsert_vector(
            collection_name="messages",
            vector_record=vector_record
        )
        
        assert result is True
        
        # Verify upsert was called once with correct parameters
        self.mock_client.upsert.assert_called_once()
        call_args = self.mock_client.upsert.call_args
        
        # Validate collection name parameter
        assert call_args.kwargs['collection_name'] == "messages"
        
        # Validate vector points structure
        points = call_args.kwargs['points']
        assert len(points) == 1
        point = points[0]
        
        # Verify point structure and data integrity
        assert point.id == "test_1"
        assert len(point.vector) == 768
        assert isinstance(point.payload['content'], str)
        assert point.payload['content'] == "test"
        
        # Verify vector is properly normalized (not zero vector)
        vector_array = np.array(point.vector)
        assert np.linalg.norm(vector_array) > 0.1

    def test_upsert_single_vector_failure(self):
        """Test single vector upsert failure."""
        vector_record = VectorRecord(
            id="test_1",
            vector=np.random.rand(768).tolist(),
            payload=VectorPayload(data={"content": "test"})
        )
        
        self.mock_client.upsert.side_effect = Exception("Upsert failed")
        
        with pytest.raises(QdrantOperationError):
            self.repository.upsert_vector("messages", vector_record)

    def test_upsert_batch_vectors_success(self):
        """Test successful batch vector upsert."""
        vectors = []
        for i in range(3):
            vectors.append(VectorRecord(
                id=f"test_{i}",
                vector=np.random.rand(768).tolist(),
                payload=VectorPayload(data={"content": f"test {i}"})
            ))
        
        self.mock_client.upsert.return_value = Mock(status="completed")
        
        result = self.repository.upsert_batch_vectors(
            collection_name="messages",
            vector_records=vectors
        )
        
        assert result is True
        
        # Verify upsert was called once with correct batch parameters
        self.mock_client.upsert.assert_called_once()
        call_args = self.mock_client.upsert.call_args
        
        # Validate collection name parameter
        assert call_args.kwargs['collection_name'] == "messages"
        
        # Validate batch vector points structure
        points = call_args.kwargs['points']
        assert len(points) == 3  # Should have 3 vectors in batch
        
        # Verify each point in the batch
        for i, point in enumerate(points):
            assert point.id == f"test_{i}"
            assert len(point.vector) == 768
            assert isinstance(point.payload['content'], str)
            assert point.payload['content'] == f"test {i}"
            
            # Verify vector quality for each point
            vector_array = np.array(point.vector)
            assert np.linalg.norm(vector_array) > 0.1
            
        # Verify batch operation efficiency (all vectors processed in single call)
        assert len(points) == len(vectors)

    def test_upsert_batch_vectors_empty_list(self):
        """Test batch upsert with empty vector list."""
        result = self.repository.upsert_batch_vectors(
            collection_name="messages",
            vector_records=[]
        )
        
        assert result is True
        self.mock_client.upsert.assert_not_called()

    def test_search_vectors_success(self):
        """Test successful vector search."""
        query_vector = np.random.rand(768).tolist()
        
        # Mock search results
        mock_results = [
            Mock(id="msg_1", score=0.95, payload={"content": "result 1"}),
            Mock(id="msg_2", score=0.87, payload={"content": "result 2"})
        ]
        self.mock_client.search.return_value = mock_results
        
        results = self.repository.search_vectors(
            collection_name="messages",
            query_vector=query_vector,
            top_k=10
        )
        
        assert len(results) == 2
        assert results[0].id == "msg_1"
        assert results[0].score == 0.95
        assert results[1].payload["content"] == "result 2"
        
        # Verify search was called once with correct parameters
        self.mock_client.search.assert_called_once()
        call_args = self.mock_client.search.call_args
        
        # Validate search parameters
        assert call_args.kwargs['collection_name'] == "messages"
        assert len(call_args.kwargs['query_vector']) == 768
        assert call_args.kwargs['limit'] == 10
        
        # Verify search vector quality
        search_vector = np.array(call_args.kwargs['query_vector'])
        assert np.linalg.norm(search_vector) > 0.1
        assert not np.any(np.isnan(search_vector))
        
        # Verify result ordering (should be descending by score)
        for i in range(len(results) - 1):
            assert results[i].score >= results[i + 1].score

    def test_search_vectors_with_filter(self):
        """Test vector search with payload filter."""
        query_vector = np.random.rand(768).tolist()
        filter_conditions = {"author": "john_doe"}
        
        mock_results = [Mock(id="msg_1", score=0.9, payload={"author": "john_doe"})]
        self.mock_client.search.return_value = mock_results
        
        results = self.repository.search_vectors(
            collection_name="messages",
            query_vector=query_vector,
            top_k=5,
            payload_filter=filter_conditions
        )
        
        assert len(results) == 1
        assert results[0].payload["author"] == "john_doe"

    def test_search_vectors_failure(self):
        """Test vector search failure."""
        query_vector = np.random.rand(768).tolist()
        self.mock_client.search.side_effect = Exception("Search failed")
        
        with pytest.raises(QdrantOperationError):
            self.repository.search_vectors("messages", query_vector)

    def test_get_vector_by_id_success(self):
        """Test successful vector retrieval by ID."""
        mock_point = Mock()
        mock_point.id = "test_1"
        mock_point.vector = [0.1] * 768
        mock_point.payload = {"content": "test content"}
        
        self.mock_client.retrieve.return_value = [mock_point]
        
        result = self.repository.get_vector_by_id("messages", "test_1")
        
        assert result is not None
        assert result.id == "test_1"
        assert len(result.vector) == 768
        self.mock_client.retrieve.assert_called_once_with(collection_name="messages", ids=["test_1"])

    def test_get_vector_by_id_not_found(self):
        """Test vector retrieval when ID not found."""
        self.mock_client.retrieve.return_value = []
        
        result = self.repository.get_vector_by_id("messages", "nonexistent")
        
        assert result is None

    def test_delete_vector_success(self):
        """Test successful vector deletion."""
        self.mock_client.delete.return_value = Mock(status="completed")
        
        result = self.repository.delete_vector("messages", "test_1")
        
        assert result is True
        
        # Verify delete was called once with correct parameters
        self.mock_client.delete.assert_called_once()
        call_args = self.mock_client.delete.call_args
        
        # Validate deletion parameters
        assert call_args.kwargs['collection_name'] == "messages"
        
        # Verify the specific vector ID was targeted for deletion
        points_selector = call_args.kwargs['points_selector']
        assert points_selector == ["test_1"]
        
        # Confirm operation completed successfully
        assert self.mock_client.delete.return_value.status == "completed"

    def test_delete_vector_failure(self):
        """Test vector deletion failure."""
        self.mock_client.delete.side_effect = Exception("Delete failed")
        
        with pytest.raises(QdrantOperationError):
            self.repository.delete_vector("messages", "test_1")

    def test_delete_batch_vectors_success(self):
        """Test successful batch vector deletion."""
        vector_ids = ["id_1", "id_2", "id_3"]
        self.mock_client.delete.return_value = Mock(status="completed")
        
        result = self.repository.delete_batch_vectors("messages", vector_ids)
        
        assert result is True
        
        # Verify delete was called once with correct batch parameters
        self.mock_client.delete.assert_called_once()
        call_args = self.mock_client.delete.call_args
        
        # Validate deletion parameters
        assert call_args.kwargs['collection_name'] == "messages"
        
        # Verify all vector IDs were targeted for deletion
        points_selector = call_args.kwargs['points_selector']
        assert set(points_selector) == set(vector_ids)
        assert len(points_selector) == 3
        
        # Confirm batch operation completed successfully
        assert self.mock_client.delete.return_value.status == "completed"
        
        # Verify batch efficiency (all deletions in single call)
        assert len(points_selector) == len(vector_ids)

    def test_count_vectors_success(self):
        """Test successful vector count."""
        mock_info = Mock()
        mock_info.points_count = 1500
        self.mock_client.get_collection.return_value = mock_info
        
        count = self.repository.count_vectors("messages")
        
        assert count == 1500
        self.mock_client.get_collection.assert_called_once_with("messages")

    def test_count_vectors_failure(self):
        """Test vector count failure."""
        self.mock_client.get_collection.side_effect = Exception("Count failed")
        
        count = self.repository.count_vectors("messages")
        
        assert count == 0

    def test_scroll_vectors_success(self):
        """Test successful vector scrolling for pagination."""
        mock_points = [
            Mock(id="id_1", vector=[0.1]*768, payload={"content": "1"}),
            Mock(id="id_2", vector=[0.2]*768, payload={"content": "2"})
        ]
        mock_response = Mock()
        mock_response.points = mock_points
        mock_response.next_page_offset = "next_token"
        
        self.mock_client.scroll.return_value = (mock_points, "next_token")
        
        results, next_offset = self.repository.scroll_vectors(
            collection_name="messages",
            limit=10
        )
        
        assert len(results) == 2
        assert results[0].id == "id_1"
        assert next_offset == "next_token"
        self.mock_client.scroll.assert_called_once()

    def test_scroll_vectors_with_filter(self):
        """Test vector scrolling with payload filter."""
        filter_conditions = {"author": "john_doe"}
        
        mock_points = [Mock(id="id_1", vector=[0.1]*768, payload={"author": "john_doe"})]
        self.mock_client.scroll.return_value = (mock_points, None)
        
        results, next_offset = self.repository.scroll_vectors(
            collection_name="messages",
            limit=10,
            payload_filter=filter_conditions
        )
        
        assert len(results) == 1
        assert next_offset is None

    def test_clear_collection_success(self):
        """Test successful collection clearing."""
        mock_info = Mock()
        mock_info.points_count = 100
        self.mock_client.get_collection.return_value = mock_info
        self.mock_client.delete.return_value = Mock(status="completed")
        
        result = self.repository.clear_collection("messages")
        
        assert result is True

    def test_collection_exists_check(self):
        """Test collection existence check."""
        # Mock collection exists
        self.mock_client.get_collection.return_value = Mock()
        
        exists = self.repository.collection_exists("messages")
        
        assert exists is True

    def test_collection_not_exists_check(self):
        """Test collection non-existence check."""
        self.mock_client.get_collection.side_effect = Exception("Not found")
        
        exists = self.repository.collection_exists("nonexistent")
        
        assert exists is False