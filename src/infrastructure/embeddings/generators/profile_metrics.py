"""
Profile metrics calculator for person profile building.

This module provides utility functions to calculate activity weights,
recency scores, and expertise scores for person profiles.
"""
from typing import List, Dict
from datetime import datetime, timezone, timedelta
import numpy as np

from src.domain.entities.person import Person
from .profile_models import MessageEmbedding


class ProfileMetricsCalculator:
    """
    Calculates various metrics for person profiles.
    
    Handles calculation of activity weights, recency scores,
    message weights, and expertise scores.
    """
    
    def __init__(self):
        """Initialize metrics calculator."""
        self.message_type_weights = {
            "code": 1.5,
            "text": 1.0,
            "image": 0.8,
            "file": 1.2
        }
    
    def calculate_message_weights(self, message_embeddings: List[MessageEmbedding]) -> List[float]:
        """Calculate weights for each message based on type and recency."""
        if not message_embeddings:
            return []
            
        weights = []
        current_time = datetime.now(timezone.utc)
        
        for embedding in message_embeddings:
            # Base weight from message type
            type_weight = self.message_type_weights.get(embedding.message_type, 1.0)
            
            # Recency weight (more recent = higher weight)
            days_old = (current_time - embedding.timestamp).days
            recency_weight = np.exp(-days_old / 30.0)  # Decay with 30-day half-life
            
            # Combined weight
            weight = type_weight * recency_weight
            weights.append(weight)
        
        # Normalize weights to sum to 1.0
        total_weight = sum(weights)
        if total_weight > 0:
            weights = [w / total_weight for w in weights]
        else:
            # Fallback to equal weights
            weights = [1.0 / len(message_embeddings)] * len(message_embeddings)
            
        return weights
    
    def calculate_expertise_scores(self, message_embeddings: List[MessageEmbedding], 
                                 expertise_areas: List[str]) -> Dict[str, float]:
        """Calculate confidence scores for each expertise area."""
        if not expertise_areas:
            return {}
            
        # For now, assign equal scores. In real implementation,
        # this could analyze cluster coherence and message quality
        base_score = 0.7
        scores = {}
        
        for area in expertise_areas:
            # Adjust score based on number of related messages
            area_score = min(base_score + (len(message_embeddings) * 0.01), 0.95)
            scores[area] = area_score
            
        return scores
    
    def calculate_activity_weight(self, person: Person, 
                                message_embeddings: List[MessageEmbedding]) -> float:
        """Calculate activity weight based on messaging patterns."""
        # Factors: total messages, consistency, recent activity
        
        # Message volume factor
        volume_factor = min(person.message_count / 100.0, 1.0)  # Normalize to 100 messages
        
        # Consistency factor (regular messaging)
        if len(message_embeddings) > 1:
            timestamps = [emb.timestamp for emb in message_embeddings]
            timestamps.sort()
            intervals = [(timestamps[i+1] - timestamps[i]).days 
                        for i in range(len(timestamps)-1)]
            avg_interval = np.mean(intervals)
            consistency_factor = np.exp(-avg_interval / 7.0)  # Weekly consistency ideal
        else:
            consistency_factor = 0.5
            
        # Recent activity factor
        recent_messages = [emb for emb in message_embeddings 
                          if (datetime.now(timezone.utc) - emb.timestamp).days <= 30]
        recent_factor = min(len(recent_messages) / len(message_embeddings) * 2, 1.0)
        
        # Combine factors
        activity_weight = (volume_factor * 0.4 + consistency_factor * 0.3 + recent_factor * 0.3)
        
        return min(max(activity_weight, 0.0), 1.0)
    
    def calculate_recency_score(self, message_embeddings: List[MessageEmbedding]) -> float:
        """Calculate recency score based on how recent the messages are."""
        if not message_embeddings:
            return 0.0
            
        current_time = datetime.now(timezone.utc)
        
        # Find the most recent message
        most_recent = max(message_embeddings, key=lambda x: x.timestamp)
        days_since_last = (current_time - most_recent.timestamp).days
        
        # Calculate score with exponential decay (30-day half-life)
        recency_score = np.exp(-days_since_last / 30.0)
        
        return min(max(recency_score, 0.0), 1.0)