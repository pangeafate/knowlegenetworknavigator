"""
Graph Query Service.

Orchestrates graph data retrieval with proper fallback strategy and data source tracking.
This service sits in the Application layer and coordinates between multiple data sources.
"""
import logging
import time
from typing import Dict, List, Any, Optional

from ..interfaces.graph_service import GraphService
from ...application.utils import get_enhanced_logger, DataSource, PerformanceMetrics


class GraphQueryService(GraphService):
    """
    Application service for orchestrating graph data queries.
    
    Implements smart fallback strategy: FileService → Neo4jService → Empty
    with comprehensive data source tracking and performance monitoring.
    """
    
    def __init__(self, neo4j_service, file_service, data_adapter):
        """
        Initialize with injected dependencies.
        
        Args:
            neo4j_service: Neo4j-based graph service
            file_service: File-based graph service  
            data_adapter: Data transformation adapter
        """
        self.neo4j_service = neo4j_service
        self.file_service = file_service
        self.data_adapter = data_adapter
        self.logger = logging.getLogger(__name__)
        self.enhanced_logger = get_enhanced_logger(__name__)
    
    def get_graph_data(
        self,
        node_type: Optional[str] = None,
        limit: Optional[int] = None,
        min_message_count: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Retrieve graph data with intelligent fallback strategy.
        
        Tries file service first (complete dataset), then Neo4j service,
        with comprehensive source tracking and performance monitoring.
        """
        start_time = time.time()
        data_sources = []
        
        # Try file service first (has complete dataset)
        try:
            if self._should_try_file_service(node_type):
                persons, topics, relationships = self._get_file_data(
                    node_type, limit, min_message_count
                )
                
                if self._has_valid_data(persons, topics, relationships):
                    data_sources.extend(['file_persons_real', 'file_topics_real', 'file_relationships_real'])
                    return self._build_response(persons, topics, relationships, data_sources, start_time)
        except Exception as e:
            self.logger.warning(f"File service failed: {e}")
        
        # Fallback to Neo4j service
        try:
            persons, topics, relationships = self._get_neo4j_data(
                node_type, limit, min_message_count
            )
            
            if self._has_valid_data(persons, topics, relationships):
                data_sources.extend(['neo4j_persons_real', 'neo4j_topics_real', 'neo4j_relationships_real'])
                return self._build_response(persons, topics, relationships, data_sources, start_time)
        except Exception as e:
            self.logger.warning(f"Neo4j service failed: {e}")
        
        # Final fallback to empty data
        data_sources.append('fallback_empty')
        return self._build_empty_response(data_sources, start_time)
    
    def _should_try_file_service(self, node_type: Optional[str]) -> bool:
        """Determine if file service should be attempted."""
        # File service has complete dataset, always try first
        return True
    
    def _get_file_data(
        self, node_type: Optional[str], limit: Optional[int], min_message_count: Optional[int]
    ) -> tuple:
        """Retrieve data from file service."""
        persons = [] if node_type and node_type != 'person' else \
                 self.file_service.get_persons_with_stats(limit, min_message_count)
        
        topics = [] if node_type and node_type != 'topic' else \
                self.file_service.get_topics_with_stats(limit)
        
        relationships = self.file_service.get_relationships_with_stats(
            limit * 2 if limit else None
        )
        
        return persons, topics, relationships
    
    def _get_neo4j_data(
        self, node_type: Optional[str], limit: Optional[int], min_message_count: Optional[int]
    ) -> tuple:
        """Retrieve data from Neo4j service.""" 
        persons = [] if node_type and node_type != 'person' else \
                 self.neo4j_service.get_persons_with_stats(limit, min_message_count)
        
        topics = [] if node_type and node_type != 'topic' else \
                self.neo4j_service.get_topics_with_stats(limit)
        
        relationships = self.neo4j_service.get_relationships_with_stats(
            limit * 2 if limit else None
        )
        
        return persons, topics, relationships
    
    def _has_valid_data(self, persons: List, topics: List, relationships: List) -> bool:
        """Check if retrieved data is valid and non-empty."""
        from .graph_query_service_helpers import GraphQueryServiceHelpers
        return GraphQueryServiceHelpers.has_valid_data(persons, topics, relationships)
    
    def _build_response(
        self, persons: List[Dict], topics: List[Dict], relationships: List[Dict],
        data_sources: List[str], start_time: float
    ) -> Dict[str, Any]:
        """Build successful response with data transformation."""
        from .graph_query_service_helpers import GraphQueryServiceHelpers
        return GraphQueryServiceHelpers.build_response(
            persons, topics, relationships, data_sources, start_time, self.data_adapter
        )
    
    def _build_empty_response(self, data_sources: List[str], start_time: float) -> Dict[str, Any]:
        """Build response when no data sources are available."""
        from .graph_query_service_helpers import GraphQueryServiceHelpers
        return GraphQueryServiceHelpers.build_empty_response(data_sources, start_time)
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get graph statistics with fallback strategy."""
        return self.get_graph_statistics()
    
    def get_graph_statistics(self) -> Dict[str, Any]:
        """Get overall graph statistics with fallback strategy."""
        from .graph_query_service_helpers import GraphQueryServiceHelpers
        return GraphQueryServiceHelpers.build_statistics_response(
            self.neo4j_service, self.file_service, ['statistics_query']
        )
    
    def search_graph(
        self, query: str, search_type: str = "all", limit: int = 10
    ) -> Dict[str, Any]:
        """
        Search the graph using natural language or keywords.
        
        Currently returns mock results - will be implemented in SP_008.
        """
        return {
            'success': True,
            'data': {
                'results': [],
                'query': query,
                'search_type': search_type,
                'total_results': 0
            },
            'metadata': {
                'data_source': 'search_not_implemented',
                'note': 'Search functionality will be implemented in SP_008'
            }
        }