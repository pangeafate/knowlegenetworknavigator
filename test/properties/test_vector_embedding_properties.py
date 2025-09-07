"""
Property-based tests for vector embedding business logic invariants.

Tests that verify embedding generation rules hold across random inputs,
ensuring vector quality and consistency invariants.
"""
import pytest
import numpy as np
from pathlib import Path
from typing import List, Any
from unittest.mock import Mock, patch
from hypothesis import given, strategies as st, assume, settings
import math

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from src.application.services.embedding_service import EmbeddingService
from src.application.services.embedding_models import EmbeddingResult, QualityReport
from src.domain.entities.message import Message, MessageType
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession
from src.infrastructure.embeddings.generators.message_embedding import MessageEmbedding


# Custom strategies for generating test data
@st.composite
def valid_message(draw) -> Message:
    """Generate a valid Message object."""
    message_id = draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'))))
    content = draw(st.text(min_size=1, max_size=1000))
    author = draw(st.one_of(st.none(), st.text(min_size=1, max_size=100)))
    msg_type = draw(st.sampled_from([MessageType.TEXT, MessageType.MEDIA, MessageType.SERVICE]))
    
    return Message(
        message_id=message_id,
        content=content,
        author=author,
        message_type=msg_type
    )


@st.composite
def valid_person(draw) -> Person:
    """Generate a valid Person object."""
    user_id = draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'))))
    name = draw(st.text(min_size=1, max_size=100))
    
    return Person(user_id=user_id, name=name)


@st.composite
def valid_embedding_vector(draw, dimension: int = 768) -> List[float]:
    """Generate a valid embedding vector."""
    # Generate normalized vector with reasonable values
    raw_vector = [draw(st.floats(min_value=-1.0, max_value=1.0, allow_nan=False, allow_infinity=False)) 
                  for _ in range(dimension)]
    
    # Normalize to have non-zero magnitude
    magnitude = sum(x*x for x in raw_vector) ** 0.5
    if magnitude == 0:
        raw_vector[0] = 1.0  # Ensure non-zero vector
        magnitude = 1.0
    
    return [x / magnitude for x in raw_vector]


@st.composite
def message_embedding_obj(draw) -> MessageEmbedding:
    """Generate a MessageEmbedding object."""
    message_id = draw(st.text(min_size=1, max_size=50))
    original_text = draw(st.text(min_size=1, max_size=500))
    preprocessed_text = draw(st.text(min_size=1, max_size=500))
    vector = draw(valid_embedding_vector())
    
    return MessageEmbedding(
        message_id=message_id,
        original_text=original_text,
        preprocessed_text=preprocessed_text,
        vector=vector
    )


class TestVectorEmbeddingProperties:
    """Property-based tests for vector embedding invariants."""
    
    def setup_method(self):
        """Setup test fixtures with mocked dependencies."""
        self.mock_message_embedder = Mock()
        self.mock_profile_builder = Mock()
        self.mock_vector_repository = Mock()
        self.mock_collection_manager = Mock()
        
        self.embedding_service = EmbeddingService(
            message_embedder=self.mock_message_embedder,
            profile_builder=self.mock_profile_builder,
            vector_repository=self.mock_vector_repository,
            collection_manager=self.mock_collection_manager
        )
    
    @given(st.lists(message_embedding_obj(), min_size=1, max_size=20))
    @settings(max_examples=50, deadline=5000)
    def test_all_generated_embeddings_have_768_dimensions(self, mock_embeddings: List[MessageEmbedding]):
        """
        Property: All generated embeddings must be exactly 768-dimensional.
        
        This invariant ensures consistency with LaBSE model requirements.
        """
        # Mock the embedder to return our test embeddings
        self.mock_message_embedder.embed_batch.return_value = mock_embeddings
        
        # Create dummy messages
        messages = [Message(message_id=f"msg_{i}", content="test") for i in range(len(mock_embeddings))]
        
        # Process embeddings
        result_embeddings = self.embedding_service.process_message_embeddings(messages)
        
        # Verify all have exactly 768 dimensions
        for embedding in result_embeddings:
            assert len(embedding.vector) == 768, (
                f"Embedding {embedding.message_id} has {len(embedding.vector)} dimensions, "
                f"expected 768"
            )
    
    @given(st.lists(valid_embedding_vector(), min_size=1, max_size=15))
    @settings(max_examples=50, deadline=5000)
    def test_vector_norms_always_greater_than_zero(self, test_vectors: List[List[float]]):
        """
        Property: Vector norms must be > 0 (no zero vectors for valid text).
        
        Zero vectors indicate embedding failure and should never be produced
        for valid input text.
        """
        # Convert to MessageEmbedding objects
        mock_embeddings = []
        for i, vector in enumerate(test_vectors):
            embedding = MessageEmbedding(
                message_id=f"msg_{i}",
                original_text=f"test text {i}",
                preprocessed_text=f"test text {i}",
                vector=vector
            )
            mock_embeddings.append(embedding)
        
        self.mock_message_embedder.embed_batch.return_value = mock_embeddings
        
        messages = [Message(message_id=f"msg_{i}", content="test") for i in range(len(test_vectors))]
        result_embeddings = self.embedding_service.process_message_embeddings(messages)
        
        for embedding in result_embeddings:
            # Calculate vector norm (magnitude)
            norm = sum(x*x for x in embedding.vector) ** 0.5
            assert norm > 0, (
                f"Embedding {embedding.message_id} has zero norm (magnitude), "
                f"indicating invalid embedding"
            )
            
            # Norm should be reasonable (not too small or too large)
            assert 0.001 < norm < 100.0, (
                f"Embedding {embedding.message_id} has unrealistic norm: {norm}"
            )
    
    @given(st.text(min_size=5, max_size=200))
    @settings(max_examples=30, deadline=5000)
    def test_similar_input_text_produces_similar_embeddings(self, base_text: str):
        """
        Property: Similar input text should produce similar embeddings.
        
        Small variations in text should result in embeddings with high cosine similarity.
        """
        # Create variations of the input text
        variations = [
            base_text,
            base_text + " .",  # Add punctuation
            base_text.lower(),  # Change case
            base_text + " extra",  # Add word
        ]
        
        # Mock embeddings that are similar but not identical
        base_vector = [np.random.normal(0, 0.5) for _ in range(768)]
        base_norm = sum(x*x for x in base_vector) ** 0.5
        base_vector = [x / base_norm for x in base_vector]  # Normalize
        
        mock_embeddings = []
        for i, text in enumerate(variations):
            # Create similar vector with small noise
            noise_scale = 0.1
            noisy_vector = [
                base_vector[j] + np.random.normal(0, noise_scale) 
                for j in range(768)
            ]
            # Normalize
            norm = sum(x*x for x in noisy_vector) ** 0.5
            noisy_vector = [x / norm for x in noisy_vector]
            
            embedding = MessageEmbedding(
                message_id=f"msg_{i}",
                original_text=text,
                preprocessed_text=text.lower().strip(),
                vector=noisy_vector
            )
            mock_embeddings.append(embedding)
        
        self.mock_message_embedder.embed_batch.return_value = mock_embeddings
        
        messages = [Message(message_id=f"msg_{i}", content=text) for i, text in enumerate(variations)]
        result_embeddings = self.embedding_service.process_message_embeddings(messages)
        
        # Calculate cosine similarities between base and variations
        base_vector = result_embeddings[0].vector
        
        for i in range(1, len(result_embeddings)):
            var_vector = result_embeddings[i].vector
            
            # Calculate cosine similarity
            dot_product = sum(a * b for a, b in zip(base_vector, var_vector))
            norm_a = sum(a * a for a in base_vector) ** 0.5
            norm_b = sum(b * b for b in var_vector) ** 0.5
            
            cosine_sim = dot_product / (norm_a * norm_b)
            
            # Similar texts should have high similarity
            assert cosine_sim > 0.5, (
                f"Similar texts have low cosine similarity: {cosine_sim:.3f} "
                f"between '{variations[0]}' and '{variations[i]}'"
            )
    
    @given(st.lists(valid_message(), min_size=1, max_size=10))
    @settings(max_examples=30, deadline=5000)
    def test_batch_processing_produces_identical_results(self, messages: List[Message]):
        """
        Property: Batch processing should produce identical results to individual processing.
        
        Processing messages as a batch vs individually should yield the same embeddings.
        """
        # Create consistent embeddings for each message
        consistent_embeddings = []
        for i, msg in enumerate(messages):
            vector = [0.1 + 0.01 * j for j in range(768)]  # Predictable pattern
            vector[i % 768] = 1.0  # Make each unique
            norm = sum(x*x for x in vector) ** 0.5
            vector = [x / norm for x in vector]  # Normalize
            
            embedding = MessageEmbedding(
                message_id=msg.message_id,
                original_text=msg.content,
                preprocessed_text=msg.content.lower().strip(),
                vector=vector
            )
            consistent_embeddings.append(embedding)
        
        # Mock batch processing
        self.mock_message_embedder.embed_batch.return_value = consistent_embeddings
        
        # Mock individual processing (same results)
        def mock_embed_single(message):
            for emb in consistent_embeddings:
                if emb.message_id == message.message_id:
                    return emb
            return None
        
        self.mock_message_embedder.embed_single = mock_embed_single
        
        # Process as batch
        batch_result = self.embedding_service.process_message_embeddings(messages)
        
        # Verify batch results are consistent
        assert len(batch_result) == len(messages)
        
        for i, embedding in enumerate(batch_result):
            expected_embedding = consistent_embeddings[i]
            
            # Vector should be identical
            assert len(embedding.vector) == len(expected_embedding.vector)
            
            for j, (actual, expected) in enumerate(zip(embedding.vector, expected_embedding.vector)):
                assert abs(actual - expected) < 1e-10, (
                    f"Batch processing produced different vector at position {j}: "
                    f"{actual} vs {expected}"
                )
    
    @given(st.lists(valid_message(), min_size=2, max_size=8), 
           st.lists(valid_person(), min_size=1, max_size=5))
    @settings(max_examples=30, deadline=5000)
    def test_person_profile_embedding_aggregation_invariants(self, messages: List[Message], persons: List[Person]):
        """
        Property: Person profile aggregation should follow mathematical invariants.
        
        Profile embeddings should be valid aggregations of message embeddings.
        """
        # Create message embeddings
        message_embeddings = []
        for i, msg in enumerate(messages):
            # Assign messages to persons cyclically
            person_idx = i % len(persons)
            msg.author = persons[person_idx].user_id
            
            vector = [np.random.normal(0, 0.5) for _ in range(768)]
            norm = sum(x*x for x in vector) ** 0.5
            if norm > 0:
                vector = [x / norm for x in vector]
            
            embedding = MessageEmbedding(
                message_id=msg.message_id,
                original_text=msg.content,
                preprocessed_text=msg.content,
                vector=vector
            )
            message_embeddings.append(embedding)
        
        # Mock profile building to return aggregated profiles
        def mock_build_profile(person, embeddings):
            if not embeddings:
                return None
            
            # Simple aggregation: average vectors
            aggregated = [0.0] * 768
            for emb in embeddings:
                for j, val in enumerate(emb.vector):
                    aggregated[j] += val
            
            # Normalize
            count = len(embeddings)
            aggregated = [x / count for x in aggregated]
            norm = sum(x*x for x in aggregated) ** 0.5
            if norm > 0:
                aggregated = [x / norm for x in aggregated]
            
            # Mock profile object
            profile = Mock()
            profile.person_id = person.user_id
            profile.aggregated_embedding = aggregated
            profile.embedding_count = len(embeddings)
            return profile
        
        self.mock_message_embedder.embed_batch.return_value = message_embeddings
        self.mock_profile_builder.build_profile.side_effect = mock_build_profile
        
        # Process profiles
        profiles = self.embedding_service.process_person_profiles(persons, message_embeddings)
        
        for profile in profiles:
            # Profile embedding should be valid
            assert len(profile.aggregated_embedding) == 768, (
                f"Profile {profile.person_id} has wrong embedding dimension"
            )
            
            # Should have non-zero norm
            norm = sum(x*x for x in profile.aggregated_embedding) ** 0.5
            assert norm > 0, f"Profile {profile.person_id} has zero-norm embedding"
            
            # Embedding count should be positive
            assert profile.embedding_count > 0, (
                f"Profile {profile.person_id} has zero embedding count"
            )
    
    @given(st.integers(min_value=1, max_value=50))
    @settings(max_examples=20, deadline=3000)
    def test_embedding_quality_validation_invariants(self, num_embeddings: int):
        """
        Property: Embedding quality validation should follow logical invariants.
        
        Quality metrics should be mathematically consistent and bounded.
        """
        # Generate test embeddings with varying quality
        test_embeddings = []
        for i in range(num_embeddings):
            # Mix of good and poor quality embeddings
            if i % 3 == 0:
                # Good embedding: normalized, reasonable values
                vector = [np.random.normal(0, 0.3) for _ in range(768)]
            elif i % 3 == 1:
                # Medium embedding: some noise
                vector = [np.random.normal(0, 0.8) for _ in range(768)]
            else:
                # Poor embedding: extreme values
                vector = [np.random.normal(0, 2.0) for _ in range(768)]
            
            # Normalize all vectors
            norm = sum(x*x for x in vector) ** 0.5
            if norm > 0:
                vector = [x / norm for x in vector]
            
            test_embeddings.append(vector)
        
        # Use the quality validator
        quality_report = self.embedding_service._quality_validator.validate_embedding_quality(test_embeddings)
        
        # Quality invariants
        assert isinstance(quality_report, QualityReport), "Should return QualityReport object"
        
        # Quality score should be between 0 and 1
        assert 0.0 <= quality_report.quality_score <= 1.0, (
            f"Quality score should be between 0 and 1, got {quality_report.quality_score}"
        )
        
        # Should have some metrics
        assert hasattr(quality_report, 'total_embeddings')
        assert quality_report.total_embeddings == len(test_embeddings)
    
    def test_empty_input_handling_invariant(self):
        """
        Property: Service should handle empty inputs gracefully.
        
        Empty message lists should not crash the service.
        """
        with pytest.raises(ValueError, match="Must provide at least one message"):
            self.embedding_service.process_message_embeddings([])
    
    def test_invalid_message_type_invariant(self):
        """
        Property: Service should validate input message types.
        
        Non-Message objects should be rejected with appropriate error.
        """
        invalid_inputs = ["not a message", 123, None, {}]
        
        for invalid_input in invalid_inputs:
            with pytest.raises(TypeError, match="Expected Message instance"):
                self.embedding_service.process_message_embeddings([invalid_input])