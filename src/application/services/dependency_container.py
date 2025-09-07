"""
Dependency Injection Container.

Configures and provides all application services with their dependencies.
Follows clean architecture by injecting infrastructure implementations 
into application services.
"""
import logging
from typing import Optional

from ..interfaces.graph_service import GraphService
from .graph_query_service import GraphQueryService


class DependencyContainer:
    """Container for managing application dependencies."""
    
    def __init__(self):
        """Initialize container with no configured services."""
        self._graph_service: Optional[GraphService] = None
        self.logger = logging.getLogger(__name__)
    
    def configure_graph_service(
        self,
        neo4j_service,
        file_service, 
        data_adapter
    ) -> GraphService:
        """
        Configure and return the graph service with injected dependencies.
        
        Args:
            neo4j_service: Neo4j-based graph data service
            file_service: File-based graph data service  
            data_adapter: Data transformation adapter
            
        Returns:
            Configured GraphService instance
        """
        self._graph_service = GraphQueryService(
            neo4j_service=neo4j_service,
            file_service=file_service,
            data_adapter=data_adapter
        )
        
        self.logger.info("Graph service configured with dependency injection")
        return self._graph_service
    
    def get_graph_service(self) -> Optional[GraphService]:
        """
        Get the configured graph service.
        
        Returns:
            GraphService instance or None if not configured
        """
        return self._graph_service
    
    def is_configured(self) -> bool:
        """
        Check if container is fully configured.
        
        Returns:
            True if all services are configured
        """
        return self._graph_service is not None


# Global container instance
_container: Optional[DependencyContainer] = None


def get_container() -> DependencyContainer:
    """
    Get the global dependency container.
    
    Returns:
        DependencyContainer instance (creates if needed)
    """
    global _container
    if _container is None:
        _container = DependencyContainer()
    return _container


def configure_dependencies(neo4j_service, file_service, data_adapter) -> None:
    """
    Configure all application dependencies.
    
    This should be called during Flask app initialization.
    """
    container = get_container()
    container.configure_graph_service(neo4j_service, file_service, data_adapter)