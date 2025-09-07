"""
Qdrant collection manager for Knowledge Network Navigator.

This module provides collection management functionality for Qdrant vector database,
including schema definition, collection creation, and validation.
"""
from dataclasses import dataclass, asdict
from typing import Dict, List, Any, Optional
import logging
from qdrant_client.models import Distance, VectorParams, CollectionInfo
from qdrant_client import QdrantClient as QdrantPythonClient

from src.infrastructure.databases.qdrant.qdrant_client import QdrantOperationError

logger = logging.getLogger(__name__)


@dataclass
class CollectionSchema:
    """
    Schema definition for a Qdrant collection.
    
    Defines the structure and configuration for vector collections
    in the Knowledge Network Navigator.
    """
    name: str
    vector_size: int
    distance: str
    payload_schema: Dict[str, str]
    
    def __post_init__(self):
        """Validate schema parameters after initialization."""
        if not self.name or not self.name.strip():
            raise ValueError("Collection name cannot be empty")
            
        if self.vector_size <= 0:
            raise ValueError("Vector size must be positive")
            
        valid_distances = ["Cosine", "Euclidean", "Dot", "Manhattan"]
        if self.distance not in valid_distances:
            raise ValueError(f"Distance must be one of: {valid_distances}")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert schema to dictionary representation."""
        return asdict(self)
    
    def get_distance_metric(self) -> Distance:
        """Convert string distance to Qdrant Distance enum."""
        distance_map = {
            "Cosine": Distance.COSINE,
            "Euclidean": Distance.EUCLID,
            "Dot": Distance.DOT,
            "Manhattan": Distance.MANHATTAN
        }
        return distance_map[self.distance]


class CollectionManager:
    """
    Manages Qdrant collections for the Knowledge Network Navigator.
    
    Provides functionality to create, manage, and validate collections
    according to the system's schema requirements.
    """
    
    def __init__(self, client: QdrantPythonClient):
        """
        Initialize collection manager with Qdrant client.
        
        Args:
            client: Connected QdrantPythonClient instance
        """
        self.client = client
    
    def get_default_schemas(self) -> Dict[str, CollectionSchema]:
        """
        Get default collection schemas for the Knowledge Network Navigator.
        
        Returns:
            Dictionary mapping collection names to their schemas
        """
        schemas = {
            "messages": CollectionSchema(
                name="messages",
                vector_size=768,
                distance="Cosine",
                payload_schema={
                    "message_id": "string",
                    "author": "string",
                    "timestamp": "integer",
                    "thread_id": "string",
                    "content_preview": "string"
                }
            ),
            "persons": CollectionSchema(
                name="persons",
                vector_size=768,
                distance="Cosine",
                payload_schema={
                    "person_id": "string",
                    "name": "string",
                    "message_count": "integer",
                    "expertise_areas": "string[]"
                }
            ),
            "threads": CollectionSchema(
                name="threads",
                vector_size=768,
                distance="Cosine",
                payload_schema={
                    "thread_id": "string",
                    "participants": "string[]",
                    "message_count": "integer",
                    "topic_summary": "string"
                }
            )
        }
        return schemas
    
    def collection_exists(self, collection_name: str) -> bool:
        """
        Check if a collection exists in Qdrant.
        
        Args:
            collection_name: Name of the collection to check
            
        Returns:
            True if collection exists, False otherwise
        """
        try:
            self.client.get_collection(collection_name)
            return True
        except Exception as e:
            logger.debug(f"Collection {collection_name} does not exist: {e}")
            return False
    
    def create_collection(self, schema: CollectionSchema) -> bool:
        """
        Create a new collection based on the provided schema.
        
        Args:
            schema: CollectionSchema defining the collection structure
            
        Returns:
            True if collection was created successfully
            
        Raises:
            QdrantOperationError: If collection creation fails
        """
        try:
            vector_params = VectorParams(
                size=schema.vector_size,
                distance=schema.get_distance_metric()
            )
            
            result = self.client.create_collection(
                collection_name=schema.name,
                vectors_config=vector_params
            )
            
            logger.info(f"Created collection '{schema.name}' successfully")
            return True
            
        except Exception as e:
            error_msg = f"Failed to create collection '{schema.name}': {e}"
            logger.error(error_msg)
            raise QdrantOperationError(error_msg, operation="create_collection")
    
    def delete_collection(self, collection_name: str) -> bool:
        """
        Delete a collection from Qdrant.
        
        Args:
            collection_name: Name of the collection to delete
            
        Returns:
            True if collection was deleted successfully
            
        Raises:
            QdrantOperationError: If collection deletion fails
        """
        try:
            result = self.client.delete_collection(collection_name)
            logger.info(f"Deleted collection '{collection_name}' successfully")
            return True
            
        except Exception as e:
            error_msg = f"Failed to delete collection '{collection_name}': {e}"
            logger.error(error_msg)
            raise QdrantOperationError(error_msg, operation="delete_collection")
    
    def get_collection_info(self, collection_name: str) -> Optional[CollectionInfo]:
        """
        Get information about a specific collection.
        
        Args:
            collection_name: Name of the collection
            
        Returns:
            CollectionInfo object if collection exists, None otherwise
        """
        try:
            return self.client.get_collection(collection_name)
        except Exception as e:
            logger.debug(f"Could not get info for collection {collection_name}: {e}")
            return None
    
    def list_collections(self) -> List[Any]:
        """
        List all collections in Qdrant.
        
        Returns:
            List of collection information objects
        """
        try:
            response = self.client.get_collections()
            return response.collections
        except Exception as e:
            logger.error(f"Failed to list collections: {e}")
            return []
    
    def setup_all_collections(self) -> bool:
        """
        Set up all default collections for the Knowledge Network Navigator.
        
        Creates collections that don't already exist according to default schemas.
        
        Returns:
            True if all collections are set up successfully
            
        Raises:
            QdrantOperationError: If any collection setup fails
        """
        schemas = self.get_default_schemas()
        errors = []
        
        for collection_name, schema in schemas.items():
            try:
                if not self.collection_exists(collection_name):
                    self.create_collection(schema)
                    logger.info(f"Set up collection: {collection_name}")
                else:
                    logger.info(f"Collection {collection_name} already exists, skipping")
                    
            except Exception as e:
                error_msg = f"Failed to set up collection {collection_name}: {e}"
                errors.append(error_msg)
                logger.error(error_msg)
        
        if errors:
            raise QdrantOperationError(
                f"Failed to set up some collections: {'; '.join(errors)}",
                operation="setup_all_collections"
            )
        
        logger.info("All collections set up successfully")
        return True
    
    def validate_collection_schema(self, schema: CollectionSchema) -> bool:
        """
        Validate a collection schema.
        
        Args:
            schema: CollectionSchema to validate
            
        Returns:
            True if schema is valid
            
        Raises:
            ValueError: If schema is invalid
        """
        if not schema.name or not schema.name.strip():
            raise ValueError("Collection name cannot be empty")
            
        if schema.vector_size <= 0:
            raise ValueError("Vector size must be positive")
            
        valid_distances = ["Cosine", "Euclidean", "Dot", "Manhattan"]
        if schema.distance not in valid_distances:
            raise ValueError(f"Distance must be one of: {valid_distances}")
            
        # Additional validation can be added here
        return True