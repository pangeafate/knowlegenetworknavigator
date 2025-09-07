"""
Test module for PersonProfile dataclass.

This module tests the PersonProfile dataclass validation and creation
following TDD methodology.
"""
import pytest

from src.infrastructure.embeddings.generators.profile_models import PersonProfile


class TestPersonProfile:
    """Test the PersonProfile dataclass."""
    
    def test_person_profile_creation_valid(self):
        """Test creating a valid PersonProfile."""
        profile = PersonProfile(
            person_id="user_123",
            name="John Doe",
            expertise_areas=["python", "machine_learning"],
            expertise_scores={"python": 0.85, "machine_learning": 0.72},
            aggregated_embedding=[0.1] * 768,
            activity_weight=0.95,
            message_count=150,
            recency_score=0.88
        )
        
        assert profile.person_id == "user_123"
        assert profile.name == "John Doe"
        assert "python" in profile.expertise_areas
        assert profile.expertise_scores["python"] == 0.85
        assert len(profile.aggregated_embedding) == 768
        assert profile.activity_weight == 0.95
        assert profile.message_count == 150
        assert profile.recency_score == 0.88
    
    def test_person_profile_invalid_embedding_dimension(self):
        """Test PersonProfile with invalid embedding dimension."""
        with pytest.raises(ValueError, match="must be 768-dimensional"):
            PersonProfile(
                person_id="user_123",
                name="John Doe",
                expertise_areas=["python"],
                expertise_scores={"python": 0.85},
                aggregated_embedding=[0.1] * 512,  # Wrong dimension
                activity_weight=0.95,
                message_count=150,
                recency_score=0.88
            )