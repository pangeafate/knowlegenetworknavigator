"""
Tests for GraphService interface contracts.

Following TDD principles: write failing tests first to define the interface
that will eliminate presentation → infrastructure layer violations.
"""
import pytest
from abc import ABC
from typing import Dict, Any


class TestGraphServiceInterface:
    """Test GraphService interface definition and contracts."""
    
    def test_graph_service_interface_exists(self):
        """Test that GraphService interface is defined."""
        # GREEN: Interface now exists and can be imported
        from src.application.interfaces.graph_service import GraphService
        from abc import ABC
        
        # Validate it's an abstract base class
        assert issubclass(GraphService, ABC)
    
    def test_graph_service_interface_methods(self):
        """Test that GraphService interface defines required methods."""
        # RED: This test will fail until interface methods are defined
        try:
            from src.application.interfaces.graph_service import GraphService
            
            # Test abstract base class
            assert issubclass(GraphService, ABC)
            
            # Test required methods exist
            assert hasattr(GraphService, 'get_graph_data')
            assert hasattr(GraphService, 'get_statistics')
            assert hasattr(GraphService, 'search_graph')
            
            # Test method signatures (will fail until implemented)
            import inspect
            get_graph_data_sig = inspect.signature(GraphService.get_graph_data)
            assert 'node_type' in get_graph_data_sig.parameters
            assert 'limit' in get_graph_data_sig.parameters
            
        except ImportError:
            pytest.fail("GraphService interface not implemented yet")
    
    def test_graph_service_interface_contracts(self):
        """Test that GraphService interface defines proper return types."""
        # RED: This test will fail until proper type hints are added
        try:
            from src.application.interfaces.graph_service import GraphService
            import inspect
            
            # Test return type annotations
            get_graph_data_method = getattr(GraphService, 'get_graph_data')
            annotations = get_graph_data_method.__annotations__
            
            assert 'return' in annotations
            # Will fail until proper Dict[str, Any] return type is defined
            
        except (ImportError, AttributeError):
            pytest.fail("GraphService interface method contracts not defined")


class TestGraphServiceImplementation:
    """Test that GraphService implementations follow the interface contract."""
    
    def test_graph_orchestration_service_implements_interface(self):
        """Test that GraphOrchestrationService implements GraphService."""
        # GREEN: Implementation exists and implements interface
        from src.application.services.graph_orchestration_service import GraphOrchestrationService
        from src.application.interfaces.graph_service import GraphService
        
        assert issubclass(GraphOrchestrationService, GraphService)
    
    def test_graph_orchestration_service_dependency_injection(self):
        """Test that GraphOrchestrationService accepts injected dependencies."""
        # RED: This test will fail until proper DI is implemented
        try:
            from src.application.services.graph_orchestration_service import GraphOrchestrationService
            
            # Should accept infrastructure dependencies through constructor
            # This will fail until we implement proper dependency injection
            service = GraphOrchestrationService(
                neo4j_service=None,  # Will be injected
                file_service=None,   # Will be injected  
                data_adapter=None    # Will be injected
            )
            
            assert hasattr(service, '_neo4j_service')
            assert hasattr(service, '_file_service')
            assert hasattr(service, '_data_adapter')
            
        except ImportError:
            pytest.fail("GraphOrchestrationService not implemented yet")


class TestDependencyInjectionContainer:
    """Test dependency injection container for graph services."""
    
    def test_di_container_exists(self):
        """Test that dependency injection container is defined."""
        # GREEN: DI container exists and can be imported
        from src.application.services.dependency_injection import GraphServiceContainer
        
        # Validate container can be instantiated
        container = GraphServiceContainer()
        assert container is not None
    
    def test_di_container_creates_graph_service(self):
        """Test that DI container can create GraphService instances."""
        # RED: This test will fail until DI container is implemented
        try:
            from src.application.services.dependency_injection import GraphServiceContainer
            
            container = GraphServiceContainer()
            graph_service = container.get_graph_service()
            
            # Should return GraphService implementation
            from src.application.interfaces.graph_service import GraphService
            assert isinstance(graph_service, GraphService)
            
        except ImportError:
            pytest.fail("DI container not implemented yet")
    
    def test_di_container_injects_dependencies(self):
        """Test that DI container properly injects infrastructure dependencies."""
        # RED: This test will fail until proper injection is implemented
        try:
            from src.application.services.dependency_injection import GraphServiceContainer
            
            container = GraphServiceContainer()
            graph_service = container.get_graph_service()
            
            # Should have injected dependencies (not direct imports)
            # This validates clean architecture compliance
            assert graph_service._neo4j_service is not None
            assert graph_service._file_service is not None  
            assert graph_service._data_adapter is not None
            
        except (ImportError, AttributeError):
            pytest.fail("Dependency injection not properly implemented")