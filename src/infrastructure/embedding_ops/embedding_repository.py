"""
Embedding repository I/O component.

Handles vector storage operations and external integration logic.
Pure I/O operations with no business logic or display formatting.
"""
import logging
from dataclasses import dataclass
from typing import List, Optional, Dict, Any

logger = logging.getLogger(__name__)


@dataclass
class EmbeddingStorageResult:
    """Result of embedding storage operations."""
    success: bool
    embeddings_stored: int
    total_failed: int
    errors: List[str]
    storage_time: Optional[float] = None


@dataclass
class ProfileStorageResult:
    """Result of profile storage operations."""
    success: bool
    profiles_stored: int
    total_failed: int
    errors: List[str]
    storage_time: Optional[float] = None


class EmbeddingRepository:
    """
    I/O component for embedding repository operations.
    
    Handles vector storage, collection management, and external integrations
    without any business logic or display formatting.
    """
    
    def __init__(
        self,
        message_embedder,
        profile_builder,
        vector_repository,
        collection_manager
    ):
        """Initialize repository with external dependencies."""
        self.message_embedder = message_embedder
        self.profile_builder = profile_builder
        self.vector_repository = vector_repository
        self.collection_manager = collection_manager
    
    def store_message_embeddings(self, embeddings: List) -> EmbeddingStorageResult:
        """
        Store message embeddings in vector repository.
        
        Args:
            embeddings: List of embedding objects to store
            
        Returns:
            EmbeddingStorageResult with storage outcome
        """
        try:
            # Validate embedding dimensions consistency
            if not self._validate_embedding_dimensions(embeddings):
                return EmbeddingStorageResult(
                    success=False,
                    embeddings_stored=0,
                    total_failed=len(embeddings),
                    errors=["Embedding dimension mismatch detected"]
                )
            
            # Store embeddings using vector repository
            storage_result = self.vector_repository.batch_store_embeddings(
                embeddings, collection="messages"
            )
            
            return EmbeddingStorageResult(
                success=storage_result.success,
                embeddings_stored=storage_result.stored_count,
                total_failed=storage_result.failed_count,
                errors=storage_result.errors
            )
            
        except Exception as e:
            logger.error(f"Failed to store embeddings: {str(e)}")
            return EmbeddingStorageResult(
                success=False,
                embeddings_stored=0,
                total_failed=len(embeddings),
                errors=[f"Storage operation failed: {str(e)}"]
            )
    
    def generate_and_store_message_embeddings(self, messages: List) -> EmbeddingStorageResult:
        """
        Generate and store message embeddings in one operation.
        
        Args:
            messages: List of message objects to embed and store
            
        Returns:
            EmbeddingStorageResult with generation and storage outcome
        """
        try:
            # Generate embeddings
            embeddings = self.message_embedder.embed_batch(messages)
            logger.info(f"Generated {len(embeddings)} embeddings")
            
            # Store embeddings
            return self.store_message_embeddings(embeddings)
            
        except Exception as e:
            logger.error(f"Failed to generate embeddings: {str(e)}")
            return EmbeddingStorageResult(
                success=False,
                embeddings_stored=0,
                total_failed=len(messages),
                errors=[f"Generation failed: {str(e)}"]
            )
    
    def build_and_store_person_profiles(
        self, 
        persons: List, 
        embeddings: List
    ) -> ProfileStorageResult:
        """
        Build and store person profiles from embeddings.
        
        Args:
            persons: List of person objects
            embeddings: List of embeddings to build profiles from
            
        Returns:
            ProfileStorageResult with building and storage outcome
        """
        try:
            # Build profiles
            profiles = self.profile_builder.build_profiles(persons, embeddings)
            logger.info(f"Built {len(profiles)} profiles")
            
            # Store profiles
            storage_result = self.vector_repository.batch_store_profiles(
                profiles, collection="persons"
            )
            
            return ProfileStorageResult(
                success=storage_result.success,
                profiles_stored=storage_result.stored_count,
                total_failed=storage_result.failed_count,
                errors=storage_result.errors
            )
            
        except Exception as e:
            logger.error(f"Failed to build profiles: {str(e)}")
            return ProfileStorageResult(
                success=False,
                profiles_stored=0,
                total_failed=len(persons),
                errors=[f"Profile building failed: {str(e)}"]
            )
    
    def ensure_collections_exist(self) -> bool:
        """
        Ensure required vector collections exist.
        
        Returns:
            True if all collections exist or were created successfully
        """
        try:
            collections = ["messages", "persons"]
            
            for collection in collections:
                if not self.collection_manager.collection_exists(collection):
                    success = self.collection_manager.create_collection(collection)
                    if not success:
                        logger.error(f"Failed to create collection: {collection}")
                        return False
                        
            return True
            
        except Exception as e:
            logger.error(f"Failed to ensure collections exist: {str(e)}")
            return False
    
    def retrieve_message_embeddings(self, message_ids: List[str]) -> List:
        """
        Retrieve stored message embeddings by IDs.
        
        Args:
            message_ids: List of message IDs to retrieve
            
        Returns:
            List of embedding objects
        """
        return self.vector_repository.retrieve_embeddings(
            message_ids, collection="messages"
        )
    
    def clear_all_embeddings(self) -> bool:
        """
        Clear all embedding collections.
        
        Returns:
            True if clearing was successful
        """
        try:
            collections = ["messages", "persons"]
            
            for collection in collections:
                success = self.collection_manager.clear_collection(collection)
                if not success:
                    logger.error(f"Failed to clear collection: {collection}")
                    return False
                    
            return True
            
        except Exception as e:
            logger.error(f"Failed to clear collections: {str(e)}")
            return False
    
    def _validate_embedding_dimensions(self, embeddings: List) -> bool:
        """
        Validate that all embeddings have consistent dimensions.
        
        Args:
            embeddings: List of embeddings to validate
            
        Returns:
            True if all embeddings have consistent dimensions
        """
        if not embeddings:
            return True
        
        # Check if embeddings have vector attribute
        for embedding in embeddings:
            if not hasattr(embedding, 'vector'):
                return False
                
        first_dim = len(embeddings[0].vector)
        
        for embedding in embeddings:
            if len(embedding.vector) != first_dim:
                return False
                
        return True