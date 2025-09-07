"""
Person Profile Builder for aggregating message embeddings into expertise profiles.

This module provides the main ProfileBuilder class that orchestrates
the building of comprehensive person profiles from message embeddings.
"""
from typing import List
import logging
import numpy as np

from src.domain.entities.person import Person
from .profile_models import MessageEmbedding, PersonProfile
from .profile_metrics import ProfileMetricsCalculator
from .expertise_detector import ExpertiseDetector

logger = logging.getLogger(__name__)


class ProfileBuilder:
    """
    Builds person profiles by aggregating message embeddings.
    
    Uses machine learning techniques to detect expertise areas,
    calculate activity weights, and create semantic representations
    of person's communication patterns.
    """
    
    def __init__(self, max_clusters: int = 5):
        """
        Initialize ProfileBuilder.
        
        Args:
            max_clusters: Maximum number of clusters for expertise detection
        """
        self.max_clusters = max_clusters
        self.metrics_calculator = ProfileMetricsCalculator()
        self.expertise_detector = ExpertiseDetector(max_clusters)
    
    def build_profile(self, person: Person, message_embeddings: List[MessageEmbedding]) -> PersonProfile:
        """
        Build comprehensive person profile from message embeddings.
        
        Args:
            person: Person domain entity
            message_embeddings: List of message embeddings from the person
            
        Returns:
            PersonProfile: Comprehensive profile with expertise and metrics
            
        Raises:
            ValueError: If input validation fails
        """
        if not message_embeddings:
            raise ValueError("Must provide at least one message embedding")
            
        # Validate all embeddings belong to the person
        for embedding in message_embeddings:
            if embedding.author_id != person.user_id:
                raise ValueError(f"Message embedding author_id {embedding.author_id} does not match person user_id {person.user_id}")
        
        # Calculate weights for each message
        weights = self.metrics_calculator.calculate_message_weights(message_embeddings)
        
        # Extract embeddings for aggregation
        embeddings_list = [emb.embedding for emb in message_embeddings]
        
        # Aggregate embeddings using weights
        aggregated_embedding = self.aggregate_embeddings(embeddings_list, weights)
        
        # Detect expertise areas
        expertise_areas = self.expertise_detector.detect_expertise_areas(embeddings_list)
        
        # Calculate expertise scores
        expertise_scores = self.metrics_calculator.calculate_expertise_scores(
            message_embeddings, expertise_areas
        )
        
        # Calculate activity weight based on message volume and consistency
        activity_weight = self.metrics_calculator.calculate_activity_weight(
            person, message_embeddings
        )
        
        # Calculate recency score based on recent activity
        recency_score = self.metrics_calculator.calculate_recency_score(message_embeddings)
        
        return PersonProfile(
            person_id=person.user_id,
            name=person.name,
            expertise_areas=expertise_areas,
            expertise_scores=expertise_scores,
            aggregated_embedding=aggregated_embedding,
            activity_weight=activity_weight,
            message_count=len(message_embeddings),
            recency_score=recency_score
        )
    
    def aggregate_embeddings(self, embeddings: List[List[float]], weights: List[float]) -> List[float]:
        """
        Aggregate multiple embeddings using weighted averaging.
        
        Args:
            embeddings: List of embedding vectors
            weights: Corresponding weights for each embedding
            
        Returns:
            List[float]: Weighted average embedding
            
        Raises:
            ValueError: If inputs are invalid
        """
        if len(embeddings) != len(weights):
            raise ValueError("Embeddings and weights must have same length")
            
        if not np.isclose(sum(weights), 1.0, rtol=1e-5):
            raise ValueError("Weights must sum to 1.0")
            
        if not embeddings:
            raise ValueError("Must provide at least one embedding")
        
        # Convert to numpy for efficient computation
        embeddings_array = np.array(embeddings)
        weights_array = np.array(weights).reshape(-1, 1)
        
        # Calculate weighted average
        weighted_sum = np.sum(embeddings_array * weights_array, axis=0)
        
        return weighted_sum.tolist()
    
    def detect_expertise_areas(self, embeddings: List[List[float]]) -> List[str]:
        """
        Detect expertise areas using clustering of embeddings.
        
        Args:
            embeddings: List of message embeddings
            
        Returns:
            List[str]: Identified expertise areas
            
        Raises:
            ValueError: If no embeddings provided
        """
        return self.expertise_detector.detect_expertise_areas(embeddings)