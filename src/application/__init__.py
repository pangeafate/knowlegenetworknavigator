"""
Application Layer Public API.

Exports application services, interfaces, and utilities.
Following the barrel pattern for clean imports and dependency injection.
"""

# Application services
from .services.graph_query_service import GraphQueryService
from .services.html_parsing_service import HTMLParsingService
from .services.dependency_container import get_container, configure_dependencies

# Application interfaces
from .interfaces.graph_service import GraphService

# Utility exports
from .utils import get_enhanced_logger, DataSource, PerformanceMetrics

__all__ = [
    # Services
    'GraphQueryService',
    'HTMLParsingService',
    'get_container',
    'configure_dependencies',
    
    # Interfaces
    'GraphService',
    
    # Utilities
    'get_enhanced_logger',
    'DataSource', 
    'PerformanceMetrics'
]