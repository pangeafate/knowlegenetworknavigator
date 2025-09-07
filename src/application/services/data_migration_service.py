"""
Data migration service for orchestrating end-to-end import process.

This service coordinates the complete data import pipeline from parsed
domain entities to Neo4j graph and Qdrant vector databases, providing
progress tracking, error handling, and performance monitoring.
"""
import logging
from dataclasses import dataclass
from typing import List, Optional, Callable, Dict, Any
from datetime import datetime
import time

from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession
from src.infrastructure.importers.data_transformer import DataTransformer
from src.infrastructure.importers.graph_importer import GraphImporter, GraphImportResult
from src.infrastructure.importers.vector_importer import VectorImporter, VectorImportResult
from src.infrastructure.importers.batch_processor import BatchProcessor, BatchProcessorConfig

logger = logging.getLogger(__name__)


@dataclass
class MigrationConfig:
    """Configuration for data migration process."""
    batch_size: int = 1000
    enable_graph_import: bool = True
    enable_vector_import: bool = True
    clear_existing_data: bool = False
    create_relationships: bool = True
    validate_data: bool = True


@dataclass
class MigrationResult:
    """Result of complete data migration process."""
    start_time: datetime
    end_time: Optional[datetime] = None
    total_messages: int = 0
    total_persons: int = 0
    total_threads: int = 0
    graph_result: Optional[GraphImportResult] = None
    vector_result: Optional[VectorImportResult] = None
    processing_time_seconds: float = 0.0
    errors: List[str] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []
    
    @property
    def success(self) -> bool:
        """Return True if migration completed successfully."""
        if self.errors:
            return False
        if self.graph_result and not self.graph_result.success:
            return False
        if self.vector_result and not self.vector_result.success:
            return False
        return True


class DataMigrationService:
    """
    Orchestrates complete data migration from parsed entities to databases.
    
    Coordinates data transformation, graph import, vector import, and
    relationship creation with comprehensive error handling and monitoring.
    """
    
    def __init__(
        self,
        graph_importer: GraphImporter,
        vector_importer: VectorImporter,
        config: Optional[MigrationConfig] = None
    ):
        """
        Initialize data migration service.
        
        Args:
            graph_importer: GraphImporter for Neo4j operations
            vector_importer: VectorImporter for Qdrant operations
            config: MigrationConfig with processing parameters
        """
        self.graph_importer = graph_importer
        self.vector_importer = vector_importer
        self.config = config or MigrationConfig()
        self.transformer = DataTransformer()
        
        # Initialize batch processor
        batch_config = BatchProcessorConfig(
            batch_size=self.config.batch_size,
            enable_progress=True
        )
        self.batch_processor = BatchProcessor(batch_config)
        
        logger.info("DataMigrationService initialized")

    def migrate_complete_dataset(
        self,
        messages: List[Message],
        persons: List[Person],
        chat_sessions: List[ChatSession],
        progress_callback: Optional[Callable[[str, int, int], None]] = None
    ) -> MigrationResult:
        """
        Migrate complete dataset to both Neo4j and Qdrant.
        
        Args:
            messages: List of domain Message entities
            persons: List of domain Person entities  
            chat_sessions: List of domain ChatSession entities
            progress_callback: Optional callback for progress updates (stage, current, total)
            
        Returns:
            MigrationResult with comprehensive import statistics
        """
        result = MigrationResult(start_time=datetime.now())
        result.total_messages = len(messages)
        result.total_persons = len(persons)
        result.total_threads = len(chat_sessions)
        
        logger.info(
            f"Starting migration: {len(messages)} messages, "
            f"{len(persons)} persons, {len(chat_sessions)} threads"
        )
        
        try:
            # Step 1: Prepare databases
            if self.config.clear_existing_data:
                self._clear_databases()
                
            self._ensure_database_setup()
            
            # Step 2: Transform and import persons
            if progress_callback:
                progress_callback("Importing persons", 0, result.total_persons)
                
            if self.config.enable_graph_import and persons:
                person_nodes = self.transformer.batch_persons_to_nodes(persons)
                person_graph_result = self.graph_importer.batch_import_persons(person_nodes)
                result.graph_result = person_graph_result
            
            if self.config.enable_vector_import and persons:
                person_vectors = self.transformer.batch_persons_to_vectors(persons)
                person_vector_result = self.vector_importer.batch_import_person_vectors(person_vectors)
                result.vector_result = person_vector_result
            
            # Step 3: Transform and import messages
            if progress_callback:
                progress_callback("Importing messages", 0, result.total_messages)
                
            if self.config.enable_graph_import and messages:
                message_nodes = self.transformer.batch_messages_to_nodes(messages)
                message_graph_result = self.graph_importer.batch_import_messages(message_nodes)
                
                # Combine with person results
                if result.graph_result:
                    result.graph_result.success_count += message_graph_result.success_count
                    result.graph_result.failure_count += message_graph_result.failure_count
                    result.graph_result.total_processed += message_graph_result.total_processed
                else:
                    result.graph_result = message_graph_result
            
            if self.config.enable_vector_import and messages:
                message_vectors = self.transformer.batch_messages_to_vectors(messages)
                message_vector_result = self.vector_importer.batch_import_message_vectors(message_vectors)
                
                # Combine with person results
                if result.vector_result:
                    result.vector_result.success_count += message_vector_result.success_count
                    result.vector_result.failure_count += message_vector_result.failure_count
                    result.vector_result.total_processed += message_vector_result.total_processed
                else:
                    result.vector_result = message_vector_result
            
            # Step 4: Create relationships
            if self.config.create_relationships and self.config.enable_graph_import:
                if progress_callback:
                    progress_callback("Creating relationships", 0, result.total_messages)
                    
                self._create_relationships(messages, chat_sessions)
            
            result.end_time = datetime.now()
            result.processing_time_seconds = (
                result.end_time - result.start_time
            ).total_seconds()
            
            logger.info(
                f"Migration completed in {result.processing_time_seconds:.2f}s: "
                f"Success={result.success}"
            )
            
        except Exception as e:
            error_msg = f"Migration failed: {e}"
            logger.error(error_msg)
            result.errors.append(error_msg)
            result.end_time = datetime.now()
        
        return result

    def validate_migration(self, result: MigrationResult) -> Dict[str, Any]:
        """
        Validate migration results and provide detailed statistics.
        
        Args:
            result: MigrationResult to validate
            
        Returns:
            Dictionary with validation statistics
        """
        validation = {
            "overall_success": result.success,
            "processing_time": result.processing_time_seconds,
            "throughput_items_per_second": 0,
            "graph_import": {},
            "vector_import": {},
            "errors": result.errors
        }
        
        total_items = result.total_messages + result.total_persons + result.total_threads
        if result.processing_time_seconds > 0:
            validation["throughput_items_per_second"] = total_items / result.processing_time_seconds
        
        if result.graph_result:
            validation["graph_import"] = {
                "success_count": result.graph_result.success_count,
                "failure_count": result.graph_result.failure_count,
                "success_rate": (result.graph_result.success_count / result.graph_result.total_processed * 100) 
                               if result.graph_result.total_processed > 0 else 0
            }
        
        if result.vector_result:
            validation["vector_import"] = {
                "success_count": result.vector_result.success_count,
                "failure_count": result.vector_result.failure_count,
                "success_rate": (result.vector_result.success_count / result.vector_result.total_processed * 100)
                               if result.vector_result.total_processed > 0 else 0
            }
        
        return validation

    def _clear_databases(self) -> None:
        """Clear existing data from databases if configured."""
        logger.info("Clearing existing database data")
        
        if self.config.enable_vector_import:
            self.vector_importer.clear_all_collections()
            
        # Note: Graph clearing would require additional Neo4j operations
        # Implementation depends on specific requirements

    def _ensure_database_setup(self) -> None:
        """Ensure databases are properly configured."""
        if self.config.enable_vector_import:
            self.vector_importer.ensure_collections_exist()

    def _create_relationships(self, messages: List[Message], chat_sessions: List[ChatSession]) -> None:
        """Create relationships between imported entities."""
        logger.info("Creating entity relationships")
        
        relationships = []
        
        # SENT relationships (Person -> Message)
        for message in messages:
            relationships.append((message.author, message.id, "SENT"))
        
        # REPLIED_TO relationships (Message -> Message)
        for message in messages:
            if message.reply_to_id:
                relationships.append((message.id, message.reply_to_id, "REPLIED_TO"))
        
        # BELONGS_TO relationships (Message -> Thread)
        for message in messages:
            if message.thread_id:
                relationships.append((message.id, message.thread_id, "BELONGS_TO"))
        
        if relationships:
            self.graph_importer.batch_create_relationships(relationships)