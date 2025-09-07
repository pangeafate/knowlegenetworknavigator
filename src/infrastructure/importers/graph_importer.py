"""
Graph importer for importing Neo4j nodes and relationships.

This module provides functionality to import transformed domain entities
into Neo4j using the existing infrastructure integration layer with
batch processing and performance optimization.
"""
import logging
from dataclasses import dataclass
from typing import List, Optional, Callable, Tuple

from src.infrastructure.databases.neo4j.node_models import PersonNode, MessageNode, ThreadNode
from src.infrastructure.databases.neo4j.core_repository import CoreRepository

logger = logging.getLogger(__name__)


@dataclass
class GraphImportResult:
    """
    Result object for graph import operations.
    
    Tracks success and failure counts, provides overall success status.
    """
    success_count: int = 0
    failure_count: int = 0
    total_processed: int = 0
    
    @property
    def success(self) -> bool:
        """Return True if all imports were successful."""
        return self.failure_count == 0 and self.total_processed > 0 or self.total_processed == 0


class GraphImporter:
    """
    Imports graph nodes and relationships to Neo4j database.
    
    Provides efficient batch import functionality with error handling,
    progress tracking, and performance optimization using the existing
    infrastructure layer.
    """
    
    def __init__(
        self, 
        repository: CoreRepository,
        batch_size: int = 1000,
        enable_rollback: bool = False
    ):
        """
        Initialize graph importer.
        
        Args:
            repository: CoreRepository instance for Neo4j operations
            batch_size: Number of items to process per batch
            enable_rollback: Whether to enable rollback on batch failures
        """
        self.repository = repository
        self.batch_size = batch_size
        self.enable_rollback = enable_rollback
        logger.info(f"GraphImporter initialized with batch_size={batch_size}")

    def import_person_node(self, person: PersonNode) -> bool:
        """
        Import a single person node.
        
        Args:
            person: PersonNode to import
            
        Returns:
            True if import successful, False otherwise
            
        Raises:
            ValueError: If person is None
        """
        if person is None:
            raise ValueError("Person node cannot be None")
            
        try:
            result = self.repository.create_person(person)
            return result is not None
        except Exception as e:
            logger.error(f"Failed to import person {person.id}: {e}")
            return False

    def import_message_node(self, message: MessageNode) -> bool:
        """
        Import a single message node.
        
        Args:
            message: MessageNode to import
            
        Returns:
            True if import successful, False otherwise
        """
        if message is None:
            raise ValueError("Message node cannot be None")
            
        try:
            result = self.repository.create_message(message)
            return result is not None
        except Exception as e:
            logger.error(f"Failed to import message {message.id}: {e}")
            return False

    def import_thread_node(self, thread: ThreadNode) -> bool:
        """
        Import a single thread node.
        
        Args:
            thread: ThreadNode to import
            
        Returns:
            True if import successful, False otherwise
        """
        if thread is None:
            raise ValueError("Thread node cannot be None")
            
        try:
            result = self.repository.create_thread(thread)
            return result is not None
        except Exception as e:
            logger.error(f"Failed to import thread {thread.id}: {e}")
            return False

    def batch_import_persons(
        self, 
        persons: List[PersonNode], 
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> GraphImportResult:
        """
        Import multiple person nodes in batches.
        
        Args:
            persons: List of PersonNode objects to import
            progress_callback: Optional callback function for progress updates
            
        Returns:
            GraphImportResult with success/failure counts
        """
        result = GraphImportResult(total_processed=len(persons))
        
        if not persons:
            return result
            
        if progress_callback:
            progress_callback(0, len(persons))
        
        for i, person in enumerate(persons):
            if self.import_person_node(person):
                result.success_count += 1
            else:
                result.failure_count += 1
                
            # Progress callback every batch_size items or at the end
            if progress_callback and (i + 1) % self.batch_size == 0:
                progress_callback(i + 1, len(persons))
                
        if progress_callback:
            progress_callback(len(persons), len(persons))
            
        logger.info(f"Batch person import completed: {result.success_count}/{result.total_processed} successful")
        return result

    def batch_import_messages(
        self, 
        messages: List[MessageNode],
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> GraphImportResult:
        """
        Import multiple message nodes in batches.
        
        Args:
            messages: List of MessageNode objects to import
            progress_callback: Optional callback function for progress updates
            
        Returns:
            GraphImportResult with success/failure counts
        """
        result = GraphImportResult(total_processed=len(messages))
        
        if not messages:
            return result
            
        if progress_callback:
            progress_callback(0, len(messages))
        
        for i, message in enumerate(messages):
            if self.import_message_node(message):
                result.success_count += 1
            else:
                result.failure_count += 1
                
            if progress_callback and (i + 1) % self.batch_size == 0:
                progress_callback(i + 1, len(messages))
                
        if progress_callback:
            progress_callback(len(messages), len(messages))
            
        logger.info(f"Batch message import completed: {result.success_count}/{result.total_processed} successful")
        return result

    def create_sent_relationship(self, person_id: str, message_id: str) -> bool:
        """
        Create SENT relationship between person and message.
        
        Args:
            person_id: Person node ID
            message_id: Message node ID
            
        Returns:
            True if relationship created successfully
        """
        try:
            self.repository.create_relationship(
                "Person", person_id, "SENT", "Message", message_id
            )
            return True
        except Exception as e:
            logger.error(f"Failed to create SENT relationship {person_id}->{message_id}: {e}")
            return False

    def create_reply_to_relationship(self, reply_message_id: str, original_message_id: str) -> bool:
        """
        Create REPLIED_TO relationship between messages.
        
        Args:
            reply_message_id: Replying message ID
            original_message_id: Original message ID
            
        Returns:
            True if relationship created successfully
        """
        try:
            self.repository.create_relationship(
                "Message", reply_message_id, "REPLIED_TO", "Message", original_message_id
            )
            return True
        except Exception as e:
            logger.error(f"Failed to create REPLIED_TO relationship {reply_message_id}->{original_message_id}: {e}")
            return False

    def create_belongs_to_relationship(self, message_id: str, thread_id: str) -> bool:
        """
        Create BELONGS_TO relationship between message and thread.
        
        Args:
            message_id: Message node ID
            thread_id: Thread node ID
            
        Returns:
            True if relationship created successfully
        """
        try:
            self.repository.create_relationship(
                "Message", message_id, "BELONGS_TO", "Thread", thread_id
            )
            return True
        except Exception as e:
            logger.error(f"Failed to create BELONGS_TO relationship {message_id}->{thread_id}: {e}")
            return False

    def batch_create_relationships(
        self,
        relationships: List[Tuple[str, str, str]],
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> GraphImportResult:
        """
        Create multiple relationships in batch.
        
        Args:
            relationships: List of (from_id, to_id, relationship_type) tuples
            progress_callback: Optional callback for progress updates
            
        Returns:
            GraphImportResult with success/failure counts
        """
        result = GraphImportResult(total_processed=len(relationships))
        
        if not relationships:
            return result
            
        if progress_callback:
            progress_callback(0, len(relationships))
        
        for i, (from_id, to_id, rel_type) in enumerate(relationships):
            try:
                if rel_type == "SENT":
                    success = self.create_sent_relationship(from_id, to_id)
                elif rel_type == "REPLIED_TO":
                    success = self.create_reply_to_relationship(from_id, to_id)
                else:
                    # Generic relationship creation
                    self.repository.create_relationship(
                        "Node", from_id, rel_type, "Node", to_id
                    )
                    success = True
                    
                if success:
                    result.success_count += 1
                else:
                    result.failure_count += 1
                    
            except Exception as e:
                logger.error(f"Failed to create relationship {from_id}-[{rel_type}]->{to_id}: {e}")
                result.failure_count += 1
                
            if progress_callback and (i + 1) % self.batch_size == 0:
                progress_callback(i + 1, len(relationships))
                
        if progress_callback:
            progress_callback(len(relationships), len(relationships))
            
        logger.info(f"Batch relationship creation completed: {result.success_count}/{result.total_processed} successful")
        return result