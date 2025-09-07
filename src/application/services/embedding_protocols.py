"""
Protocols for EmbeddingService dependencies.

Defines the interfaces for dependency injection, ensuring loose coupling
between the EmbeddingService and its dependencies.
"""
from typing import List, Protocol, Any

from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.infrastructure.embeddings.generators.message_embedding import MessageEmbedding
from src.infrastructure.embeddings.generators.profile_models import PersonProfile


class MessageEmbedderProtocol(Protocol):
    """Protocol for MessageEmbedder dependency."""
    
    def embed_batch(self, messages: List[Message]) -> List[MessageEmbedding]:
        """Embed a batch of messages."""
        ...


class ProfileBuilderProtocol(Protocol):
    """Protocol for ProfileBuilder dependency."""
    
    def build_profile(self, person: Person, 
                     message_embeddings: List[MessageEmbedding]) -> PersonProfile:
        """Build a person profile from embeddings."""
        ...


class VectorRepositoryProtocol(Protocol):
    """Protocol for VectorRepository dependency."""
    
    def upsert_batch_vectors(self, collection_name: str, 
                           vector_records: List[Any]) -> bool:
        """Store vectors in batch."""
        ...


class CollectionManagerProtocol(Protocol):
    """Protocol for CollectionManager dependency."""
    
    def collection_exists(self, collection_name: str) -> bool:
        """Check if collection exists."""
        ...
        
    def setup_all_collections(self) -> bool:
        """Setup all required collections."""
        ...