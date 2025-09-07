"""
Neo4j transaction management.

This module handles transaction execution and management for Neo4j operations.
Following Single Responsibility Principle - only transaction concerns.
"""
from typing import List, Tuple, Dict, Any
import logging
from .exceptions import Neo4jQueryError

logger = logging.getLogger(__name__)


class Neo4jTransactionManager:
    """
    Manages Neo4j transactions and health checks.
    
    Responsibilities:
    - Transaction execution
    - Health check operations
    - Transaction state management
    """
    
    def __init__(self, query_executor):
        """
        Initialize transaction manager with query executor.
        
        Args:
            query_executor: Query executor instance for executing queries
        """
        self.query_executor = query_executor
    
    def execute_transaction(
        self,
        queries: List[Tuple[str, Dict[str, Any]]]
    ) -> bool:
        """
        Execute multiple queries as a transaction.
        
        Args:
            queries: List of (query, params) tuples
            
        Returns:
            True if all queries succeeded
            
        Raises:
            Neo4jQueryError: If any query in transaction fails
        """
        logger.debug(f"Executing transaction with {len(queries)} queries")
        
        try:
            for i, (query, params) in enumerate(queries):
                logger.debug(f"Executing transaction query {i + 1}/{len(queries)}")
                self.query_executor.execute_write_query(query, params)
            
            logger.info(f"Transaction completed successfully")
            return True
            
        except Neo4jQueryError as e:
            logger.error(f"Transaction failed at query {i + 1}: {e}")
            # Note: MCP doesn't support explicit transactions, so rollback 
            # would need to be handled at application level if needed
            raise e
    
    def health_check(self) -> bool:
        """
        Check if Neo4j connection is healthy.
        
        Returns:
            True if connection is healthy, False otherwise
        """
        try:
            result = self.query_executor.execute_read_query("RETURN 1 as result")
            return len(result) == 1 and result[0].get("result") == 1
            
        except Exception as e:
            logger.warning(f"Health check failed: {e}")
            return False