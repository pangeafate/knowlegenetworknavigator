"""
Data transformer for converting domain entities to database formats.

This module provides transformation capabilities to convert parsed domain entities
(Message, Person, ChatSession) to their corresponding database representations
(Neo4j nodes, Qdrant vectors) with proper mapping and validation.
"""
import uuid
import logging
from typing import List, Optional
from datetime import datetime

from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession
from src.infrastructure.databases.neo4j.node_models import PersonNode, MessageNode, ThreadNode
from src.infrastructure.databases.qdrant.vector_models import MessageVector, PersonVector

logger = logging.getLogger(__name__)


class DataTransformer:
    """
    Transforms domain entities to database format representations.
    
    Handles mapping between domain models and database-specific models
    including Neo4j nodes and Qdrant vectors with placeholder embeddings.
    """
    
    def __init__(self):
        """Initialize the data transformer."""
        self._language_keywords = {
            'ru': {'и', 'в', 'на', 'с', 'по', 'для', 'от', 'до', 'при', 'что'},
            'en': {'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of'}
        }

    def message_to_node(self, message: Message) -> MessageNode:
        """
        Transform domain Message to Neo4j MessageNode.
        
        Args:
            message: Domain message entity
            
        Returns:
            Neo4j message node representation
        """
        if not message:
            raise AttributeError("Message cannot be None")
            
        language = self._detect_language(message.content)
        
        return MessageNode(
            id=message.id,
            content=message.content,
            timestamp=message.timestamp,
            type=message.message_type.value,
            language=language
        )

    def person_to_node(self, person: Person) -> PersonNode:
        """
        Transform domain Person to Neo4j PersonNode.
        
        Args:
            person: Domain person entity
            
        Returns:
            Neo4j person node representation
        """
        return PersonNode(
            id=person.user_id,
            name=person.name,
            first_seen=person.first_seen,
            last_seen=person.last_seen,
            message_count=person.message_count
        )

    def chat_session_to_thread_node(self, chat_session: ChatSession) -> ThreadNode:
        """
        Transform domain ChatSession to Neo4j ThreadNode.
        
        Args:
            chat_session: Domain chat session entity
            
        Returns:
            Neo4j thread node representation
        """
        # Generate consistent thread ID based on chat session properties
        thread_id = f"thread_{hash((chat_session.chat_name, chat_session.start_date)) % 1000000:06d}"
        
        return ThreadNode(
            id=thread_id,
            started_at=chat_session.start_date,
            last_activity=chat_session.end_date,
            participant_count=chat_session.participant_count,
            message_count=chat_session.message_count
        )

    def message_to_vector(self, message: Message) -> MessageVector:
        """
        Transform domain Message to Qdrant MessageVector.
        
        Args:
            message: Domain message entity
            
        Returns:
            Qdrant message vector representation with placeholder embedding
            
        Note:
            If message doesn't have thread_id, generates a default thread based on author
        """
        # Generate thread_id if missing - use a default thread for messages without explicit thread
        thread_id = message.thread_id or f"default_thread_{message.author}"
            
        # Create placeholder 768-dimensional zero vector for LaBSE embeddings
        placeholder_embedding = [0.0] * 768
        
        return MessageVector(
            message_id=message.id,
            author=message.author,
            content=message.content,
            timestamp=message.timestamp,
            thread_id=thread_id,
            vector_embedding=placeholder_embedding
        )

    def person_to_vector(self, person: Person) -> PersonVector:
        """
        Transform domain Person to Qdrant PersonVector.
        
        Args:
            person: Domain person entity
            
        Returns:
            Qdrant person vector representation with placeholder embedding
        """
        # Create placeholder 768-dimensional zero vector
        placeholder_embedding = [0.0] * 768
        
        return PersonVector(
            person_id=person.user_id,
            name=person.name,
            message_count=person.message_count,
            expertise_areas=[],  # Placeholder empty expertise areas
            vector_embedding=placeholder_embedding
        )

    def batch_messages_to_nodes(self, messages: List[Message]) -> List[MessageNode]:
        """
        Transform multiple messages to Neo4j nodes efficiently.
        
        Args:
            messages: List of domain message entities
            
        Returns:
            List of Neo4j message nodes
        """
        if not messages:
            return []
            
        return [self.message_to_node(message) for message in messages]

    def batch_messages_to_vectors(self, messages: List[Message]) -> List[MessageVector]:
        """
        Transform multiple messages to Qdrant vectors efficiently.
        
        Args:
            messages: List of domain message entities
            
        Returns:
            List of Qdrant message vectors
        """
        if not messages:
            return []
            
        return [self.message_to_vector(message) for message in messages]

    def batch_persons_to_nodes(self, persons: List[Person]) -> List[PersonNode]:
        """
        Transform multiple persons to Neo4j nodes efficiently.
        
        Args:
            persons: List of domain person entities
            
        Returns:
            List of Neo4j person nodes
        """
        if not persons:
            return []
            
        return [self.person_to_node(person) for person in persons]

    def batch_persons_to_vectors(self, persons: List[Person]) -> List[PersonVector]:
        """
        Transform multiple persons to Qdrant vectors efficiently.
        
        Args:
            persons: List of domain person entities
            
        Returns:
            List of Qdrant person vectors
        """
        if not persons:
            return []
            
        return [self.person_to_vector(person) for person in persons]

    def _detect_language(self, content: str) -> str:
        """
        Detect language of message content using keyword heuristics.
        
        Args:
            content: Message content to analyze
            
        Returns:
            Language code ('ru', 'en', or 'unknown')
        """
        if not content or not content.strip():
            return "unknown"
            
        # Check for Cyrillic characters (Russian)
        has_cyrillic = any('\u0400' <= char <= '\u04FF' for char in content)
        
        if has_cyrillic:
            return "ru"
            
        # Check for common English patterns
        words = set(content.lower().split())
        en_matches = len(words & self._language_keywords['en'])
        
        # If we have common English words, classify as English
        if en_matches > 0:
            return "en"
            
        # Default fallback - if Latin script without common words, still English
        if all(ord(char) < 256 for char in content if char.isalpha()):
            return "en"
            
        return "unknown"