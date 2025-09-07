"""
Test module for ProfileBuilder core functionality.

This module tests the ProfileBuilder class initialization, basic profile building,
and validation logic following TDD methodology.
"""
import pytest
from unittest.mock import Mock, patch
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any

from src.domain.entities.person import Person
from src.infrastructure.embeddings.generators.profile_builder import ProfileBuilder
from src.infrastructure.embeddings.generators.profile_models import (
    PersonProfile,
    MessageEmbedding
)


class TestProfileBuilder:
    """Test the ProfileBuilder class core functionality."""
    
    @pytest.fixture
    def sample_person(self):
        """Create a sample Person for testing."""
        return Person(
            name="John Doe",
            user_id="user_123",
            first_seen=datetime(2023, 1, 1, tzinfo=timezone.utc),
            last_seen=datetime(2023, 12, 31, tzinfo=timezone.utc),
            message_count=150
        )
    
    @pytest.fixture
    def sample_message_embeddings(self):
        """Create sample MessageEmbeddings for testing."""
        base_time = datetime(2023, 12, 1, tzinfo=timezone.utc)
        embeddings = []
        
        # Different types of messages with varying embeddings
        for i in range(5):
            # Create varied embeddings to simulate different topics
            embedding = [0.1 + (i * 0.1)] * 768
            embeddings.append(MessageEmbedding(
                message_id=f"msg_{i}",
                content=f"Message content {i}",
                author_id="user_123",
                timestamp=base_time + timedelta(days=i),
                embedding=embedding,
                message_type="text" if i % 2 == 0 else "code"
            ))
        
        return embeddings
    
    @pytest.fixture
    def profile_builder(self):
        """Create a ProfileBuilder instance."""
        return ProfileBuilder()
    
    def test_profile_builder_initialization(self, profile_builder):
        """Test ProfileBuilder initialization."""
        assert isinstance(profile_builder, ProfileBuilder)
        assert hasattr(profile_builder, 'build_profile')
        assert hasattr(profile_builder, 'aggregate_embeddings')
        assert hasattr(profile_builder, 'detect_expertise_areas')
    
    def test_build_profile_valid_input(self, profile_builder, sample_person, sample_message_embeddings):
        """Test building profile with valid input."""
        profile = profile_builder.build_profile(sample_person, sample_message_embeddings)
        
        assert isinstance(profile, PersonProfile)
        assert profile.person_id == sample_person.user_id
        assert profile.name == sample_person.name
        assert profile.message_count == len(sample_message_embeddings)
        assert len(profile.aggregated_embedding) == 768
        assert len(profile.expertise_areas) > 0
        assert len(profile.expertise_scores) > 0
        assert 0.0 <= profile.activity_weight <= 1.0
        assert 0.0 <= profile.recency_score <= 1.0
    
    def test_build_profile_empty_embeddings(self, profile_builder, sample_person):
        """Test building profile with empty message embeddings."""
        with pytest.raises(ValueError, match="at least one message embedding"):
            profile_builder.build_profile(sample_person, [])
    
    def test_build_profile_mismatched_author(self, profile_builder, sample_person, sample_message_embeddings):
        """Test building profile with embeddings from different author."""
        # Create a new embedding with different author_id
        mismatched_embedding = MessageEmbedding(
            message_id="msg_mismatched",
            content="Mismatched content",
            author_id="different_user",
            timestamp=datetime.now(timezone.utc),
            embedding=[0.1] * 768,
            message_type="text"
        )
        
        # Replace one embedding with mismatched author
        mixed_embeddings = sample_message_embeddings[1:] + [mismatched_embedding]
        
        with pytest.raises(ValueError, match="author_id.*does not match"):
            profile_builder.build_profile(sample_person, mixed_embeddings)