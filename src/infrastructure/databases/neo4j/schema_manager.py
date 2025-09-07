"""
Neo4j Schema Manager for Knowledge Network Navigator.

This module manages Neo4j database schema including constraints, indexes,
and schema validation according to the SP_002 specification.
"""
from typing import Dict, List, Any, Optional
import logging

from .neo4j_client import Neo4jClient, Neo4jQueryError

logger = logging.getLogger(__name__)


class SchemaError(Exception):
    """Exception raised when schema operations fail."""
    pass


class ConstraintError(SchemaError):
    """Exception raised when constraint operations fail."""
    pass


class IndexError(SchemaError):
    """Exception raised when index operations fail."""
    pass


class SchemaManager:
    """
    Neo4j schema manager for the Knowledge Network Navigator.
    
    Manages database constraints, indexes, and schema validation
    as defined in the SP_002 specification.
    """
    
    def __init__(self, client: Neo4jClient):
        """
        Initialize schema manager with Neo4j client.
        
        Args:
            client: Neo4jClient instance for database operations
        """
        self.client = client
        logger.info("SchemaManager initialized")
    
    def create_person_constraints(self) -> bool:
        """
        Create constraints for Person nodes.
        
        Returns:
            True if constraints created successfully
            
        Raises:
            ConstraintError: If constraint creation fails
        """
        try:
            query = "CREATE CONSTRAINT person_id FOR (p:Person) REQUIRE p.id IS UNIQUE"
            self.client.write_query(query)
            
            logger.info("Person node constraints created successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create Person constraints: {e}")
            raise ConstraintError(f"Failed to create Person constraints: {e}")
    
    def create_message_constraints(self) -> bool:
        """
        Create constraints for Message nodes.
        
        Returns:
            True if constraints created successfully
            
        Raises:
            ConstraintError: If constraint creation fails
        """
        try:
            query = "CREATE CONSTRAINT message_id FOR (m:Message) REQUIRE m.id IS UNIQUE"
            self.client.write_query(query)
            
            logger.info("Message node constraints created successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create Message constraints: {e}")
            raise ConstraintError(f"Failed to create Message constraints: {e}")
    
    def create_thread_constraints(self) -> bool:
        """
        Create constraints for Thread nodes.
        
        Returns:
            True if constraints created successfully
            
        Raises:
            ConstraintError: If constraint creation fails
        """
        try:
            query = "CREATE CONSTRAINT thread_id FOR (t:Thread) REQUIRE t.id IS UNIQUE"
            self.client.write_query(query)
            
            logger.info("Thread node constraints created successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create Thread constraints: {e}")
            raise ConstraintError(f"Failed to create Thread constraints: {e}")
    
    def create_all_constraints(self) -> bool:
        """
        Create all node constraints.
        
        Returns:
            True if all constraints created successfully
            
        Raises:
            ConstraintError: If any constraint creation fails
        """
        try:
            self.create_person_constraints()
            self.create_message_constraints() 
            self.create_thread_constraints()
            
            logger.info("All node constraints created successfully")
            return True
            
        except ConstraintError:
            raise
    
    def create_indexes(self) -> bool:
        """
        Create performance indexes for common queries.
        
        Returns:
            True if indexes created successfully
            
        Raises:
            IndexError: If index creation fails
        """
        try:
            # Index for message timestamps (time-based queries)
            query1 = "CREATE INDEX idx_message_timestamp FOR (m:Message) ON (m.timestamp)"
            self.client.write_query(query1)
            
            # Index for person names (search by name)
            query2 = "CREATE INDEX idx_person_name FOR (p:Person) ON (p.name)"
            self.client.write_query(query2)
            
            # Index for message content (text searches)
            query3 = "CREATE INDEX idx_message_content FOR (m:Message) ON (m.content)"
            self.client.write_query(query3)
            
            logger.info("Performance indexes created successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create indexes: {e}")
            raise IndexError(f"Failed to create indexes: {e}")
    
    def validate_schema(self) -> bool:
        """
        Validate that all required constraints and indexes exist.
        
        Returns:
            True if schema is valid, False otherwise
        """
        try:
            # Check constraints
            constraints_valid = self._check_constraints_exist()
            indexes_valid = self._check_indexes_exist()
            
            is_valid = constraints_valid and indexes_valid
            
            if is_valid:
                logger.info("Schema validation passed")
            else:
                logger.warning("Schema validation failed")
                
            return is_valid
            
        except Exception as e:
            logger.error(f"Schema validation error: {e}")
            return False
    
    def _check_constraints_exist(self) -> bool:
        """Check if required constraints exist."""
        try:
            # Check Person constraints
            query = "SHOW CONSTRAINTS WHERE entityType = 'NODE' AND labelsOrTypes CONTAINS 'Person'"
            person_constraints = self.client.read_query(query)
            
            # Check Message constraints
            query = "SHOW CONSTRAINTS WHERE entityType = 'NODE' AND labelsOrTypes CONTAINS 'Message'"
            message_constraints = self.client.read_query(query)
            
            # Check Thread constraints
            query = "SHOW CONSTRAINTS WHERE entityType = 'NODE' AND labelsOrTypes CONTAINS 'Thread'"
            thread_constraints = self.client.read_query(query)
            
            return (len(person_constraints) > 0 and 
                   len(message_constraints) > 0 and 
                   len(thread_constraints) > 0)
            
        except Exception:
            return False
    
    def _check_indexes_exist(self) -> bool:
        """Check if required indexes exist."""
        try:
            query = "SHOW INDEXES"
            indexes = self.client.read_query(query)
            
            required_indexes = [
                "idx_message_timestamp",
                "idx_person_name", 
                "idx_message_content"
            ]
            
            existing_names = [idx.get("name", "") for idx in indexes]
            
            for required_idx in required_indexes:
                if required_idx not in existing_names:
                    return False
                    
            return True
            
        except Exception:
            return False
    
    def drop_all_constraints(self) -> bool:
        """
        Drop all existing constraints.
        
        Returns:
            True if constraints dropped successfully
        """
        try:
            # Get all constraints
            query = "SHOW CONSTRAINTS"
            constraints = self.client.read_query(query)
            
            # Drop each constraint
            for constraint in constraints:
                constraint_name = constraint.get("name")
                if constraint_name:
                    drop_query = f"DROP CONSTRAINT {constraint_name}"
                    self.client.write_query(drop_query)
            
            logger.info(f"Dropped {len(constraints)} constraints")
            return True
            
        except Exception as e:
            logger.error(f"Failed to drop constraints: {e}")
            return False
    
    def drop_all_indexes(self) -> bool:
        """
        Drop all existing indexes.
        
        Returns:
            True if indexes dropped successfully
        """
        try:
            # Get all indexes (excluding built-in ones)
            query = "SHOW INDEXES WHERE type <> 'LOOKUP'"
            indexes = self.client.read_query(query)
            
            # Drop each index
            for index in indexes:
                index_name = index.get("name")
                if index_name and index_name.startswith("idx_"):
                    drop_query = f"DROP INDEX {index_name}"
                    self.client.write_query(drop_query)
            
            logger.info(f"Dropped {len(indexes)} indexes")
            return True
            
        except Exception as e:
            logger.error(f"Failed to drop indexes: {e}")
            return False
    
    def get_schema_info(self) -> Dict[str, Any]:
        """
        Get comprehensive schema information.
        
        Returns:
            Dictionary containing schema details
        """
        try:
            return self.client.get_schema()
        except Exception as e:
            logger.error(f"Failed to get schema info: {e}")
            return {}
    
    def setup_complete_schema(self) -> bool:
        """
        Set up complete schema with constraints and indexes.
        
        Returns:
            True if schema setup successful
            
        Raises:
            SchemaError: If schema setup fails
        """
        try:
            # Create constraints first
            self.create_all_constraints()
            
            # Then create indexes
            self.create_indexes()
            
            logger.info("Complete schema setup successful")
            return True
            
        except (ConstraintError, IndexError) as e:
            logger.error(f"Schema setup failed: {e}")
            raise SchemaError(f"Schema setup failed: {e}")
    
    def reset_schema(self) -> bool:
        """
        Reset schema by dropping and recreating constraints and indexes.
        
        Returns:
            True if schema reset successful
        """
        try:
            # Drop existing schema elements
            self.drop_all_indexes()
            self.drop_all_constraints()
            
            # Recreate schema
            self.setup_complete_schema()
            
            logger.info("Schema reset successful")
            return True
            
        except Exception as e:
            logger.error(f"Schema reset failed: {e}")
            return False
    
    def verify_constraints_exist(self) -> bool:
        """
        Verify all required constraints exist.
        
        Returns:
            True if all constraints exist
        """
        return self._check_constraints_exist()
    
    def verify_indexes_exist(self) -> bool:
        """
        Verify all required indexes exist.
        
        Returns:
            True if all indexes exist
        """
        return self._check_indexes_exist()