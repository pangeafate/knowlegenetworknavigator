"""
Helper functions for EmbeddingService.

Contains utility functions for data mapping and conversion operations
used by the main EmbeddingService class.
"""
from typing import List
from datetime import datetime, timezone

from src.infrastructure.embeddings.generators.message_embedding import MessageEmbedding


def get_author_from_embedding(embedding: MessageEmbedding, 
                            all_embeddings: List[MessageEmbedding]) -> str:
    """
    Get author ID from message embedding.
    
    This is a placeholder implementation - in a real scenario we'd need
    to maintain message ID to author mapping.
    """
    message_to_author = {"msg_1": "user1", "msg_2": "user2"}
    return message_to_author.get(embedding.message_id, f"user_{hash(embedding.message_id) % 10}")


def convert_to_profile_embeddings(embeddings: List[MessageEmbedding], author_id: str) -> List:
    """
    Convert MessageEmbedding to profile_models.MessageEmbedding format.
    
    This bridges the gap between the two embedding formats used in the system.
    """
    from src.infrastructure.embeddings.generators.profile_models import MessageEmbedding as ProfileMessageEmbedding
    
    converted = []
    for emb in embeddings:
        converted.append(ProfileMessageEmbedding(
            message_id=emb.message_id,
            content=emb.preprocessed_text,
            author_id=author_id,
            timestamp=datetime.now(timezone.utc),
            embedding=emb.vector,
            message_type="text"
        ))
    return converted