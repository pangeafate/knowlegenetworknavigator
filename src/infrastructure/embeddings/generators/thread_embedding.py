"""
ThreadEmbedding dataclass for conversation thread embeddings.

This module defines the data structure for thread-level embeddings that capture
conversational context, participant contributions, and thread summaries.
"""
from dataclasses import dataclass
from typing import List, Dict

from src.infrastructure.databases.qdrant.vector_models import ThreadVector


@dataclass(frozen=True)
class ThreadEmbedding:
    """
    Data structure for thread-level embedding results.
    
    Contains thread context information including participant contributions,
    conversation summary, and the resulting vector embedding for semantic search.
    """
    thread_id: str
    thread_summary: str
    participant_weights: Dict[str, float]
    message_count: int
    vector: List[float]
    chat_session_name: str
    
    def __post_init__(self) -> None:
        """Validate thread embedding data after initialization."""
        if not self.thread_id.strip():
            raise ValueError("Thread ID cannot be empty")
        
        if not self.chat_session_name.strip():
            raise ValueError("Chat session name cannot be empty")
            
        if self.message_count <= 0:
            raise ValueError("Message count must be positive")
            
        if not isinstance(self.vector, list):
            raise ValueError("Vector must be a list of floats")
            
        if len(self.vector) != 768:
            raise ValueError("Vector must be 768-dimensional for LaBSE embeddings")
            
        if not all(isinstance(x, (int, float)) for x in self.vector):
            raise ValueError("Vector must contain only numeric values")
            
        if not isinstance(self.participant_weights, dict):
            raise ValueError("Participant weights must be a dictionary")
            
        if not self.participant_weights:
            raise ValueError("Participant weights cannot be empty")
            
        # Validate participant weights sum to approximately 1.0
        total_weight = sum(self.participant_weights.values())
        if abs(total_weight - 1.0) > 0.01:
            raise ValueError("Participant weights must sum to approximately 1.0")
            
        # Validate all weights are between 0 and 1
        for participant, weight in self.participant_weights.items():
            if not 0 <= weight <= 1:
                raise ValueError(f"Participant weight for {participant} must be between 0 and 1")
    
    def to_thread_vector(self) -> ThreadVector:
        """
        Convert to ThreadVector format for Qdrant storage.
        
        Returns:
            ThreadVector compatible with existing storage format
        """
        return ThreadVector(
            thread_id=self.thread_id,
            participants=list(self.participant_weights.keys()),
            message_count=self.message_count,
            topic_summary=self.thread_summary,
            vector_embedding=self.vector
        )
    
    @property
    def primary_participant(self) -> str:
        """
        Get the participant with the highest contribution weight.
        
        Returns:
            The participant ID with the maximum weight
        """
        return max(self.participant_weights, key=self.participant_weights.get)
    
    @property
    def participant_count(self) -> int:
        """
        Get the number of unique participants in this thread.
        
        Returns:
            Count of participants
        """
        return len(self.participant_weights)
    
    def get_participant_weight(self, participant_id: str) -> float:
        """
        Get the contribution weight for a specific participant.
        
        Args:
            participant_id: The participant to look up
            
        Returns:
            The weight value, or 0.0 if participant not found
        """
        return self.participant_weights.get(participant_id, 0.0)