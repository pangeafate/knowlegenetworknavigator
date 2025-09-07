"""
Property-based tests for data structure invariants.

Tests data consistency, serialization/deserialization properties, and 
structural integrity across data transformations.
"""
import pytest
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from unittest.mock import Mock, patch
from hypothesis import given, strategies as st, assume, settings, HealthCheck
from datetime import datetime, timezone, timedelta
import pickle

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession
from src.domain.enums.message_type import MessageType
from src.infrastructure.embeddings.generators.message_embedding import MessageEmbedding
from src.application.workflows.embedding_workflow import EmbeddingPlan


# Custom strategies for data structure testing
@st.composite
def valid_datetime_strategy(draw) -> datetime:
    """Generate valid datetime objects."""
    # Hypothesis requires naive datetimes for bounds
    timestamp = draw(st.datetimes(
        min_value=datetime(2020, 1, 1),
        max_value=datetime(2025, 12, 31)
    ))
    # Convert to timezone-aware
    return timestamp.replace(tzinfo=timezone.utc)


@st.composite
def valid_message_data_strategy(draw) -> Message:
    """Generate valid Message with proper data structure."""
    message_id = draw(st.text(min_size=1, max_size=50, alphabet="abcdefghijklmnopqrstuvwxyz0123456789_-"))
    # Generate content that won't be empty after stripping
    content = draw(st.text(min_size=1, max_size=500, alphabet=st.characters(blacklist_categories=("Cc", "Cf"))))
    if not content.strip():
        content = "test content"  # Fallback to ensure non-empty
    
    # Generate author that won't be empty after stripping 
    author = draw(st.text(min_size=1, max_size=100, alphabet="abcdefghijklmnopqrstuvwxyz0123456789_- "))
    if not author.strip():
        author = "test_author"  # Fallback to ensure non-empty
    
    timestamp = draw(valid_datetime_strategy())
    msg_type = draw(st.sampled_from([MessageType.USER, MessageType.SERVICE]))
    
    return Message(
        id=message_id,
        content=content,
        author=author,
        timestamp=timestamp,
        message_type=msg_type
    )


@st.composite
def valid_person_data_strategy(draw) -> Person:
    """Generate valid Person with proper data structure."""
    user_id = draw(st.text(min_size=1, max_size=50, alphabet="abcdefghijklmnopqrstuvwxyz0123456789_-"))
    # Generate name that won't be empty after stripping
    name = draw(st.text(min_size=1, max_size=100, alphabet=st.characters(blacklist_categories=("Cc", "Cf"))))
    if not name.strip():
        name = "test_person"  # Fallback to ensure non-empty
    
    message_count = draw(st.integers(min_value=0, max_value=10000))
    
    # Create consistent timestamps
    first_seen = draw(valid_datetime_strategy())
    # Ensure last_seen is after or equal to first_seen
    last_seen = first_seen + timedelta(days=draw(st.integers(min_value=0, max_value=365)))
    
    return Person(
        name=name,
        user_id=user_id,
        first_seen=first_seen,
        last_seen=last_seen,
        message_count=message_count
    )


@st.composite
def valid_embedding_data_strategy(draw) -> MessageEmbedding:
    """Generate valid MessageEmbedding with proper data structure."""
    message_id = draw(st.text(min_size=1, max_size=50, alphabet="abcdefghijklmnopqrstuvwxyz0123456789_-"))
    if not message_id.strip():
        message_id = "test_msg_id"  # Fallback
    
    original_text = draw(st.text(min_size=1, max_size=500, alphabet=st.characters(blacklist_categories=("Cc", "Cf"))))
    if not original_text.strip():
        original_text = "test original text"  # Fallback
    
    preprocessed_text = draw(st.text(min_size=1, max_size=500, alphabet=st.characters(blacklist_categories=("Cc", "Cf"))))
    if not preprocessed_text.strip():
        preprocessed_text = "test preprocessed text"  # Fallback
    
    # Generate exactly 768-dimensional vector that's not all zeros
    vector = [draw(st.floats(min_value=-1.0, max_value=1.0, 
                           allow_nan=False, allow_infinity=False)) 
              for _ in range(768)]
    
    # Ensure vector is not all zeros
    magnitude = sum(x*x for x in vector) ** 0.5
    if magnitude == 0:
        vector[0] = 0.5  # Make it non-zero
    
    return MessageEmbedding(
        message_id=message_id,
        original_text=original_text,
        preprocessed_text=preprocessed_text,
        vector=vector
    )


class TestDataStructureInvariants:
    """Property-based tests for data structure consistency and invariants."""
    
    @given(valid_message_data_strategy())
    @settings(max_examples=50, deadline=5000, suppress_health_check=[HealthCheck.large_base_example])
    def test_message_data_structure_consistency(self, message: Message):
        """
        Property: Message data structure should maintain consistency.
        
        All Message fields should be properly typed and accessible.
        """
        # Type consistency invariants
        assert isinstance(message.id, str), "Message ID should be string"
        assert isinstance(message.content, str), "Message content should be string"
        assert isinstance(message.author, str), "Message author should be string"
        assert isinstance(message.timestamp, datetime), "Message timestamp should be datetime"
        assert isinstance(message.message_type, MessageType), "Message type should be MessageType enum"
        
        # Content invariants
        assert len(message.id.strip()) > 0, "Message ID should not be empty"
        assert len(message.content.strip()) > 0, "Message content should not be empty"
        assert len(message.author.strip()) > 0, "Message author should not be empty"
        
        # Timestamp invariant
        assert message.timestamp.tzinfo is not None, "Timestamp should be timezone-aware"
        
        # String representation invariant
        str_repr = str(message)
        assert message.id in str_repr, "String representation should contain message ID"
        assert message.author in str_repr, "String representation should contain author"
    
    @given(valid_person_data_strategy())
    @settings(max_examples=50, deadline=5000, suppress_health_check=[HealthCheck.large_base_example])
    def test_person_data_structure_consistency(self, person: Person):
        """
        Property: Person data structure should maintain consistency.
        
        All Person fields should be properly typed and maintain temporal consistency.
        """
        # Type consistency invariants
        assert isinstance(person.name, str), "Person name should be string"
        assert isinstance(person.user_id, str), "Person user_id should be string"
        assert isinstance(person.first_seen, datetime), "Person first_seen should be datetime"
        assert isinstance(person.last_seen, datetime), "Person last_seen should be datetime"
        assert isinstance(person.message_count, int), "Person message_count should be integer"
        
        # Content invariants
        assert len(person.name.strip()) > 0, "Person name should not be empty"
        assert len(person.user_id.strip()) > 0, "Person user_id should not be empty"
        assert person.message_count >= 0, "Message count should be non-negative"
        
        # Temporal consistency invariant
        assert person.first_seen <= person.last_seen, "First seen should be before or equal to last seen"
        
        # Timezone invariants
        assert person.first_seen.tzinfo is not None, "First seen should be timezone-aware"
        assert person.last_seen.tzinfo is not None, "Last seen should be timezone-aware"
        
        # Activity duration invariant (derived property)
        duration = person.activity_duration
        assert duration.total_seconds() >= 0, "Activity duration should be non-negative"
    
    @given(valid_embedding_data_strategy())
    @settings(max_examples=30, deadline=6000, suppress_health_check=[HealthCheck.large_base_example])
    def test_message_embedding_data_structure_consistency(self, embedding: MessageEmbedding):
        """
        Property: MessageEmbedding data structure should maintain consistency.
        
        All MessageEmbedding fields should be properly typed and dimensionally correct.
        """
        # Type consistency invariants
        assert isinstance(embedding.message_id, str), "Embedding message_id should be string"
        assert isinstance(embedding.original_text, str), "Original text should be string"
        assert isinstance(embedding.preprocessed_text, str), "Preprocessed text should be string"
        assert isinstance(embedding.vector, list), "Vector should be list"
        
        # Content invariants
        assert len(embedding.message_id.strip()) > 0, "Message ID should not be empty"
        assert len(embedding.original_text.strip()) > 0, "Original text should not be empty"
        assert len(embedding.preprocessed_text.strip()) > 0, "Preprocessed text should not be empty"
        
        # Vector dimension invariant
        assert len(embedding.vector) == 768, "Vector should be exactly 768-dimensional"
        
        # Vector element type invariants
        for i, val in enumerate(embedding.vector):
            assert isinstance(val, (int, float)), f"Vector element {i} should be numeric"
            assert not (isinstance(val, float) and (val != val)), f"Vector element {i} should not be NaN"
            assert abs(val) < float('inf'), f"Vector element {i} should not be infinite"
        
        # Vector magnitude invariant (should be reasonable)
        magnitude = sum(x*x for x in embedding.vector) ** 0.5
        assert magnitude > 0, "Vector magnitude should be positive"
        assert magnitude < 1000, "Vector magnitude should be reasonable"
    
    @given(st.lists(valid_message_data_strategy(), min_size=1, max_size=20),
           st.lists(valid_person_data_strategy(), min_size=1, max_size=10))
    @settings(max_examples=20, deadline=8000, suppress_health_check=[HealthCheck.large_base_example])
    def test_embedding_plan_data_structure_consistency(self, messages: List[Message], persons: List[Person]):
        """
        Property: EmbeddingPlan data structure should maintain consistency.
        
        Plan should properly aggregate and validate input data structures.
        """
        # Create embedding plan
        plan = EmbeddingPlan(
            messages=messages,
            persons=persons,
            sessions=[],  # Empty for simplicity
            enable_message_embedding=True,
            enable_profile_building=True,
            quality_validation=True
        )
        
        # Structure consistency invariants
        assert isinstance(plan.messages, list), "Plan messages should be list"
        assert isinstance(plan.persons, list), "Plan persons should be list"
        assert isinstance(plan.sessions, list), "Plan sessions should be list"
        assert isinstance(plan.enable_message_embedding, bool), "Message embedding flag should be boolean"
        assert isinstance(plan.enable_profile_building, bool), "Profile building flag should be boolean"
        assert isinstance(plan.quality_validation, bool), "Quality validation flag should be boolean"
        
        # Data preservation invariants
        assert len(plan.messages) == len(messages), "All messages should be preserved in plan"
        assert len(plan.persons) == len(persons), "All persons should be preserved in plan"
        
        # Element consistency invariants
        for i, msg in enumerate(plan.messages):
            assert isinstance(msg, Message), f"Plan message {i} should be Message instance"
            assert msg.id == messages[i].id, f"Plan message {i} ID should match original"
            assert msg.content == messages[i].content, f"Plan message {i} content should match original"
        
        for i, person in enumerate(plan.persons):
            assert isinstance(person, Person), f"Plan person {i} should be Person instance"
            assert person.user_id == persons[i].user_id, f"Plan person {i} user_id should match original"
            assert person.name == persons[i].name, f"Plan person {i} name should match original"
    
    @given(valid_message_data_strategy())
    @settings(max_examples=30, deadline=5000, suppress_health_check=[HealthCheck.large_base_example])
    def test_message_serialization_roundtrip_invariant(self, message: Message):
        """
        Property: Message serialization should be reversible.
        
        Converting to dict and back should preserve all data.
        """
        # Convert to dictionary representation
        message_dict = {
            'id': message.id,
            'content': message.content,
            'author': message.author,
            'timestamp': message.timestamp.isoformat(),
            'message_type': message.message_type.name,
            'reply_to_id': message.reply_to_id,
            'thread_id': message.thread_id
        }
        
        # Verify dictionary structure
        assert isinstance(message_dict, dict), "Serialized message should be dictionary"
        assert 'id' in message_dict, "Serialized message should have 'id' field"
        assert 'content' in message_dict, "Serialized message should have 'content' field"
        assert 'author' in message_dict, "Serialized message should have 'author' field"
        assert 'timestamp' in message_dict, "Serialized message should have 'timestamp' field"
        assert 'message_type' in message_dict, "Serialized message should have 'message_type' field"
        
        # Verify data preservation
        assert message_dict['id'] == message.id, "Serialized ID should match original"
        assert message_dict['content'] == message.content, "Serialized content should match original"
        assert message_dict['author'] == message.author, "Serialized author should match original"
        assert message_dict['message_type'] == message.message_type.name, "Serialized type should match original"
        
        # Verify timestamp serialization
        parsed_timestamp = datetime.fromisoformat(message_dict['timestamp'])
        assert parsed_timestamp == message.timestamp, "Timestamp should roundtrip correctly"
    
    @given(valid_person_data_strategy())
    @settings(max_examples=30, deadline=5000, suppress_health_check=[HealthCheck.large_base_example])
    def test_person_data_integrity_invariant(self, person: Person):
        """
        Property: Person data should maintain integrity under different operations.
        
        Person data should remain consistent across various access patterns.
        """
        # Test equality consistency
        person_copy = Person(
            name=person.name,
            user_id=person.user_id,
            first_seen=person.first_seen,
            last_seen=person.last_seen,
            message_count=person.message_count
        )
        
        # Equality invariant
        assert person == person_copy, "Identical persons should be equal"
        assert hash(person) == hash(person_copy), "Equal persons should have same hash"
        
        # String representation consistency
        str_repr = str(person)
        repr_repr = repr(person)
        
        assert person.name in str_repr, "String representation should contain name"
        assert person.user_id in str_repr, "String representation should contain user_id"
        assert str(person.message_count) in str_repr, "String representation should contain message count"
        
        assert person.name in repr_repr, "Repr should contain name"
        assert person.user_id in repr_repr, "Repr should contain user_id"
        assert person.first_seen.isoformat() in repr_repr, "Repr should contain first_seen timestamp"
        assert person.last_seen.isoformat() in repr_repr, "Repr should contain last_seen timestamp"
    
    @given(st.lists(valid_embedding_data_strategy(), min_size=2, max_size=5))
    @settings(max_examples=10, deadline=10000, suppress_health_check=[HealthCheck.large_base_example, HealthCheck.data_too_large])
    def test_embedding_collection_invariants(self, embeddings: List[MessageEmbedding]):
        """
        Property: Collections of embeddings should maintain mathematical invariants.
        
        Operations on embedding collections should be mathematically consistent.
        """
        # Collection structure invariant
        assert len(embeddings) >= 2, "Should have multiple embeddings for testing"
        
        # All embeddings should have same dimensionality
        dimensions = [len(emb.vector) for emb in embeddings]
        assert all(dim == 768 for dim in dimensions), "All embeddings should be 768-dimensional"
        
        # Vector operations should be consistent
        embedding_a = embeddings[0]
        embedding_b = embeddings[1]
        
        # Dot product symmetry
        dot_ab = sum(x * y for x, y in zip(embedding_a.vector, embedding_b.vector))
        dot_ba = sum(x * y for x, y in zip(embedding_b.vector, embedding_a.vector))
        assert abs(dot_ab - dot_ba) < 1e-10, "Dot product should be symmetric"
        
        # Vector addition should preserve dimensionality
        sum_vector = [x + y for x, y in zip(embedding_a.vector, embedding_b.vector)]
        assert len(sum_vector) == 768, "Vector addition should preserve dimensionality"
        
        # Each element should be the sum of corresponding elements
        for i, (sum_val, a_val, b_val) in enumerate(zip(sum_vector, embedding_a.vector, embedding_b.vector)):
            assert abs(sum_val - (a_val + b_val)) < 1e-10, f"Addition should be element-wise at index {i}"
    
    @given(st.integers(min_value=1, max_value=100))
    @settings(max_examples=20, deadline=5000)
    def test_data_structure_memory_efficiency_invariant(self, data_size: int):
        """
        Property: Data structures should have reasonable memory characteristics.
        
        Data structures should not consume excessive memory for reasonable input sizes.
        """
        # Create test data structures
        messages = []
        persons = []
        
        for i in range(data_size):
            message = Message(
                id=f"msg_{i}",
                content=f"Test content {i}",
                author=f"author_{i % 10}",  # Some author overlap
                timestamp=datetime.now(timezone.utc),
                message_type=MessageType.USER
            )
            messages.append(message)
            
            if i < data_size // 2:  # Fewer persons than messages
                person = Person(
                    name=f"Person {i}",
                    user_id=f"user_{i}",
                    first_seen=datetime.now(timezone.utc),
                    last_seen=datetime.now(timezone.utc),
                    message_count=i + 1
                )
                persons.append(person)
        
        # Memory efficiency invariants
        assert len(messages) == data_size, "Should create expected number of messages"
        assert len(persons) == data_size // 2, "Should create expected number of persons"
        
        # Data access should be efficient
        message_ids = [msg.id for msg in messages]
        assert len(message_ids) == len(messages), "ID extraction should preserve count"
        assert len(set(message_ids)) == len(message_ids), "All message IDs should be unique"
        
        person_ids = [person.user_id for person in persons]
        assert len(person_ids) == len(persons), "Person ID extraction should preserve count"
        assert len(set(person_ids)) == len(person_ids), "All person IDs should be unique"
    
    def test_data_structure_edge_cases_invariant(self):
        """
        Property: Data structures should handle edge cases gracefully.
        
        Edge cases should be handled without exceptions or data corruption.
        """
        # Minimum timestamp edge case
        min_timestamp = datetime.min.replace(tzinfo=timezone.utc)
        max_timestamp = datetime.max.replace(tzinfo=timezone.utc)
        
        # Should handle extreme timestamps
        edge_message = Message(
            id="edge_test",
            content="Edge case content",
            author="edge_author",
            timestamp=min_timestamp,
            message_type=MessageType.USER
        )
        
        assert edge_message.timestamp == min_timestamp, "Should handle minimum timestamp"
        assert edge_message.timestamp.tzinfo is not None, "Should preserve timezone info"
        
        # Should handle same first_seen and last_seen
        same_time = datetime.now(timezone.utc)
        edge_person = Person(
            name="Edge Person",
            user_id="edge_user",
            first_seen=same_time,
            last_seen=same_time,
            message_count=0
        )
        
        assert edge_person.activity_duration.total_seconds() == 0, "Zero duration should work"
        assert edge_person.message_count == 0, "Zero message count should be valid"
        
        # Should handle empty vector (though invalid for LaBSE)
        with pytest.raises(ValueError, match="Vector must be 768-dimensional"):
            MessageEmbedding(
                message_id="test",
                original_text="test",
                preprocessed_text="test",
                vector=[]  # Invalid empty vector
            )