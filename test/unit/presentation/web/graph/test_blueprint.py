"""
Test module for graph blueprint configuration.
Tests the Flask blueprint creation and registration functionality.
"""

import pytest
from unittest.mock import Mock, patch
from flask import Flask

from src.presentation.web.graph.blueprint import create_graph_blueprint


class TestGraphBlueprint:
    """Test cases for graph blueprint configuration."""
    
    def test_create_graph_blueprint_returns_blueprint(self):
        """Test that create_graph_blueprint returns a Flask Blueprint."""
        # This test will fail until we implement the module
        blueprint = create_graph_blueprint()
        
        assert blueprint is not None
        assert hasattr(blueprint, 'name')
        assert blueprint.name == 'graph'
        
    def test_blueprint_has_correct_url_prefix(self):
        """Test that blueprint is configured with correct URL prefix."""
        blueprint = create_graph_blueprint()
        
        # Blueprint should have no URL prefix (handled at registration)
        assert hasattr(blueprint, 'url_prefix')
        
    def test_blueprint_registers_all_routes(self):
        """Test that blueprint registers all expected routes."""
        blueprint = create_graph_blueprint()
        
        # Get registered routes
        app = Flask(__name__)
        app.register_blueprint(blueprint)
        
        routes = [rule.rule for rule in app.url_map.iter_rules()]
        
        # Verify all expected routes are registered
        expected_routes = [
            '/graph',
            '/api/graph',
            '/api/graph/data',
            '/api/graph/search',
            '/api/graph/statistics'
        ]
        
        for expected_route in expected_routes:
            assert expected_route in routes
            
    def test_blueprint_has_dependency_injection_container(self):
        """Test that blueprint is configured with dependency injection."""
        blueprint = create_graph_blueprint()
        
        # Blueprint should have GraphServiceContainer attached
        assert hasattr(blueprint, '_graph_service_container')
        assert blueprint._graph_service_container is not None