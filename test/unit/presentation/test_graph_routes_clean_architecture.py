"""
TDD Tests for GraphRoutes Clean Architecture Compliance.

These tests ensure that the presentation layer follows clean architecture
principles and does not directly import infrastructure components.
"""
import pytest
from unittest.mock import Mock, patch
from flask import Flask
from src.application.services.dependency_injection import GraphServiceContainer


class TestGraphRoutesLayerCompliance:
    """Test that graph routes follow clean architecture layer separation."""
    
    def test_graph_routes_does_not_import_infrastructure_directly(self):
        """Test that graph_routes.py does not directly import infrastructure."""
        # RED: This test will fail until we eliminate direct infrastructure imports
        import ast
        import inspect
        from src.presentation.web import graph_routes
        
        # Get the source code of the graph_routes module
        source_code = inspect.getsource(graph_routes)
        tree = ast.parse(source_code)
        
        # Find all import statements
        infrastructure_imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                if node.module and 'infrastructure' in node.module:
                    infrastructure_imports.append(node.module)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if 'infrastructure' in alias.name:
                        infrastructure_imports.append(alias.name)
        
        # This should be empty for clean architecture compliance
        assert len(infrastructure_imports) == 0, f"Found direct infrastructure imports: {infrastructure_imports}"
    
    def test_graph_routes_uses_dependency_injection(self):
        """Test that graph routes use dependency injection container."""
        # RED: This test will fail until DI container is used
        from src.presentation.web.graph_routes import graph_bp
        
        # Check that the blueprint has access to DI container
        assert hasattr(graph_bp, '_graph_service_container'), "Blueprint should have DI container"
    
    def test_graph_routes_delegates_to_application_layer(self):
        """Test that routes delegate to application services only."""
        # GREEN: Test proper service delegation through DI container
        with patch('src.presentation.web.graph_routes.graph_bp._graph_service_container') as mock_container:
            mock_graph_service = Mock()
            mock_container.get_graph_service.return_value = mock_graph_service
            mock_graph_service.get_graph_data.return_value = {
                'nodes': [], 
                'links': [],
                'metadata': {'timestamp': '2025-01-01T00:00:00', 'data_source': 'test'}
            }
            
            from src.presentation.web.graph_routes import graph_bp
            
            app = Flask(__name__)
            app.register_blueprint(graph_bp)
            
            with app.test_client() as client:
                response = client.get('/api/graph/data')
                
            # Should delegate to application layer service
            mock_graph_service.get_graph_data.assert_called_once()
            assert response.status_code == 200
    
    def test_graph_statistics_route_uses_application_service(self):
        """Test that statistics route uses application layer service."""
        # GREEN: Test proper statistics delegation through DI container
        with patch('src.presentation.web.graph_routes.graph_bp._graph_service_container') as mock_container:
            mock_graph_service = Mock()
            mock_container.get_graph_service.return_value = mock_graph_service
            mock_graph_service.get_statistics.return_value = {
                'node_counts': {'persons': 10, 'topics': 5},
                'metadata': {'timestamp': '2025-01-01T00:00:00', 'data_source': 'test'}
            }
            
            from src.presentation.web.graph_routes import graph_bp
            
            app = Flask(__name__)
            app.register_blueprint(graph_bp)
            
            with app.test_client() as client:
                response = client.get('/api/graph/statistics')
                
            # Should delegate to application service
            mock_graph_service.get_statistics.assert_called_once()
            assert response.status_code == 200


class TestGraphRoutesServiceIntegration:
    """Test integration with application services through DI."""
    
    def test_blueprint_initializes_with_di_container(self):
        """Test that blueprint initializes with dependency injection."""
        # RED: This will fail until proper DI initialization
        from src.presentation.web.graph_routes import graph_bp
        from src.application.services.dependency_injection import GraphServiceContainer
        
        # Blueprint should have DI container initialized
        assert hasattr(graph_bp, '_graph_service_container')
        assert isinstance(graph_bp._graph_service_container, GraphServiceContainer)
    
    def test_routes_access_services_through_container(self):
        """Test that routes access services through DI container."""
        # GREEN: Test container-based service access
        from src.presentation.web.graph_routes import graph_bp
        
        # Verify that blueprint uses DI container for service access
        assert hasattr(graph_bp, '_graph_service_container')
        assert isinstance(graph_bp._graph_service_container, GraphServiceContainer)
        
        # Verify container can provide graph service
        graph_service = graph_bp._graph_service_container.get_graph_service()
        assert graph_service is not None
        assert hasattr(graph_service, 'get_graph_data')
        assert hasattr(graph_service, 'get_statistics')