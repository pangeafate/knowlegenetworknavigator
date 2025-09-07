"""
Data Service Interface for Clean Architecture Compliance.

Defines the contract for graph data services following clean architecture principles.
This interface enables dependency inversion between the Application and Infrastructure layers.

This interface is part of Sprint SP_021 - SRP Compliance Refactoring.
It ensures that GraphDataService has a clear contract and enables easy testing and mocking.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional


class DataServiceInterface(ABC):
    """
    Abstract interface for graph data services.
    
    This interface defines the contract that GraphDataService must implement.
    It enables dependency inversion principle by allowing the application layer
    to depend on abstractions rather than concrete implementations.
    
    Key responsibilities defined by this interface:
    1. Individual data retrieval (persons, topics, relationships)
    2. Combined data orchestration
    3. Parameter validation and filtering
    4. Data transformation to consistent format
    """
    
    @abstractmethod
    def get_persons_data(
        self, 
        limit: Optional[int] = None,
        min_message_count: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve person data with optional filtering.
        
        This method should implement the service fallback pattern:
        FileService -> Neo4jService -> Empty data
        
        Args:
            limit: Maximum number of persons to return
            min_message_count: Filter persons by minimum message count
            
        Returns:
            List of person records with standardized format:
            [
                {
                    'id': str,
                    'name': str,
                    'message_count': int,
                    'first_seen': str (ISO timestamp),
                    'last_seen': str (ISO timestamp)
                },
                ...
            ]
            
        Raises:
            No exceptions should be raised - should return empty list on failure
        """
        pass
        
    @abstractmethod
    def get_topics_data(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Retrieve topic/message data with optional filtering.
        
        This method should implement the service fallback pattern:
        FileService -> Neo4jService -> Empty data
        
        Args:
            limit: Maximum number of topics to return
            
        Returns:
            List of topic records with standardized format:
            [
                {
                    'id': str,
                    'name': str,
                    'activity_level': float,
                    'message_count': int
                },
                ...
            ]
            
        Raises:
            No exceptions should be raised - should return empty list on failure
        """
        pass
        
    @abstractmethod
    def get_relationships_data(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Retrieve relationship data for graph visualization.
        
        This method should implement the service fallback pattern:
        FileService -> Neo4jService -> Empty data
        
        Args:
            limit: Maximum number of relationships to return
            
        Returns:
            List of relationship records with standardized format:
            [
                {
                    'source': str,
                    'target': str,
                    'type': str,
                    'strength': float,
                    'interaction_count': int
                },
                ...
            ]
            
        Raises:
            No exceptions should be raised - should return empty list on failure
        """
        pass
        
    @abstractmethod
    def get_combined_graph_data(
        self, 
        node_type: str = 'all', 
        limit: int = 50
    ) -> Dict[str, Any]:
        """
        Orchestrate complete graph data retrieval with filtering.
        
        This is the main orchestration method that combines all individual
        data retrieval methods and applies filtering based on node_type.
        
        Args:
            node_type: Filter by node type ('all', 'person', 'topic')
            limit: Maximum nodes per type to return
            
        Returns:
            Dictionary with complete graph data:
            {
                'persons': List[Dict] - person data (empty if node_type='topic'),
                'topics': List[Dict] - topic data (empty if node_type='person'),
                'relationships': List[Dict] - relationship data,
                'metadata': {
                    'data_sources': List[str] - sources used for data,
                    'timestamp': str - ISO timestamp of data retrieval,
                    'node_counts': {
                        'persons': int,
                        'topics': int,
                        'relationships': int
                    },
                    'filters_applied': {
                        'node_type': str,
                        'limit': int
                    }
                }
            }
            
        Raises:
            No exceptions should be raised - should handle all failures gracefully
        """
        pass