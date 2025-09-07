"""
EmbeddingService - Main orchestration service for the embedding pipeline.

This service coordinates the entire embedding pipeline, processing messages into embeddings,
building person profiles, and ensuring data quality throughout the process.
"""
import logging
import time
from typing import List, Dict

from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession
from src.infrastructure.embeddings.generators.message_embedding import MessageEmbedding
from .embedding_models import EmbeddingResult, QualityReport
from .embedding_protocols import (
    MessageEmbedderProtocol,
    ProfileBuilderProtocol, 
    VectorRepositoryProtocol,
    CollectionManagerProtocol
)
from .embedding_helpers import get_author_from_embedding, convert_to_profile_embeddings
from .embedding_quality_validator import EmbeddingQualityValidator

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Main orchestration service for the embedding pipeline.
    
    Coordinates MessageEmbedder, ProfileBuilder, and VectorManager to process
    all messages from SP_001 into embeddings, build person profiles, and ensure
    data quality throughout the process.
    """
    
    def __init__(
        self, 
        message_embedder: MessageEmbedderProtocol,
        profile_builder: ProfileBuilderProtocol,
        vector_repository: VectorRepositoryProtocol,
        collection_manager: CollectionManagerProtocol
    ) -> None:
        """Initialize EmbeddingService with dependencies."""
        self.message_embedder = message_embedder
        self.profile_builder = profile_builder
        self.vector_repository = vector_repository
        self.collection_manager = collection_manager
        self._quality_validator = EmbeddingQualityValidator()
        self._last_processing_time = 0.0
    
    def generate_all_embeddings(
        self,
        messages: List[Message],
        persons: List[Person],
        sessions: List[ChatSession]
    ) -> EmbeddingResult:
        """Generate all embeddings for messages and build person profiles."""
        start_time = time.time()
        logger.info(f"Starting embedding generation for {len(messages)} messages, "
                   f"{len(persons)} persons, {len(sessions)} sessions")
        
        try:
            message_embeddings = self.process_message_embeddings(messages)
            logger.info(f"Generated {len(message_embeddings)} message embeddings")
            
            person_profiles = self.process_person_profiles(persons, message_embeddings)
            logger.info(f"Built {len(person_profiles)} person profiles")
            
            all_embeddings = [emb.vector for emb in message_embeddings]
            all_embeddings.extend([profile.aggregated_embedding for profile in person_profiles])
            quality_report = self._quality_validator.validate_embedding_quality(all_embeddings)
            
            processing_time = time.time() - start_time
            self._last_processing_time = processing_time
            
            logger.info(f"Embedding generation completed in {processing_time:.2f}s. "
                       f"Quality score: {quality_report.quality_score:.3f}")
            
            return EmbeddingResult(
                message_embeddings=message_embeddings,
                person_profiles=person_profiles,
                quality_report=quality_report,
                processing_time=processing_time
            )
            
        except Exception as e:
            logger.error(f"Failed to generate embeddings: {str(e)}")
            raise
    
    def process_message_embeddings(self, messages: List[Message]) -> List[MessageEmbedding]:
        """Process all messages into embeddings using batch processing."""
        if not messages:
            raise ValueError("Must provide at least one message")
        
        for msg in messages:
            if not isinstance(msg, Message):
                raise TypeError("Expected Message instance")
        
        logger.info(f"Processing {len(messages)} messages into embeddings")
        
        try:
            embeddings = self.message_embedder.embed_batch(messages)
            logger.info(f"Successfully embedded {len(embeddings)} messages")
            return embeddings
        except Exception as e:
            logger.error(f"Failed to process message embeddings: {str(e)}")
            raise
    
    def process_person_profiles(
        self,
        persons: List[Person],
        message_embeddings: List[MessageEmbedding]
    ) -> List:
        """Build person profiles from message embeddings."""
        logger.info(f"Building profiles for {len(persons)} persons from "
                   f"{len(message_embeddings)} message embeddings")
        
        profiles = []
        
        # Group embeddings by author
        embeddings_by_author: Dict[str, List[MessageEmbedding]] = {}
        for emb in message_embeddings:
            author_id = get_author_from_embedding(emb, message_embeddings)
            if author_id not in embeddings_by_author:
                embeddings_by_author[author_id] = []
            embeddings_by_author[author_id].append(emb)
        
        # Build profile for each person
        for person in persons:
            person_embeddings = embeddings_by_author.get(person.user_id, [])
            if person_embeddings:
                try:
                    profile_embeddings = convert_to_profile_embeddings(
                        person_embeddings, person.user_id
                    )
                    profile = self.profile_builder.build_profile(person, profile_embeddings)
                    profiles.append(profile)
                except Exception as e:
                    logger.warning(f"Failed to build profile for {person.name}: {str(e)}")
            else:
                logger.warning(f"No embeddings found for person {person.name}")
        
        logger.info(f"Successfully built {len(profiles)} person profiles")
        return profiles
