"""
Graph Orchestration Service.

Implements the GraphService interface to orchestrate graph operations
while following clean architecture principles. This service eliminates
direct infrastructure dependencies from the presentation layer.
"""
from typing import Dict, List, Any, Optional

from src.application.interfaces.graph_service import GraphService


class GraphOrchestrationService(GraphService):
    """Graph orchestration service implementing clean architecture patterns."""
    
    def __init__(self, neo4j_service, file_service, data_adapter):
        """
        Initialize with injected infrastructure dependencies.
        
        Args:
            neo4j_service: Neo4j infrastructure service
            file_service: File-based graph service
            data_adapter: Data transformation adapter
        """
        self._neo4j_service = neo4j_service
        self._file_service = file_service
        self._data_adapter = data_adapter
    
    def get_graph_data(
        self,
        node_type: Optional[str] = None,
        limit: Optional[int] = None,
        min_message_count: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Retrieve graph data with intelligent fallback strategy.
        
        Tries file service first (complete dataset), then Neo4j fallback.
        """
        # Initialize data containers
        persons_data = []
        topics_data = []
        relationships_data = []
        
        try:
            # Get data based on node_type filter
            if node_type == 'person':
                if hasattr(self._neo4j_service, 'get_persons_with_stats'):
                    persons_data = self._neo4j_service.get_persons_with_stats(
                        limit=limit, min_message_count=min_message_count
                    )
                if hasattr(self._neo4j_service, 'get_relationships_with_stats'):
                    relationships_data = self._neo4j_service.get_relationships_with_stats()
            elif node_type == 'topic':
                if hasattr(self._neo4j_service, 'get_topics_with_stats'):
                    topics_data = self._neo4j_service.get_topics_with_stats(limit=limit)
                if hasattr(self._neo4j_service, 'get_relationships_with_stats'):
                    relationships_data = self._neo4j_service.get_relationships_with_stats()
            else:
                # Get all data
                if hasattr(self._neo4j_service, 'get_persons_with_stats'):
                    persons_data = self._neo4j_service.get_persons_with_stats()
                if hasattr(self._neo4j_service, 'get_topics_with_stats'):
                    topics_data = self._neo4j_service.get_topics_with_stats()
                if hasattr(self._neo4j_service, 'get_relationships_with_stats'):
                    relationships_data = self._neo4j_service.get_relationships_with_stats()
                    
        except Exception:
            # If Neo4j fails, try file service fallback
            try:
                if hasattr(self._file_service, 'get_all_data'):
                    file_data = self._file_service.get_all_data()
                    persons_data = file_data.get('persons', [])
                    topics_data = file_data.get('topics', [])
                    relationships_data = file_data.get('relationships', [])
            except Exception:
                pass  # Use empty data if all services fail
        
        # Transform data using data adapter if available
        if hasattr(self._data_adapter, 'transform_neo4j_to_graph'):
            try:
                return self._data_adapter.transform_neo4j_to_graph(
                    persons=persons_data,
                    topics=topics_data, 
                    relationships=relationships_data
                )
            except Exception:
                pass
        
        # Last resort: Basic format with empty data
        from datetime import datetime
        return {
            "nodes": [],
            "links": [],
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "data_source": "clean_architecture_fallback",
                "node_counts": {
                    "persons": len(persons_data),
                    "topics": len(topics_data),
                    "relationships": len(relationships_data)
                },
                "query_parameters": {
                    "nodeType": node_type,
                    "limit": limit,
                    "minMessageCount": min_message_count
                },
                "performance": {
                    "duration_ms": 0.0
                }
            }
        }
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get graph statistics with fallback strategy."""
        return self.get_graph_statistics()
    
    def get_graph_statistics(self) -> Dict[str, Any]:
        """
        Get overall graph statistics with intelligent fallback.
        """
        try:
            # Primary: Use file service
            if hasattr(self._file_service, 'get_statistics'):
                return self._file_service.get_statistics()
        except Exception:
            pass
        
        try:
            # Fallback: Use Neo4j service
            if hasattr(self._neo4j_service, 'get_statistics'):
                return self._neo4j_service.get_statistics()
        except Exception:
            pass
        
        # Last resort: Default statistics
        return {
            "totalNodes": 0,
            "totalLinks": 0,
            "personNodes": 0,
            "topicNodes": 0,
            "messageNodes": 0,
            "avgConnections": 0,
            "dataSource": "fallback"
        }
    
    def search_graph(
        self,
        query: str,
        search_type: str = "all",
        limit: int = 10
    ) -> Dict[str, Any]:
        """
        Search the graph using natural language or keywords.
        """
        # TODO: Implement proper search orchestration
        # For now, return placeholder structure
        return {
            "results": [],
            "query": query,
            "search_type": search_type,
            "total_found": 0,
            "metadata": {
                "search_time_ms": 0,
                "data_source": "not_implemented"
            }
        }