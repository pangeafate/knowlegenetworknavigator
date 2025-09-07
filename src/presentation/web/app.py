"""
Flask Application Factory

Creates Flask app with proper dependency injection following clean architecture.
Now injects Application Services instead of directly instantiating infrastructure.
"""
from flask import Flask, render_template, redirect, url_for
from typing import Optional
import logging

from src.application.services.html_parsing_service import HTMLParsingService
from .stats_service import StatsService
from .database_routes import database_bp

# Clean Architecture: Import from Application layer
from src.application.services.dependency_container import configure_dependencies, get_container
from .graph_routes_refactored import graph_bp, initialize_graph_routes

# Infrastructure imports (only for dependency injection setup)
from src.infrastructure.adapters.neo4j_graph_service import Neo4jGraphService
from src.infrastructure.adapters.file_graph_service import FileGraphService
from src.infrastructure.adapters.graph_data_adapter import GraphDataAdapter
from src.infrastructure.databases.neo4j.direct_neo4j_data_access import initialize_neo4j_client

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_app(parsing_service: Optional[HTMLParsingService] = None) -> Flask:
    """
    Create Flask application with proper dependency injection.
    
    Args:
        parsing_service: Optional parsing service for dependency injection
        
    Returns:
        Configured Flask app with clean architecture
    """
    app = Flask(__name__)
    stats_service = StatsService(parsing_service)
    
    # Initialize Neo4j client for database explorer
    try:
        initialize_neo4j_client()
        logger.info("Neo4j client initialized successfully")
    except Exception as e:
        logger.warning(f"Neo4j client initialization failed: {e}")
    
    # Configure dependency injection (Infrastructure → Application)
    try:
        _configure_application_dependencies()
        logger.info("Application dependencies configured successfully")
    except Exception as e:
        logger.error(f"Failed to configure dependencies: {e}")
        # Continue with partial functionality
    
    # Register blueprints
    app.register_blueprint(graph_bp)
    app.register_blueprint(database_bp)
    
    @app.route('/')
    def home():
        """Display parsing statistics (main demonstration page)."""
        try:
            stats = stats_service.get_demo_statistics()
            return render_template('index.html', stats=stats)
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            return f"Error loading statistics: {str(e)}", 500
    
    @app.route('/stats')
    def statistics():
        """Display parsing statistics (alias for home)."""
        return home()
    
    @app.route('/graph')
    def graph_redirect():
        """Redirect to 3D graph visualization."""
        return redirect(url_for('graph.graph_visualization'))
    
    return app


def _configure_application_dependencies() -> None:
    """
    Configure application layer dependencies with infrastructure implementations.
    
    This follows clean architecture by injecting infrastructure into application,
    not the other way around.
    """
    # Instantiate infrastructure services (only here, not in routes)
    neo4j_service = Neo4jGraphService()
    file_service = FileGraphService()
    data_adapter = GraphDataAdapter()
    
    # Configure application services with dependency injection
    configure_dependencies(
        neo4j_service=neo4j_service,
        file_service=file_service,
        data_adapter=data_adapter
    )
    
    # Initialize presentation layer with application services
    container = get_container()
    graph_service = container.get_graph_service()
    
    if graph_service:
        initialize_graph_routes(graph_service)
        logger.info("Graph routes initialized with injected services")
    else:
        logger.error("Graph service not available - routes will return errors")


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5001)