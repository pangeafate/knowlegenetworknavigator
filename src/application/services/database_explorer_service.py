"""
Database Explorer Service for Neo4j Content Browsing
Provides real-time database exploration using direct Neo4j connection
"""

from typing import Dict, List, Any, Optional, Tuple
import logging
from datetime import datetime, timezone
from src.infrastructure.databases.neo4j import direct_neo4j_data_access as data_access

logger = logging.getLogger(__name__)


class DatabaseExplorerService:
    """Service for exploring Neo4j database content via direct connection"""
    
    def __init__(self):
        """Initialize the database explorer service"""
        self.logger = logger
        
    def get_database_statistics(self) -> Dict[str, Any]:
        """Get comprehensive database statistics"""
        try:
            # Use direct Neo4j connection to get real database statistics
            stats = data_access.get_database_statistics()
            
            # Add computed fields
            stats['last_updated'] = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
            stats['total_nodes'] = stats.get('person_count', 0) + stats.get('message_count', 0)
            
            self.logger.info(f"Retrieved database statistics: {stats}")
            return stats
            
        except Exception as e:
            self.logger.error(f"Error retrieving database statistics: {e}")
            raise
    
    def get_persons_paginated(self, page: int = 1, limit: int = 10) -> Dict[str, Any]:
        """Get paginated person records"""
        try:
            # Use direct Neo4j connection to get real person data
            result = data_access.get_persons_paginated(page=page, limit=limit)
            self.logger.info(f"Retrieved {len(result.get('records', []))} person records for page {page}")
            return result
            
        except Exception as e:
            self.logger.error(f"Error retrieving persons: {e}")
            raise
    
    def get_messages_paginated(self, page: int = 1, limit: int = 5) -> Dict[str, Any]:
        """Get paginated message records"""
        try:
            # Use direct Neo4j connection to get real message data
            result = data_access.get_messages_paginated(page=page, limit=limit)
            self.logger.info(f"Retrieved {len(result.get('records', []))} message records for page {page}")
            return result
            
        except Exception as e:
            self.logger.error(f"Error retrieving messages: {e}")
            raise
    
    def search_database_content(self, query: str, search_type: str = 'all') -> Dict[str, Any]:
        """Search database content"""
        try:
            # Use direct Neo4j connection to perform real database search
            result = data_access.search_database_content(query=query, search_type=search_type)
            self.logger.info(f"Search performed for query: {query}, found {len(result.get('results', []))} results")
            return result
            
        except Exception as e:
            self.logger.error(f"Error performing search: {e}")
            raise
    
    def get_relationships_paginated(self, page: int = 1, limit: int = 10) -> Dict[str, Any]:
        """Get paginated relationship records"""
        try:
            # Use direct Neo4j connection to get real relationship data
            result = data_access.get_relationships_paginated(page=page, limit=limit)
            self.logger.info(f"Retrieved {len(result.get('records', []))} relationship records for page {page}")
            return result
            
        except Exception as e:
            self.logger.error(f"Error retrieving relationships: {e}")
            raise
