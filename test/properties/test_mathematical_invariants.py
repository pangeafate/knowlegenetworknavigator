"""
Property-based tests for mathematical invariants in vector operations.

Tests fundamental mathematical properties that should hold for all vector
operations including normalization, dot products, cosine similarity, and
vector arithmetic operations.
"""
import pytest
import numpy as np
from pathlib import Path
from typing import List, Tuple, Any
from unittest.mock import Mock, patch
from hypothesis import given, strategies as st, assume, settings, HealthCheck
import math

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from src.infrastructure.embeddings.labse_encoder import LaBSEEncoder
from src.infrastructure.embeddings.generators.message_embedding import MessageEmbedding


# Custom strategies for mathematical testing
@st.composite
def normalized_vector(draw, dimension: int = 768) -> List[float]:
    """Generate a normalized vector with unit length."""
    # Use smaller dimension for property testing efficiency
    test_dimension = min(dimension, 10) if dimension > 10 else dimension
    raw_vector = [draw(st.floats(min_value=-1.0, max_value=1.0, 
                                allow_nan=False, allow_infinity=False)) 
                  for _ in range(test_dimension)]
    
    # Extend to full dimension with zeros if needed
    if dimension > test_dimension:
        raw_vector.extend([0.0] * (dimension - test_dimension))
    
    # Normalize to unit length
    magnitude = sum(x*x for x in raw_vector) ** 0.5
    if magnitude == 0:
        raw_vector[0] = 1.0
        magnitude = 1.0
    
    return [x / magnitude for x in raw_vector]


@st.composite
def non_zero_vector(draw, dimension: int = 768) -> List[float]:
    """Generate a non-zero vector."""
    # Use smaller dimension for efficiency
    test_dimension = min(dimension, 10) if dimension > 10 else dimension
    vector = [draw(st.floats(min_value=-10.0, max_value=10.0, 
                           allow_nan=False, allow_infinity=False)) 
              for _ in range(test_dimension)]
    
    # Extend to full dimension with zeros if needed
    if dimension > test_dimension:
        vector.extend([0.0] * (dimension - test_dimension))
    
    # Ensure at least one non-zero element
    if all(abs(x) < 1e-10 for x in vector):
        vector[0] = 1.0
    
    return vector


@st.composite
def vector_pair(draw, dimension: int = 768) -> Tuple[List[float], List[float]]:
    """Generate a pair of compatible vectors for operations."""
    v1 = draw(normalized_vector(dimension))
    v2 = draw(normalized_vector(dimension))
    return v1, v2


class TestMathematicalInvariants:
    """Property-based tests for mathematical invariants in vector operations."""
    
    def setup_method(self):
        """Setup test fixtures."""
        # Mock the LaBSE encoder to avoid loading the actual model
        self.mock_encoder = Mock(spec=LaBSEEncoder)
        self.mock_encoder.get_dimension.return_value = 768
    
    @given(non_zero_vector())
    @settings(max_examples=30, deadline=5000, suppress_health_check=[HealthCheck.large_base_example])
    def test_vector_normalization_invariant(self, vector: List[float]):
        """
        Property: Normalizing a vector should always result in unit length.
        
        For any non-zero vector v, ||normalize(v)|| = 1.0
        """
        # Calculate original magnitude
        original_magnitude = sum(x*x for x in vector) ** 0.5
        assume(original_magnitude > 1e-10)  # Avoid near-zero vectors
        
        # Normalize the vector
        normalized = [x / original_magnitude for x in vector]
        
        # Calculate normalized magnitude
        normalized_magnitude = sum(x*x for x in normalized) ** 0.5
        
        # Property: normalized vector should have unit length
        assert abs(normalized_magnitude - 1.0) < 1e-10, (
            f"Normalized vector magnitude is {normalized_magnitude}, expected 1.0"
        )
    
    @given(vector_pair())
    @settings(max_examples=30, deadline=5000, suppress_health_check=[HealthCheck.large_base_example])
    def test_dot_product_commutativity_invariant(self, vectors: Tuple[List[float], List[float]]):
        """
        Property: Dot product is commutative.
        
        For any vectors a and b: a·b = b·a
        """
        a, b = vectors
        
        # Calculate dot products both ways
        dot_ab = sum(x * y for x, y in zip(a, b))
        dot_ba = sum(x * y for x, y in zip(b, a))
        
        # Property: commutativity
        assert abs(dot_ab - dot_ba) < 1e-10, (
            f"Dot product commutativity failed: a·b = {dot_ab}, b·a = {dot_ba}"
        )
    
    @given(st.lists(normalized_vector(), min_size=3, max_size=3))
    @settings(max_examples=20, deadline=6000, suppress_health_check=[HealthCheck.large_base_example])
    def test_vector_addition_associativity_invariant(self, vectors: List[List[float]]):
        """
        Property: Vector addition is associative.
        
        For any vectors a, b, c: (a + b) + c = a + (b + c)
        """
        a, b, c = vectors
        
        # Calculate (a + b) + c
        ab = [x + y for x, y in zip(a, b)]
        ab_c = [x + y for x, y in zip(ab, c)]
        
        # Calculate a + (b + c)
        bc = [x + y for x, y in zip(b, c)]
        a_bc = [x + y for x, y in zip(a, bc)]
        
        # Property: associativity
        for i, (left, right) in enumerate(zip(ab_c, a_bc)):
            assert abs(left - right) < 1e-10, (
                f"Vector addition associativity failed at index {i}: "
                f"(a+b)+c = {left}, a+(b+c) = {right}"
            )
    
    @given(vector_pair())
    @settings(max_examples=30, deadline=5000, suppress_health_check=[HealthCheck.large_base_example])
    def test_cosine_similarity_bounds_invariant(self, vectors: Tuple[List[float], List[float]]):
        """
        Property: Cosine similarity must be bounded between -1 and 1.
        
        For any vectors a and b: -1 ≤ cos_sim(a, b) ≤ 1
        """
        a, b = vectors
        
        # Calculate cosine similarity manually
        dot_product = sum(x * y for x, y in zip(a, b))
        norm_a = sum(x * x for x in a) ** 0.5
        norm_b = sum(x * x for x in b) ** 0.5
        
        assume(norm_a > 1e-10 and norm_b > 1e-10)  # Avoid division by zero
        
        cosine_sim = dot_product / (norm_a * norm_b)
        
        # Property: bounded similarity (with floating point tolerance)
        assert -1.0 - 1e-10 <= cosine_sim <= 1.0 + 1e-10, (
            f"Cosine similarity {cosine_sim} is outside bounds [-1, 1] (with tolerance)"
        )
    
    @given(normalized_vector())
    @settings(max_examples=20, deadline=5000, suppress_health_check=[HealthCheck.large_base_example])
    def test_cosine_similarity_self_invariant(self, vector: List[float]):
        """
        Property: Cosine similarity of a vector with itself equals 1.
        
        For any vector v: cos_sim(v, v) = 1.0
        """
        # Calculate cosine similarity with itself
        dot_product = sum(x * x for x in vector)  # v·v
        norm_squared = sum(x * x for x in vector)  # ||v||²
        
        # For normalized vector, ||v|| = 1, so cos_sim = v·v / (||v|| * ||v||) = v·v / 1
        cosine_sim = dot_product / norm_squared if norm_squared > 0 else 0
        
        # Property: self-similarity should be 1.0
        assert abs(cosine_sim - 1.0) < 1e-10, (
            f"Cosine similarity with self is {cosine_sim}, expected 1.0"
        )
    
    @given(st.lists(st.floats(min_value=-5.0, max_value=5.0, 
                             allow_nan=False, allow_infinity=False),
                    min_size=768, max_size=768))
    @settings(max_examples=20, deadline=6000, suppress_health_check=[HealthCheck.large_base_example])
    def test_embedding_dimension_consistency_invariant(self, raw_vector: List[float]):
        """
        Property: All embeddings must have exactly 768 dimensions.
        
        This tests the MessageEmbedding validation invariant.
        """
        # Normalize the vector to make it valid
        magnitude = sum(x*x for x in raw_vector) ** 0.5
        if magnitude == 0:
            raw_vector[0] = 1.0
            magnitude = 1.0
        normalized_vector = [x / magnitude for x in raw_vector]
        
        # Create MessageEmbedding - should succeed for 768-dim vector
        embedding = MessageEmbedding(
            message_id="test_msg",
            vector=normalized_vector,
            preprocessed_text="test text",
            original_text="test text"
        )
        
        # Property: dimension consistency
        assert len(embedding.vector) == 768, (
            f"Embedding has {len(embedding.vector)} dimensions, expected 768"
        )
    
    @given(st.lists(st.floats(min_value=-5.0, max_value=5.0, 
                             allow_nan=False, allow_infinity=False),
                    min_size=1, max_size=1000).filter(lambda x: len(x) != 768))
    @settings(max_examples=20, deadline=3000)
    def test_invalid_embedding_dimension_invariant(self, invalid_vector: List[float]):
        """
        Property: MessageEmbedding must reject non-768-dimensional vectors.
        
        This tests the dimension validation invariant.
        """
        assume(len(invalid_vector) != 768)
        
        # Property: invalid dimensions should raise ValueError
        with pytest.raises(ValueError, match="Vector must be 768-dimensional"):
            MessageEmbedding(
                message_id="test_msg",
                vector=invalid_vector,
                preprocessed_text="test text",
                original_text="test text"
            )
    
    @given(st.lists(normalized_vector(), min_size=2, max_size=3))
    @settings(max_examples=20, deadline=6000, suppress_health_check=[HealthCheck.large_base_example])
    def test_vector_scaling_invariant(self, vectors: List[List[float]]):
        """
        Property: Scaling a vector should preserve direction but change magnitude.
        
        For vector v and scalar s > 0: normalize(s*v) = normalize(v)
        """
        base_vector = vectors[0]
        scale_factor = 2.5  # Positive scaling factor
        
        # Scale the vector
        scaled_vector = [x * scale_factor for x in base_vector]
        
        # Normalize both vectors
        def normalize(v):
            magnitude = sum(x*x for x in v) ** 0.5
            if magnitude == 0:
                return v
            return [x / magnitude for x in v]
        
        normalized_original = normalize(base_vector)
        normalized_scaled = normalize(scaled_vector)
        
        # Property: direction preservation
        for i, (orig, scaled) in enumerate(zip(normalized_original, normalized_scaled)):
            assert abs(orig - scaled) < 1e-10, (
                f"Vector scaling changed direction at index {i}: "
                f"original = {orig}, scaled = {scaled}"
            )
    
    @given(vector_pair())
    @settings(max_examples=20, deadline=5000, suppress_health_check=[HealthCheck.large_base_example])
    def test_triangle_inequality_invariant(self, vectors: Tuple[List[float], List[float]]):
        """
        Property: Triangle inequality for vector norms.
        
        For any vectors a and b: ||a + b|| ≤ ||a|| + ||b||
        """
        a, b = vectors
        
        # Calculate vector sum
        sum_vector = [x + y for x, y in zip(a, b)]
        
        # Calculate magnitudes
        norm_a = sum(x*x for x in a) ** 0.5
        norm_b = sum(x*x for x in b) ** 0.5
        norm_sum = sum(x*x for x in sum_vector) ** 0.5
        
        # Property: triangle inequality
        assert norm_sum <= norm_a + norm_b + 1e-10, (
            f"Triangle inequality violated: ||a+b|| = {norm_sum}, "
            f"||a|| + ||b|| = {norm_a + norm_b}"
        )
    
    @given(st.integers(min_value=1, max_value=10))
    @settings(max_examples=20, deadline=3000) 
    def test_zero_vector_properties_invariant(self, dimension: int):
        """
        Property: Zero vector has specific mathematical properties.
        
        For zero vector 0: ||0|| = 0, 0·v = 0 for any v
        """
        # Create zero vector
        zero_vector = [0.0] * dimension
        non_zero_vector = [1.0] + [0.0] * (dimension - 1)
        
        # Property: zero magnitude
        zero_magnitude = sum(x*x for x in zero_vector) ** 0.5
        assert zero_magnitude == 0.0, f"Zero vector magnitude is {zero_magnitude}, expected 0.0"
        
        # Property: dot product with any vector is zero
        dot_product = sum(x * y for x, y in zip(zero_vector, non_zero_vector))
        assert dot_product == 0.0, f"Dot product with zero vector is {dot_product}, expected 0.0"
    
    def test_mathematical_constants_invariant(self):
        """
        Property: Mathematical constants should have expected values.
        
        Test fundamental mathematical relationships.
        """
        # Property: π is approximately 3.14159
        assert abs(math.pi - 3.14159265359) < 1e-10
        
        # Property: e is approximately 2.71828
        assert abs(math.e - 2.71828182846) < 1e-10
        
        # Property: √2 is approximately 1.41421
        assert abs(math.sqrt(2) - 1.41421356237) < 1e-10