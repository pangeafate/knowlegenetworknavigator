"""
Test module for embedding aggregation functionality.

This module tests the ProfileBuilder's embedding aggregation methods
that combine multiple embeddings into a single representation
following TDD methodology.
"""
import pytest

from src.infrastructure.embeddings.generators.profile_builder import ProfileBuilder


class TestEmbeddingAggregation:
    """Test embedding aggregation functionality of ProfileBuilder."""
    
    @pytest.fixture
    def profile_builder(self):
        """Create a ProfileBuilder instance."""
        return ProfileBuilder()
    
    def test_aggregate_embeddings_valid_input(self, profile_builder):
        """Test aggregating embeddings with valid input."""
        embeddings = [
            [0.1] * 768,
            [0.2] * 768,
            [0.3] * 768
        ]
        weights = [0.5, 0.3, 0.2]
        
        result = profile_builder.aggregate_embeddings(embeddings, weights)
        
        assert len(result) == 768
        assert isinstance(result, list)
        assert all(isinstance(x, float) for x in result)
        # Check weighted average calculation
        expected_first_value = (0.1 * 0.5 + 0.2 * 0.3 + 0.3 * 0.2)
        assert abs(result[0] - expected_first_value) < 1e-6
    
    def test_aggregate_embeddings_mismatched_lengths(self, profile_builder):
        """Test aggregating embeddings with mismatched weights length."""
        embeddings = [[0.1] * 768, [0.2] * 768]
        weights = [0.5]  # Wrong length
        
        with pytest.raises(ValueError, match="same length"):
            profile_builder.aggregate_embeddings(embeddings, weights)
    
    def test_aggregate_embeddings_invalid_weights(self, profile_builder):
        """Test aggregating embeddings with invalid weights."""
        embeddings = [[0.1] * 768, [0.2] * 768]
        weights = [0.3, 0.5]  # Don't sum to 1.0
        
        with pytest.raises(ValueError, match="sum to 1.0"):
            profile_builder.aggregate_embeddings(embeddings, weights)
    
    def test_aggregate_embeddings_empty_input(self, profile_builder):
        """Test aggregating embeddings with empty input."""
        with pytest.raises(ValueError, match="Weights must sum to 1.0"):
            profile_builder.aggregate_embeddings([], [])