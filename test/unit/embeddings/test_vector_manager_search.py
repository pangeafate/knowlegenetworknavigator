"""
VectorManager Search Operations Tests.

Tests for VectorManager search functionality including similarity search,
filtering, and result processing. Split from original monolithic test file
to comply with GL-RDD 150-line limit.
"""

import pytest
from unittest.mock import Mock

# Fixtures now available from conftest.py:
# - vector_manager
# - mock_search_results


class TestSearchOperations:
    """Test vector search operations."""

    def test_search_similar_basic(self, vector_manager, mock_search_results):
        """Test basic similarity search functionality."""
        # Arrange
        query_vector = [0.1] * 768
        vector_manager.client.get_client().search.return_value = mock_search_results
        
        # Act
        results = vector_manager.search_similar(query_vector, limit=5)
        
        # Assert
        assert len(results) == len(mock_search_results)
        assert all(hasattr(result, 'score') for result in results)
        assert all(hasattr(result, 'id') for result in results)
        assert all(hasattr(result, 'metadata') for result in results)
        
        # Verify client was called correctly with proper parameters
        vector_manager.client.get_client().search.assert_called_once()
        call_args = vector_manager.client.get_client().search.call_args
        
        # Validate search parameters
        if call_args.kwargs:
            # Check if query_vector was passed correctly
            search_vector = call_args.kwargs.get('query_vector', call_args[0][1] if len(call_args[0]) > 1 else None)
            if search_vector:
                assert len(search_vector) == 768
                assert all(isinstance(x, (int, float)) for x in search_vector)
            
            # Check limit parameter
            limit = call_args.kwargs.get('limit', call_args.kwargs.get('top_k', 5))
            assert limit == 5
            
            # Check collection name
            collection_name = call_args.kwargs.get('collection_name', call_args[0][0] if call_args[0] else None)
            assert collection_name is not None

    def test_search_similar_with_metadata_filter(self, vector_manager, mock_search_results):
        """Test similarity search with metadata filtering."""
        # Arrange
        query_vector = [0.1] * 768
        metadata_filter = {"author": "expert_user"}
        vector_manager.client.get_client().search.return_value = mock_search_results
        
        # Act
        results = vector_manager.search_similar(
            query_vector, 
            limit=3, 
            metadata_filter=metadata_filter
        )
        
        # Assert
        assert len(results) <= 3
        vector_manager.client.get_client().search.assert_called_once()
        
        # Verify filter was passed correctly
        call_args = vector_manager.client.get_client().search.call_args
        assert 'filter' in call_args[1] or 'query_filter' in call_args[1]

    def test_search_similar_by_collection(self, vector_manager, mock_search_results):
        """Test search within specific collections."""
        # Arrange
        query_vector = [0.1] * 768
        vector_manager.client.get_client().search.return_value = mock_search_results
        
        # Test message collection search
        results = vector_manager.search_similar_messages(query_vector, limit=5)
        assert len(results) > 0
        
        # Test person collection search
        results = vector_manager.search_similar_persons(query_vector, limit=3)
        assert len(results) > 0
        
        # Test thread collection search
        results = vector_manager.search_similar_threads(query_vector, limit=2)
        assert len(results) > 0
        
        # Verify correct number of calls
        assert vector_manager.client.get_client().search.call_count == 3

    def test_search_similar_score_threshold(self, vector_manager):
        """Test search with score threshold filtering."""
        # Arrange
        query_vector = [0.1] * 768
        mock_results = [
            Mock(id="high_score", score=0.95, metadata={"relevance": "high"}),
            Mock(id="medium_score", score=0.75, metadata={"relevance": "medium"}),
            Mock(id="low_score", score=0.55, metadata={"relevance": "low"})
        ]
        vector_manager.client.get_client().search.return_value = mock_results
        
        # Act
        results = vector_manager.search_similar(
            query_vector, 
            limit=5, 
            score_threshold=0.7
        )
        
        # Assert - should only return results with score >= 0.7
        assert len(results) <= 2  # high and medium scores
        assert all(result.score >= 0.7 for result in results)

    def test_search_similar_empty_results(self, vector_manager):
        """Test search with no matching results."""
        # Arrange
        query_vector = [0.1] * 768
        vector_manager.client.get_client().search.return_value = []
        
        # Act
        results = vector_manager.search_similar(query_vector, limit=5)
        
        # Assert
        assert len(results) == 0
        assert isinstance(results, list)

    def test_search_similar_error_handling(self, vector_manager):
        """Test search error handling."""
        # Arrange
        query_vector = [0.1] * 768
        vector_manager.client.get_client().search.side_effect = Exception("Search failed")
        
        # Act & Assert
        with pytest.raises(Exception, match="Search failed"):
            vector_manager.search_similar(query_vector, limit=5)

    def test_search_similar_input_validation(self, vector_manager):
        """Test search input validation."""
        # Test None query vector
        with pytest.raises(ValueError, match="Query vector cannot be None"):
            vector_manager.search_similar(None, limit=5)
        
        # Test invalid vector dimensions
        with pytest.raises(ValueError, match="Invalid vector dimensions"):
            vector_manager.search_similar([0.1] * 100, limit=5)  # Wrong dimension
        
        # Test invalid limit
        with pytest.raises(ValueError, match="Limit must be positive"):
            vector_manager.search_similar([0.1] * 768, limit=0)

    def test_search_result_ranking(self, vector_manager):
        """Test that search results are properly ranked by score."""
        # Arrange
        query_vector = [0.1] * 768
        unordered_results = [
            Mock(id="result_1", score=0.65, metadata={}),
            Mock(id="result_2", score=0.85, metadata={}),
            Mock(id="result_3", score=0.75, metadata={})
        ]
        vector_manager.client.get_client().search.return_value = unordered_results
        
        # Act
        results = vector_manager.search_similar(query_vector, limit=5)
        
        # Assert - should be ordered by score descending
        scores = [result.score for result in results]
        assert scores == sorted(scores, reverse=True)

    def test_search_similar_collection_specific_methods(self, vector_manager):
        """Test collection-specific search methods."""
        query_vector = [0.1] * 768
        vector_manager.client.get_client().search.return_value = []
        
        # Test each collection-specific method
        vector_manager.search_similar_messages(query_vector)
        vector_manager.search_similar_persons(query_vector)
        vector_manager.search_similar_threads(query_vector)
        
        # Verify correct collections were used
        call_args_list = vector_manager.client.get_client().search.call_args_list
        collections_used = [call[1]['collection_name'] for call in call_args_list]
        
        assert vector_manager._message_collection in collections_used
        assert vector_manager._person_collection in collections_used
        assert vector_manager._thread_collection in collections_used


if __name__ == "__main__":
    """Run search operations tests manually."""
    import logging
    logging.basicConfig(level=logging.INFO)
    pytest.main([__file__, "-v", "-s"])