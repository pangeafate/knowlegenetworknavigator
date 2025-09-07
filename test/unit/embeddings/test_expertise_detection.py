"""
Test module for expertise detection functionality.

This module tests the ProfileBuilder's expertise area detection methods
that identify skill areas from message embeddings using clustering
following TDD methodology.
"""
import pytest
from unittest.mock import Mock, patch
import numpy as np

from src.infrastructure.embeddings.generators.profile_builder import ProfileBuilder


class TestExpertiseDetection:
    """Test expertise detection functionality of ProfileBuilder."""
    
    @pytest.fixture
    def profile_builder(self):
        """Create a ProfileBuilder instance."""
        return ProfileBuilder()
    
    def test_detect_expertise_areas_valid_input(self, profile_builder):
        """Test detecting expertise areas from embeddings."""
        # Create embeddings representing different clusters
        embeddings = [
            [1.0] + [0.0] * 767,  # Tech cluster
            [1.1] + [0.0] * 767,
            [0.0, 1.0] + [0.0] * 766,  # Design cluster
            [0.0, 1.1] + [0.0] * 766,
        ]
        
        expertise_areas = profile_builder.detect_expertise_areas(embeddings)
        
        assert isinstance(expertise_areas, list)
        assert len(expertise_areas) >= 1
        assert all(isinstance(area, str) for area in expertise_areas)
    
    def test_detect_expertise_areas_single_embedding(self, profile_builder):
        """Test detecting expertise areas with single embedding."""
        embeddings = [[0.5] * 768]
        
        expertise_areas = profile_builder.detect_expertise_areas(embeddings)
        
        assert isinstance(expertise_areas, list)
        assert len(expertise_areas) >= 1
    
    def test_detect_expertise_areas_empty_embeddings(self, profile_builder):
        """Test detecting expertise areas with empty embeddings."""
        with pytest.raises(ValueError, match="at least one embedding"):
            profile_builder.detect_expertise_areas([])
    
    @patch('src.infrastructure.embeddings.generators.expertise_detector.KMeans')
    def test_clustering_integration(self, mock_kmeans, profile_builder):
        """Test that clustering is properly integrated."""
        # Setup mock
        mock_kmeans_instance = Mock()
        mock_kmeans_instance.fit_predict.return_value = [0, 0, 1, 1, 0]
        mock_kmeans_instance.cluster_centers_ = np.array([[0.1] * 768, [0.9] * 768])
        mock_kmeans.return_value = mock_kmeans_instance
        
        # Create sample embeddings
        embeddings = [
            [0.1] * 768,
            [0.2] * 768, 
            [0.8] * 768,
            [0.9] * 768,
            [0.1] * 768
        ]
        
        result = profile_builder.detect_expertise_areas(embeddings)
        
        mock_kmeans.assert_called_once()
        mock_kmeans_instance.fit_predict.assert_called_once()
        assert isinstance(result, list)