"""
Test module for profile metrics and weighting calculations.

This module tests the ProfileBuilder's metric calculation methods including
recency scoring, activity weighting, and message type considerations
following TDD methodology.
"""
import pytest
from datetime import datetime, timezone, timedelta

from src.domain.entities.person import Person
from src.infrastructure.embeddings.generators.profile_builder import ProfileBuilder
from src.infrastructure.embeddings.generators.profile_models import MessageEmbedding


class TestProfileMetrics:
    """Test profile metrics and weighting calculations."""
    
    @pytest.fixture
    def profile_builder(self):
        """Create a ProfileBuilder instance."""
        return ProfileBuilder()
    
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
    
    def test_recency_weight_calculation(self, profile_builder, sample_person):
        """Test recency weight calculation in profile building."""
        # Create embeddings with different timestamps
        now = datetime.now(timezone.utc)
        embeddings = [
            MessageEmbedding(
                message_id="msg_recent",
                content="Recent message",
                author_id=sample_person.user_id,
                timestamp=now - timedelta(days=1),
                embedding=[0.8] * 768,
                message_type="text"
            ),
            MessageEmbedding(
                message_id="msg_old",
                content="Old message", 
                author_id=sample_person.user_id,
                timestamp=now - timedelta(days=30),
                embedding=[0.2] * 768,
                message_type="text"
            )
        ]
        
        profile = profile_builder.build_profile(sample_person, embeddings)
        
        # Recent messages should have higher weight in aggregation
        # So aggregated embedding should be closer to recent message embedding
        assert profile.recency_score > 0.5  # Should be relatively high
        # The aggregated embedding should be weighted more towards recent messages
        assert profile.aggregated_embedding[0] > 0.5  # Should be closer to 0.8 than 0.2
    
    def test_activity_weight_calculation(self, profile_builder):
        """Test activity weight calculation based on message count."""
        # Create person with high message count
        active_person = Person(
            name="Active User",
            user_id="active_123",
            first_seen=datetime(2023, 1, 1, tzinfo=timezone.utc),
            last_seen=datetime(2023, 12, 31, tzinfo=timezone.utc),
            message_count=1000
        )
        
        # Create embeddings for the active person
        base_time = datetime(2023, 12, 1, tzinfo=timezone.utc)
        active_embeddings = []
        for i in range(5):
            embedding = [0.1 + (i * 0.1)] * 768
            active_embeddings.append(MessageEmbedding(
                message_id=f"msg_active_{i}",
                content=f"Active message {i}",
                author_id=active_person.user_id,
                timestamp=base_time + timedelta(days=i),
                embedding=embedding,
                message_type="text"
            ))
        
        profile = profile_builder.build_profile(active_person, active_embeddings)
        
        assert profile.activity_weight > 0.6  # High activity should give high weight
    
    def test_message_type_weighting(self, profile_builder, sample_person):
        """Test that different message types receive appropriate weights."""
        embeddings = [
            MessageEmbedding(
                message_id="msg_code",
                content="def function():",
                author_id=sample_person.user_id,
                timestamp=datetime.now(timezone.utc),
                embedding=[0.1] * 768,
                message_type="code"
            ),
            MessageEmbedding(
                message_id="msg_text",
                content="Just chatting",
                author_id=sample_person.user_id,
                timestamp=datetime.now(timezone.utc),
                embedding=[0.9] * 768,
                message_type="text"
            )
        ]
        
        profile = profile_builder.build_profile(sample_person, embeddings)
        
        # Code messages should potentially have higher weight for expertise
        assert isinstance(profile.expertise_scores, dict)
        assert len(profile.expertise_scores) > 0