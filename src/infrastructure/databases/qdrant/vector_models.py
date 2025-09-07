"""
Vector data models for Qdrant operations in Knowledge Network Navigator.

This module defines data models for vector operations including message vectors,
person vectors, and thread vectors with proper validation and serialization.
"""
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
import logging
from qdrant_client.models import PointStruct

logger = logging.getLogger(__name__)


@dataclass
class VectorPayload:
    """
    Base payload class for vector records.
    
    Encapsulates data and metadata for vector storage in Qdrant.
    """
    data: Dict[str, Any]
    metadata: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        """Validate payload after initialization."""
        if not self.data:
            raise ValueError("Payload data cannot be empty")
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert payload to dictionary format suitable for Qdrant.
        
        Returns:
            Dictionary with data and metadata merged
        """
        result = self.data.copy()
        if self.metadata:
            result.update(self.metadata)
        return result
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'VectorPayload':
        """
        Create VectorPayload from dictionary.
        
        Args:
            data: Dictionary containing payload data
            
        Returns:
            VectorPayload instance
        """
        return cls(data=data.copy())


@dataclass
class VectorRecord:
    """
    Generic vector record for Qdrant storage.
    
    Represents a vector with its ID, embedding, and associated payload data.
    """
    id: str
    vector: List[float]
    payload: VectorPayload
    
    def __post_init__(self):
        """Validate vector record after initialization."""
        if not self.id or not self.id.strip():
            raise ValueError("Vector ID cannot be empty")
            
        if not isinstance(self.vector, list):
            raise ValueError("Vector must be a list of floats")
            
        if len(self.vector) != 768:
            raise ValueError("Vector must be 768-dimensional for LaBSE embeddings")
            
        if not all(isinstance(x, (int, float)) for x in self.vector):
            raise ValueError("Vector must contain only numeric values")
    
    def to_qdrant_point(self) -> PointStruct:
        """
        Convert to Qdrant PointStruct format.
        
        Returns:
            PointStruct ready for Qdrant insertion
        """
        return PointStruct(
            id=self.id,
            vector=self.vector,
            payload=self.payload.to_dict()
        )


@dataclass
class MessageVector:
    """
    Vector representation of a message for semantic search.
    
    Contains message content, metadata, and vector embedding for storage in Qdrant.
    """
    message_id: str
    author: str
    content: str
    timestamp: datetime
    thread_id: str
    vector_embedding: List[float]
    
    def __post_init__(self):
        """Validate message vector after initialization."""
        if not self.message_id or not self.message_id.strip():
            raise ValueError("Message ID cannot be empty")
            
        if not self.author or not self.author.strip():
            raise ValueError("Author cannot be empty")
            
        if not isinstance(self.vector_embedding, list) or len(self.vector_embedding) != 768:
            raise ValueError("Vector embedding must be 768-dimensional")
    
    def to_vector_record(self) -> VectorRecord:
        """
        Convert to generic VectorRecord.
        
        Returns:
            VectorRecord suitable for Qdrant storage
        """
        payload_data = {
            "message_id": self.message_id,
            "author": self.author,
            "timestamp": int(self.timestamp.timestamp()),
            "thread_id": self.thread_id,
            "content_preview": self.content[:100]  # First 100 chars for preview
        }
        
        payload = VectorPayload(data=payload_data)
        
        return VectorRecord(
            id=self.message_id,
            vector=self.vector_embedding,
            payload=payload
        )


@dataclass  
class PersonVector:
    """
    Vector representation of a person for semantic search.
    
    Contains person profile information and vector embedding based on their messages.
    """
    person_id: str
    name: str
    message_count: int
    expertise_areas: List[str]
    vector_embedding: List[float]
    
    def __post_init__(self):
        """Validate person vector after initialization."""
        if not self.person_id or not self.person_id.strip():
            raise ValueError("Person ID cannot be empty")
            
        if not self.name or not self.name.strip():
            raise ValueError("Person name cannot be empty")
            
        if self.message_count < 0:
            raise ValueError("Message count cannot be negative")
            
        if not isinstance(self.vector_embedding, list) or len(self.vector_embedding) != 768:
            raise ValueError("Vector embedding must be 768-dimensional")
    
    def to_vector_record(self) -> VectorRecord:
        """
        Convert to generic VectorRecord.
        
        Returns:
            VectorRecord suitable for Qdrant storage
        """
        payload_data = {
            "person_id": self.person_id,
            "name": self.name,
            "message_count": self.message_count,
            "expertise_areas": self.expertise_areas
        }
        
        payload = VectorPayload(data=payload_data)
        
        return VectorRecord(
            id=self.person_id,
            vector=self.vector_embedding,
            payload=payload
        )


@dataclass
class ThreadVector:
    """
    Vector representation of a conversation thread for semantic search.
    
    Contains thread summary information and vector embedding based on thread content.
    """
    thread_id: str
    participants: List[str]
    message_count: int
    topic_summary: str
    vector_embedding: List[float]
    
    def __post_init__(self):
        """Validate thread vector after initialization."""
        if not self.thread_id or not self.thread_id.strip():
            raise ValueError("Thread ID cannot be empty")
            
        if not self.participants:
            raise ValueError("Thread must have at least one participant")
            
        if self.message_count <= 0:
            raise ValueError("Thread must have at least one message")
            
        if not isinstance(self.vector_embedding, list) or len(self.vector_embedding) != 768:
            raise ValueError("Vector embedding must be 768-dimensional")
    
    def to_vector_record(self) -> VectorRecord:
        """
        Convert to generic VectorRecord.
        
        Returns:
            VectorRecord suitable for Qdrant storage
        """
        payload_data = {
            "thread_id": self.thread_id,
            "participants": self.participants,
            "message_count": self.message_count,
            "topic_summary": self.topic_summary
        }
        
        payload = VectorPayload(data=payload_data)
        
        return VectorRecord(
            id=self.thread_id,
            vector=self.vector_embedding,
            payload=payload
        )