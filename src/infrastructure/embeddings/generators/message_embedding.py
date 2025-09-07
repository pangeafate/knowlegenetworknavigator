"""
MessageEmbedding dataclass for Knowledge Network Navigator.

Data structure for message embedding results containing the original message content, 
preprocessed text, and the resulting vector embedding.
"""
from dataclasses import dataclass
from typing import List

from src.infrastructure.databases.qdrant.vector_models import MessageVector


@dataclass(frozen=True)
class MessageEmbedding:
    """
    Data structure for message embedding results.
    
    Contains the original message content, preprocessed text, 
    and the resulting vector embedding.
    """
    message_id: str
    vector: List[float]
    preprocessed_text: str
    original_text: str
    
    def __post_init__(self) -> None:
        """Validate embedding data after initialization."""
        if not self.message_id.strip():
            raise ValueError("Message ID cannot be empty")
        
        if not isinstance(self.vector, list):
            raise ValueError("Vector must be a list of floats")
            
        if len(self.vector) != 768:
            raise ValueError("Vector must be 768-dimensional for LaBSE embeddings")
            
        if not all(isinstance(x, (int, float)) for x in self.vector):
            raise ValueError("Vector must contain only numeric values")
    
    def to_message_vector(self) -> MessageVector:
        """
        Convert to MessageVector format for Qdrant storage.
        
        Returns:
            MessageVector compatible with existing storage format
        """
        from datetime import datetime, timezone
        
        # Create a basic MessageVector with required fields
        # In a real implementation, we'd need access to the original Message
        return MessageVector(
            message_id=self.message_id,
            author="unknown",  # Placeholder - would need original Message for this
            content=self.preprocessed_text[:1000],  # Truncate for storage
            timestamp=datetime.now(timezone.utc),  # Placeholder timestamp
            thread_id="",  # Placeholder - would need original Message for this
            vector_embedding=self.vector
        )