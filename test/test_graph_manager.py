"""
Tests for GraphManager - 3D Force Graph wrapper

Following GL-TDD principles: Tests written before implementation
Target: Basic 3D graph initialization and WebGL rendering
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import json


class TestGraphManagerInitialization:
    """Test GraphManager component initialization and setup"""

    def test_graph_manager_creates_instance_with_container_selector(self):
        """GraphManager should initialize with DOM container selector"""
        # This test will fail until GraphManager is implemented
        from src.presentation.web.static.js.graph_manager import GraphManager
        
        manager = GraphManager("#graph-container")
        
        assert manager is not None
        assert manager.container_selector == "#graph-container"

    def test_graph_manager_initializes_3d_force_graph_instance(self):
        """GraphManager should create and configure 3d-force-graph instance"""
        from src.presentation.web.static.js.graph_manager import GraphManager
        
        manager = GraphManager("#test-container")
        manager.initialize()
        
        # Should have a graph instance after initialization
        assert manager.graph is not None
        assert hasattr(manager.graph, 'graphData')  # 3d-force-graph property

    def test_graph_manager_sets_basic_3d_configuration(self):
        """GraphManager should configure basic 3D scene properties"""
        from src.presentation.web.static.js.graph_manager import GraphManager
        
        manager = GraphManager("#test-container")
        manager.initialize()
        
        # Basic 3D configuration should be set
        assert manager.graph.width() > 0
        assert manager.graph.height() > 0
        assert manager.graph.enableNodeDrag() == True

    def test_graph_manager_handles_initialization_errors_gracefully(self):
        """GraphManager should handle WebGL/3D initialization failures"""
        from src.presentation.web.static.js.graph_manager import GraphManager
        
        with patch('ForceGraph3D') as mock_graph:
            mock_graph.side_effect = Exception("WebGL not supported")
            
            manager = GraphManager("#test-container")
            
            with pytest.raises(Exception) as exc_info:
                manager.initialize()
            
            assert "WebGL not supported" in str(exc_info.value)


class TestGraphDataManagement:
    """Test graph data loading and management"""

    def test_graph_manager_loads_empty_data_successfully(self):
        """GraphManager should handle empty graph data"""
        from src.presentation.web.static.js.graph_manager import GraphManager
        
        manager = GraphManager("#test-container")
        manager.initialize()
        
        empty_data = {"nodes": [], "links": []}
        result = manager.load_graph_data(empty_data)
        
        assert result == True
        assert manager.get_node_count() == 0
        assert manager.get_link_count() == 0

    def test_graph_manager_validates_graph_data_structure(self):
        """GraphManager should validate incoming graph data structure"""
        from src.presentation.web.static.js.graph_manager import GraphManager
        
        manager = GraphManager("#test-container")
        manager.initialize()
        
        invalid_data = {"invalid": "structure"}
        
        with pytest.raises(ValueError) as exc_info:
            manager.load_graph_data(invalid_data)
        
        assert "Invalid graph data structure" in str(exc_info.value)

    def test_graph_manager_loads_sample_node_data(self):
        """GraphManager should load basic node data correctly"""
        from src.presentation.web.static.js.graph_manager import GraphManager
        
        sample_data = {
            "nodes": [
                {"id": "person1", "name": "Alice", "type": "person", "messageCount": 45},
                {"id": "topic1", "name": "AI/ML", "type": "topic", "activityLevel": 0.8}
            ],
            "links": [
                {"source": "person1", "target": "topic1", "strength": 0.7}
            ]
        }
        
        manager = GraphManager("#test-container")
        manager.initialize()
        manager.load_graph_data(sample_data)
        
        assert manager.get_node_count() == 2
        assert manager.get_link_count() == 1


class TestGraphVisualization:
    """Test 3D visualization and rendering"""

    def test_graph_manager_applies_node_styling(self):
        """GraphManager should apply different styling for person vs topic nodes"""
        from src.presentation.web.static.js.graph_manager import GraphManager
        
        manager = GraphManager("#test-container")
        manager.initialize()
        
        # Node styling functions should be configured
        assert manager.graph.nodeColor is not None
        assert manager.graph.nodeVal is not None  # Size based on activity
        
        # Test person node styling
        person_node = {"id": "p1", "type": "person", "messageCount": 20}
        color = manager.get_node_color(person_node)
        size = manager.get_node_size(person_node)
        
        assert color is not None
        assert size > 0

    def test_graph_manager_configures_camera_controls(self):
        """GraphManager should configure smooth camera controls"""
        from src.presentation.web.static.js.graph_manager import GraphManager
        
        manager = GraphManager("#test-container")
        manager.initialize()
        
        # Camera control configuration
        assert manager.graph.controlType() == 'orbit'  # Orbit controls
        assert manager.graph.enableZoom() == True
        assert manager.graph.enablePan() == True

    def test_graph_manager_enables_node_interactions(self):
        """GraphManager should enable hover and click interactions"""
        from src.presentation.web.static.js.graph_manager import GraphManager
        
        manager = GraphManager("#test-container")
        manager.initialize()
        
        # Event handlers should be configured
        assert manager.graph.onNodeHover is not None
        assert manager.graph.onNodeClick is not None


class TestPerformanceRequirements:
    """Test performance-related functionality"""

    def test_graph_manager_monitors_fps(self):
        """GraphManager should monitor rendering FPS"""
        from src.presentation.web.static.js.graph_manager import GraphManager
        
        manager = GraphManager("#test-container")
        manager.initialize()
        
        # FPS monitoring should be available
        assert hasattr(manager, 'get_current_fps')
        assert hasattr(manager, 'get_average_fps')

    def test_graph_manager_handles_large_datasets_gracefully(self):
        """GraphManager should handle datasets with 200+ nodes"""
        from src.presentation.web.static.js.graph_manager import GraphManager
        
        # Generate large dataset
        large_data = {
            "nodes": [{"id": f"node_{i}", "type": "person"} for i in range(200)],
            "links": [{"source": f"node_{i}", "target": f"node_{i+1}"} for i in range(199)]
        }
        
        manager = GraphManager("#test-container")
        manager.initialize()
        result = manager.load_graph_data(large_data)
        
        assert result == True
        assert manager.get_node_count() == 200


class TestErrorHandling:
    """Test error handling and edge cases"""

    def test_graph_manager_handles_missing_container(self):
        """GraphManager should fail gracefully when container doesn't exist"""
        from src.presentation.web.static.js.graph_manager import GraphManager
        
        manager = GraphManager("#nonexistent-container")
        
        with pytest.raises(Exception) as exc_info:
            manager.initialize()
        
        assert "Container not found" in str(exc_info.value)

    def test_graph_manager_handles_webgl_not_supported(self):
        """GraphManager should detect and handle WebGL unavailability"""
        from src.presentation.web.static.js.graph_manager import GraphManager
        
        with patch('window.WebGLRenderingContext', None):
            manager = GraphManager("#test-container")
            
            with pytest.raises(Exception) as exc_info:
                manager.initialize()
            
            assert "WebGL not supported" in str(exc_info.value)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])