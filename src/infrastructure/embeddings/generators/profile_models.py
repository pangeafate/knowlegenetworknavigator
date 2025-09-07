"""
Data models for person profile building from message embeddings.

This module defines the core data structures used in person profile building,
including message embeddings and comprehensive person profiles.
"""
from dataclasses import dataclass
from typing import List, Dict
from datetime import datetime


@dataclass(frozen=True)
class MessageEmbedding:
    """
    Represents a message with its embedding vector and metadata.
    
    Used as input for profile building to aggregate person expertise
    based on their message content and context.
    """
    message_id: str
    content: str
    author_id: str
    timestamp: datetime
    embedding: List[float]
    message_type: str  # "text", "code", "image", etc.
    
    def __post_init__(self) -> None:
        """Validate message embedding after initialization."""
        if not self.message_id.strip():
            raise ValueError("Message ID cannot be empty")
            
        if not self.author_id.strip():
            raise ValueError("Author ID cannot be empty")
            
        if not isinstance(self.embedding, list):
            raise ValueError("Embedding must be a list of floats")
            
        if len(self.embedding) != 768:
            raise ValueError("Vector embedding must be 768-dimensional")
            
        if not all(isinstance(x, (int, float)) for x in self.embedding):
            raise ValueError("Embedding must contain only numeric values")


@dataclass(frozen=True)
class PersonProfile:
    """
    Comprehensive person profile built from aggregated message embeddings.
    
    Contains expertise areas, activity metrics, and aggregated semantic
    representation of the person's communication patterns.
    """
    person_id: str
    name: str
    expertise_areas: List[str]
    expertise_scores: Dict[str, float]
    aggregated_embedding: List[float]
    activity_weight: float
    message_count: int
    recency_score: float
    
    def __post_init__(self) -> None:
        """Validate person profile after initialization."""
        if not self.person_id.strip():
            raise ValueError("Person ID cannot be empty")
            
        if not self.name.strip():
            raise ValueError("Person name cannot be empty")
            
        if not isinstance(self.aggregated_embedding, list):
            raise ValueError("Aggregated embedding must be a list")
            
        if len(self.aggregated_embedding) != 768:
            raise ValueError("Aggregated embedding must be 768-dimensional")
            
        if not (0.0 <= self.activity_weight <= 1.0):
            raise ValueError("Activity weight must be between 0.0 and 1.0")
            
        if not (0.0 <= self.recency_score <= 1.0):
            raise ValueError("Recency score must be between 0.0 and 1.0")
            
        if self.message_count < 0:
            raise ValueError("Message count cannot be negative")