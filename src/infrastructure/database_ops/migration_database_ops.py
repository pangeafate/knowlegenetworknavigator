"""
Migration database operations I/O component.

Handles database clearing, import operations, and persistence logic.
Pure I/O operations with no domain logic or display utilities.
"""
from dataclasses import dataclass
from typing import List, Optional, Tuple, Any
import logging

logger = logging.getLogger(__name__)


@dataclass
class DatabaseClearResult:
    """Result of database clearing operations."""
    success: bool
    databases_cleared: int = 0
    cleared_databases: List[str] = None
    errors: List[str] = None
    
    def __post_init__(self):
        if self.cleared_databases is None:
            self.cleared_databases = []
        if self.errors is None:
            self.errors = []


@dataclass
class DatabaseImportResult:
    """Result of database import operations."""
    success: bool
    total_imported: int = 0
    total_failed: int = 0
    graph_imported: int = 0
    vector_imported: int = 0
    errors: List[str] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []


@dataclass
class DatabaseHealthResult:
    """Result of database health checks."""
    graph_healthy: bool
    vector_healthy: bool
    overall_healthy: bool
    details: Optional[str] = None


@dataclass
class RelationshipResult:
    """Result of relationship creation operations."""
    success: bool
    relationships_created: int = 0
    errors: List[str] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []


class MigrationDatabaseOps:
    """
    I/O component for migration database operations.
    
    Handles database clearing, import operations, and persistence
    without business logic or display formatting.
    """
    
    def __init__(self, graph_importer, vector_importer):
        """
        Initialize database operations component.
        
        Args:
            graph_importer: Graph database importer instance
            vector_importer: Vector database importer instance
        """
        self.graph_importer = graph_importer
        self.vector_importer = vector_importer
        logger.info("MigrationDatabaseOps initialized")
    
    def clear_all_databases(self) -> DatabaseClearResult:
        """
        Clear all databases safely.
        
        Returns:
            DatabaseClearResult with clearing outcome
        """
        result = DatabaseClearResult(success=True)
        
        # Clear vector database
        try:
            self.vector_importer.clear_all_collections()
            result.cleared_databases.append("vector")
            result.databases_cleared += 1
            logger.info("Vector database cleared successfully")
        except Exception as e:
            error_msg = f"Failed to clear vector database: {e}"
            result.errors.append(error_msg)
            result.success = False
            logger.error(error_msg)
        
        # Clear graph database
        try:
            self.graph_importer.clear_all_nodes()
            result.cleared_databases.append("graph")
            result.databases_cleared += 1
            logger.info("Graph database cleared successfully")
        except Exception as e:
            error_msg = f"Failed to clear graph database: {e}"
            result.errors.append(error_msg)
            result.success = False
            logger.error(error_msg)
        
        return result
    
    def import_data_batch(
        self,
        persons: List[Any],
        messages: List[Any],
        threads: List[Any]
    ) -> DatabaseImportResult:
        """
        Import batch data to both databases.
        
        Args:
            persons: List of person entities to import
            messages: List of message entities to import
            threads: List of thread entities to import
            
        Returns:
            DatabaseImportResult with import statistics
        """
        result = DatabaseImportResult(success=True)
        
        try:
            # Import persons to graph
            if persons:
                person_graph_result = self.graph_importer.batch_import_persons(persons)
                result.graph_imported += person_graph_result.success_count
                result.total_imported += person_graph_result.success_count
                result.total_failed += person_graph_result.failure_count
                
                if person_graph_result.failure_count > 0:
                    result.success = False
            
            # Import persons to vector
            if persons:
                person_vector_result = self.vector_importer.batch_import_person_vectors(persons)
                result.vector_imported += person_vector_result.success_count
                result.total_imported += person_vector_result.success_count
                result.total_failed += person_vector_result.failure_count
                
                if person_vector_result.failure_count > 0:
                    result.success = False
            
            # Import messages to graph
            if messages:
                message_graph_result = self.graph_importer.batch_import_messages(messages)
                result.graph_imported += message_graph_result.success_count
                result.total_imported += message_graph_result.success_count
                result.total_failed += message_graph_result.failure_count
                
                if message_graph_result.failure_count > 0:
                    result.success = False
            
            # Import messages to vector
            if messages:
                message_vector_result = self.vector_importer.batch_import_message_vectors(messages)
                result.vector_imported += message_vector_result.success_count
                result.total_imported += message_vector_result.success_count
                result.total_failed += message_vector_result.failure_count
                
                if message_vector_result.failure_count > 0:
                    result.success = False
            
            logger.info(f"Batch import completed: {result.total_imported} imported, {result.total_failed} failed")
            
        except Exception as e:
            error_msg = f"Critical error during batch import: {e}"
            result.errors.append(error_msg)
            result.success = False
            logger.error(error_msg)
        
        return result
    
    def ensure_database_setup(self) -> bool:
        """
        Ensure databases are properly configured.
        
        Returns:
            True if setup successful
        """
        try:
            vector_setup = self.vector_importer.ensure_collections_exist()
            graph_setup = self.graph_importer.ensure_constraints_exist()
            
            return vector_setup and graph_setup
        except Exception as e:
            logger.error(f"Database setup failed: {e}")
            return False
    
    def create_relationships_batch(self, relationships: List[Tuple[str, str, str]]) -> RelationshipResult:
        """
        Create relationships in batch.
        
        Args:
            relationships: List of (source_id, target_id, relationship_type) tuples
            
        Returns:
            RelationshipResult with creation statistics
        """
        result = RelationshipResult(success=True)
        
        try:
            relationship_result = self.graph_importer.batch_create_relationships(relationships)
            result.relationships_created = relationship_result.success_count
            
            if relationship_result.failure_count > 0:
                result.success = False
                result.errors.append(f"Failed to create {relationship_result.failure_count} relationships")
            
            logger.info(f"Created {result.relationships_created} relationships")
            
        except Exception as e:
            error_msg = f"Failed to create relationships: {e}"
            result.errors.append(error_msg)
            result.success = False
            logger.error(error_msg)
        
        return result
    
    def validate_database_health(self) -> DatabaseHealthResult:
        """
        Validate database health before operations.
        
        Returns:
            DatabaseHealthResult with health status
        """
        try:
            graph_healthy = self.graph_importer.health_check()
            vector_healthy = self.vector_importer.health_check()
            overall_healthy = graph_healthy and vector_healthy
            
            return DatabaseHealthResult(
                graph_healthy=graph_healthy,
                vector_healthy=vector_healthy,
                overall_healthy=overall_healthy
            )
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return DatabaseHealthResult(
                graph_healthy=False,
                vector_healthy=False,
                overall_healthy=False,
                details=str(e)
            )
    
    def import_data_batch_with_rollback(
        self,
        persons: List[Any],
        messages: List[Any],
        threads: List[Any]
    ) -> DatabaseImportResult:
        """
        Import batch data with rollback capability.
        
        Args:
            persons: List of person entities to import
            messages: List of message entities to import
            threads: List of thread entities to import
            
        Returns:
            DatabaseImportResult with rollback information
        """
        result = DatabaseImportResult(success=True)
        
        try:
            # Start transactions
            self.graph_importer.begin_transaction()
            self.vector_importer.begin_transaction()
            
            # Perform imports
            import_result = self.import_data_batch(persons, messages, threads)
            
            if import_result.success:
                # Commit transactions
                self.graph_importer.commit_transaction()
                self.vector_importer.commit_transaction()
                result = import_result
            else:
                # Rollback transactions
                self.graph_importer.rollback_transaction()
                self.vector_importer.rollback_transaction()
                result.success = False
                result.rolled_back = True
                result.errors.extend(import_result.errors)
                
        except Exception as e:
            # Emergency rollback
            try:
                self.graph_importer.rollback_transaction()
                self.vector_importer.rollback_transaction()
            except:
                pass
            
            error_msg = f"Critical failure during import with rollback: {e}"
            result.errors.append(error_msg)
            result.success = False
            result.rolled_back = True
            logger.error(error_msg)
        
        return result