"""
Vector importer for importing vectors to Qdrant database.

This module provides functionality to import vector representations
into Qdrant using the existing infrastructure integration layer with
batch processing and collection management.
"""
import logging
from dataclasses import dataclass
from typing import List, Optional, Callable, Dict, Any

from src.infrastructure.databases.qdrant.vector_models import MessageVector, PersonVector, VectorRecord
from src.infrastructure.databases.qdrant.vector_repository import VectorRepository

logger = logging.getLogger(__name__)


@dataclass
class VectorImportResult:
    """
    Result object for vector import operations.
    
    Tracks success and failure counts, provides overall success status.
    """
    success_count: int = 0
    failure_count: int = 0
    total_processed: int = 0
    
    @property
    def success(self) -> bool:
        """Return True if all imports were successful."""
        return self.failure_count == 0 and self.total_processed > 0 or self.total_processed == 0


class VectorImporter:
    """
    Imports vectors to Qdrant vector database.
    
    Provides efficient batch import functionality with error handling,
    progress tracking, and collection management using the existing
    infrastructure layer.
    """
    
    def __init__(
        self,
        repository: VectorRepository,
        batch_size: int = 1000
    ):
        """
        Initialize vector importer.
        
        Args:
            repository: VectorRepository instance for Qdrant operations
            batch_size: Number of vectors to process per batch
        """
        self.repository = repository
        self.batch_size = batch_size
        logger.info(f"VectorImporter initialized with batch_size={batch_size}")

    def import_message_vector(self, message_vector: MessageVector) -> bool:
        """
        Import a single message vector.
        
        Args:
            message_vector: MessageVector to import
            
        Returns:
            True if import successful, False otherwise
            
        Raises:
            ValueError: If vector dimensions are invalid
        """
        if len(message_vector.vector_embedding) != 768:
            raise ValueError("Vector must be 768-dimensional for LaBSE embeddings")
            
        try:
            # Convert to VectorRecord and import
            vector_record = message_vector.to_vector_record()
            result = self.repository.insert_message_vector(vector_record)
            return result is not None
        except Exception as e:
            logger.error(f"Failed to import message vector {message_vector.message_id}: {e}")
            return False

    def import_person_vector(self, person_vector: PersonVector) -> bool:
        """
        Import a single person vector.
        
        Args:
            person_vector: PersonVector to import
            
        Returns:
            True if import successful, False otherwise
            
        Raises:
            ValueError: If vector dimensions are invalid
        """
        if len(person_vector.vector_embedding) != 768:
            raise ValueError("Vector must be 768-dimensional for LaBSE embeddings")
            
        try:
            # Convert to VectorRecord and import
            vector_record = person_vector.to_vector_record()
            result = self.repository.insert_person_vector(vector_record)
            return result is not None
        except Exception as e:
            logger.error(f"Failed to import person vector {person_vector.person_id}: {e}")
            return False

    def batch_import_message_vectors(
        self,
        message_vectors: List[MessageVector],
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> VectorImportResult:
        """
        Import multiple message vectors in batches.
        
        Args:
            message_vectors: List of MessageVector objects to import
            progress_callback: Optional callback function for progress updates
            
        Returns:
            VectorImportResult with success/failure counts
        """
        result = VectorImportResult(total_processed=len(message_vectors))
        
        if not message_vectors:
            return result
            
        if progress_callback:
            progress_callback(0, len(message_vectors))
        
        try:
            # Use batch insert from repository
            success_count = self.repository.batch_insert_message_vectors(message_vectors)
            result.success_count = success_count
            result.failure_count = len(message_vectors) - success_count
            
        except (ConnectionError, Exception) as e:
            logger.error(f"Batch message vector import failed: {e}")
            result.failure_count = len(message_vectors)
                
        if progress_callback:
            progress_callback(len(message_vectors), len(message_vectors))
            
        logger.info(f"Batch message vector import completed: {result.success_count}/{result.total_processed} successful")
        return result

    def batch_import_person_vectors(
        self,
        person_vectors: List[PersonVector],
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> VectorImportResult:
        """
        Import multiple person vectors in batches.
        
        Args:
            person_vectors: List of PersonVector objects to import
            progress_callback: Optional callback function for progress updates
            
        Returns:
            VectorImportResult with success/failure counts
        """
        result = VectorImportResult(total_processed=len(person_vectors))
        
        if not person_vectors:
            return result
            
        if progress_callback:
            progress_callback(0, len(person_vectors))
        
        try:
            # Use batch insert from repository
            success_count = self.repository.batch_insert_person_vectors(person_vectors)
            result.success_count = success_count
            result.failure_count = len(person_vectors) - success_count
            
        except (ConnectionError, Exception) as e:
            logger.error(f"Batch person vector import failed: {e}")
            result.failure_count = len(person_vectors)
                
        if progress_callback:
            progress_callback(len(person_vectors), len(person_vectors))
            
        logger.info(f"Batch person vector import completed: {result.success_count}/{result.total_processed} successful")
        return result

    def ensure_collections_exist(self) -> bool:
        """
        Ensure that required collections exist in Qdrant.
        
        Creates messages and persons collections if they don't exist.
        
        Returns:
            True if all collections exist or were created successfully
        """
        try:
            collections_needed = ["messages", "persons"]
            
            for collection_name in collections_needed:
                if not self.repository.collection_exists(collection_name):
                    logger.info(f"Creating collection: {collection_name}")
                    if not self.repository.create_collection(collection_name):
                        return False
                        
            return True
            
        except Exception as e:
            logger.error(f"Failed to ensure collections exist: {e}")
            return False

    def clear_all_collections(self) -> bool:
        """
        Clear all vector collections.
        
        Returns:
            True if all collections were cleared successfully
        """
        try:
            collections = ["messages", "persons"]
            
            for collection_name in collections:
                if self.repository.collection_exists(collection_name):
                    if not self.repository.clear_collection(collection_name):
                        return False
                        
            return True
            
        except Exception as e:
            logger.error(f"Failed to clear collections: {e}")
            return False

    def search_similar_messages(
        self, 
        query_vector: List[float], 
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Search for similar messages using vector similarity.
        
        Args:
            query_vector: Query vector for similarity search
            limit: Maximum number of results to return
            
        Returns:
            List of search results with id, score, and payload
        """
        try:
            return self.repository.search_messages(query_vector, limit=limit)
        except Exception as e:
            logger.error(f"Message search failed: {e}")
            return []

    def search_similar_persons(
        self,
        query_vector: List[float],
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Search for similar persons using vector similarity.
        
        Args:
            query_vector: Query vector for similarity search
            limit: Maximum number of results to return
            
        Returns:
            List of search results with id, score, and payload
        """
        try:
            return self.repository.search_persons(query_vector, limit=limit)
        except Exception as e:
            logger.error(f"Person search failed: {e}")
            return []