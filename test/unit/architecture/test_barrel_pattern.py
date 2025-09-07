"""
Tests for Barrel Pattern Implementation.

Validates that clean imports work across all architectural layers
following GL-RDD barrel pattern guidelines.
"""
import pytest


class TestBarrelPatternImports:
    """Test suite for validating barrel pattern compliance."""
    
    def test_domain_layer_exports(self):
        """Test that domain layer exports work cleanly."""
        # Test individual imports
        from src.domain import Message, Person, ChatSession, MessageType
        
        # Verify classes are importable
        assert Message is not None
        assert Person is not None  
        assert ChatSession is not None
        assert MessageType is not None
        
        # Test bulk import
        import src.domain as domain
        assert hasattr(domain, 'Message')
        assert hasattr(domain, 'Person')
        assert hasattr(domain, 'ChatSession')
        assert hasattr(domain, 'MessageType')
    
    def test_application_layer_exports(self):
        """Test that application layer exports work cleanly."""
        # Test service imports
        from src.application import GraphQueryService, HTMLParsingService
        from src.application import GraphService
        from src.application import get_enhanced_logger, DataSource, PerformanceMetrics
        
        # Verify imports work
        assert GraphQueryService is not None
        assert HTMLParsingService is not None
        assert GraphService is not None
        assert get_enhanced_logger is not None
        assert DataSource is not None
        assert PerformanceMetrics is not None
    
    def test_infrastructure_layer_exports(self):
        """Test that infrastructure layer exports work cleanly."""
        # Test adapter imports
        from src.infrastructure import Neo4jGraphService, FileGraphService, GraphDataAdapter
        from src.infrastructure import TelegramHtmlParser
        
        # Verify imports work
        assert Neo4jGraphService is not None
        assert FileGraphService is not None
        assert GraphDataAdapter is not None
        assert TelegramHtmlParser is not None
    
    def test_presentation_layer_exports(self):
        """Test that presentation layer exports work cleanly."""
        # Test web app import
        from src.presentation import create_app, cli_main
        
        # Verify imports work
        assert create_app is not None
        assert cli_main is not None
    
    def test_clean_cross_layer_imports(self):
        """Test that cross-layer imports work through barrel pattern."""
        # This simulates how a main.py would import everything cleanly
        from src.domain import Message
        from src.application import GraphQueryService
        from src.infrastructure import Neo4jGraphService
        from src.presentation import create_app
        
        # Verify all layers can be imported together
        assert Message is not None
        assert GraphQueryService is not None
        assert Neo4jGraphService is not None
        assert create_app is not None
    
    def test_no_deep_imports_needed(self):
        """Test that deep imports are no longer necessary."""
        # OLD WAY (should still work but not needed):
        # from src.domain.entities.message import Message
        
        # NEW WAY (clean barrel imports):
        from src.domain import Message
        from src.application import GraphService
        from src.infrastructure import GraphDataAdapter
        
        assert Message is not None
        assert GraphService is not None
        assert GraphDataAdapter is not None
    
    def test_all_declarations_complete(self):
        """Test that __all__ declarations include all exported symbols."""
        import src.domain
        import src.application  
        import src.infrastructure
        import src.presentation
        
        # Check that __all__ is defined in each package
        assert hasattr(src.domain, '__all__')
        assert hasattr(src.application, '__all__')
        assert hasattr(src.infrastructure, '__all__')
        assert hasattr(src.presentation, '__all__')
        
        # Check that __all__ contains expected items
        assert 'Message' in src.domain.__all__
        assert 'GraphQueryService' in src.application.__all__
        assert 'Neo4jGraphService' in src.infrastructure.__all__
        assert 'create_app' in src.presentation.__all__