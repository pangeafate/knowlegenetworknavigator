"""
Dependency Injection Container for Graph Services.

Provides centralized dependency management following clean architecture
principles. Eliminates direct infrastructure imports from presentation layer.
"""
from typing import Dict, Any, Optional

from src.application.interfaces.graph_service import GraphService
from src.application.services.graph_orchestration_service import GraphOrchestrationService


class GraphServiceContainer:
    """Dependency injection container for graph services."""
    
    def __init__(self):
        """Initialize the DI container."""
        self._graph_service: Optional[GraphService] = None
        self._infrastructure_dependencies: Dict[str, Any] = {}
    
    def register_neo4j_service(self, neo4j_service):
        """Register Neo4j infrastructure service."""
        self._infrastructure_dependencies['neo4j_service'] = neo4j_service
    
    def register_file_service(self, file_service):
        """Register file-based graph service."""
        self._infrastructure_dependencies['file_service'] = file_service
    
    def register_data_adapter(self, data_adapter):
        """Register data transformation adapter."""
        self._infrastructure_dependencies['data_adapter'] = data_adapter
    
    def get_graph_service(self) -> GraphService:
        """
        Get GraphService instance with injected dependencies.
        
        Creates service instances lazily with proper dependency injection.
        """
        if self._graph_service is None:
            self._graph_service = self._create_graph_service()
        
        return self._graph_service
    
    def _create_graph_service(self) -> GraphService:
        """Create GraphService with dependency injection."""
        # Import infrastructure services only when needed
        neo4j_service = self._get_or_create_neo4j_service()
        file_service = self._get_or_create_file_service()
        data_adapter = self._get_or_create_data_adapter()
        
        return GraphOrchestrationService(
            neo4j_service=neo4j_service,
            file_service=file_service,
            data_adapter=data_adapter
        )
    
    def _get_or_create_neo4j_service(self):
        """Get or create Neo4j service."""
        if 'neo4j_service' in self._infrastructure_dependencies:
            return self._infrastructure_dependencies['neo4j_service']
        
        # Lazy import to avoid direct dependencies
        try:
            from src.infrastructure.adapters.neo4j_graph_service import Neo4jGraphService
            service = Neo4jGraphService()
            self._infrastructure_dependencies['neo4j_service'] = service
            return service
        except ImportError:
            return None
    
    def _get_or_create_file_service(self):
        """Get or create file service."""
        if 'file_service' in self._infrastructure_dependencies:
            return self._infrastructure_dependencies['file_service']
        
        # Lazy import to avoid direct dependencies
        try:
            from src.infrastructure.adapters.file_graph_service import FileGraphService
            service = FileGraphService()
            self._infrastructure_dependencies['file_service'] = service
            return service
        except ImportError:
            return None
    
    def _get_or_create_data_adapter(self):
        """Get or create data adapter."""
        if 'data_adapter' in self._infrastructure_dependencies:
            return self._infrastructure_dependencies['data_adapter']
        
        # Lazy import to avoid direct dependencies
        try:
            from src.infrastructure.adapters.graph_data_adapter import GraphDataAdapter
            adapter = GraphDataAdapter()
            self._infrastructure_dependencies['data_adapter'] = adapter
            return adapter
        except ImportError:
            return None