"""
Graph Service Interface.

Defines the contract for graph data retrieval services following clean architecture principles.
This interface enables dependency inversion between the Application and Infrastructure layers.
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional


class GraphService(ABC):
    """Abstract interface for graph data services."""
    
    @abstractmethod
    def get_graph_data(
        self,
        node_type: Optional[str] = None,
        limit: Optional[int] = None,
        min_message_count: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Retrieve graph data with optional filtering.
        
        Args:
            node_type: Optional filter by node type ('person', 'topic')
            limit: Maximum number of nodes to return
            min_message_count: Minimum message count for persons
            
        Returns:
            Dictionary containing nodes, links, and metadata
        """
        pass
    
    @abstractmethod
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get overall graph statistics.
        
        Returns:
            Dictionary with node counts, relationship counts, and metrics
        """
        pass
    
    @abstractmethod
    def get_graph_statistics(self) -> Dict[str, Any]:
        """
        Get overall graph statistics (alias for compatibility).
        
        Returns:
            Dictionary with node counts, relationship counts, and metrics
        """
        pass
    
    @abstractmethod
    def search_graph(
        self,
        query: str,
        search_type: str = "all",
        limit: int = 10
    ) -> Dict[str, Any]:
        """
        Search the graph using natural language or keywords.
        
        Args:
            query: Search query string
            search_type: Type of search ('person', 'topic', 'message', 'all')
            limit: Maximum number of results
            
        Returns:
            Dictionary containing search results and metadata
        """
        pass