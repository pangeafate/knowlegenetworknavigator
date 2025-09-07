"""
Graph API Routes for 3D Visualization (Refactored)

Provides REST endpoints for graph data, search, and statistics.
Now follows clean architecture with proper dependency injection.
Uses Application Services layer instead of directly accessing infrastructure.
"""

from flask import Blueprint, request, jsonify, render_template
from typing import Dict, List, Any, Optional
import logging

# Import from Application layer (follows clean architecture)
from src.application.services.graph_query_service import GraphQueryService
from src.application.interfaces.graph_service import GraphService

logger = logging.getLogger(__name__)

# Dependency injection container (will be initialized by Flask app)
_graph_service: Optional[GraphService] = None

# Create Blueprint for graph routes
graph_bp = Blueprint('graph', __name__)


def initialize_graph_routes(graph_service: GraphService):
    """
    Initialize routes with injected dependencies.
    
    This function should be called by the Flask app factory to inject
    the configured graph service following dependency inversion principle.
    """
    global _graph_service
    _graph_service = graph_service


@graph_bp.route('/graph')
def graph_visualization():
    """Serve the main 3D graph visualization page."""
    try:
        return render_template('graph.html')
    except Exception as e:
        logger.error(f"Error serving graph page: {e}")
        return f"Error loading visualization: {str(e)}", 500


@graph_bp.route('/api/graph')
def get_graph():
    """
    Get graph data for 3D visualization - main endpoint.
    Returns direct graph data format (nodes and links) for frontend consumption.
    Different from /api/graph/data which includes metadata wrapper.
    """
    if _graph_service is None:
        return jsonify({
            'error': 'Graph service not initialized',
            'message': 'Dependency injection not properly configured'
        }), 500
    
    try:
        # Extract and validate query parameters (same as get_graph_data)
        node_type = request.args.get('node_type')
        
        # Validate node_type if provided
        if node_type and node_type not in ['person', 'topic', 'message']:
            return jsonify({
                'error': 'Invalid node_type',
                'message': f'node_type must be one of: person, topic, message. Got: {node_type}',
                'valid_values': ['person', 'topic', 'message']
            }), 400
        
        # Parse and validate limit
        limit_str = request.args.get('limit')
        limit = None
        if limit_str:
            try:
                limit = int(limit_str)
                if limit < 0:
                    return jsonify({
                        'error': 'Invalid limit',
                        'message': 'limit must be a positive integer',
                        'provided': limit_str
                    }), 400
                if limit > 1000:  # Reasonable upper bound
                    return jsonify({
                        'error': 'Invalid limit', 
                        'message': 'limit cannot exceed 1000',
                        'provided': limit_str
                    }), 400
            except ValueError:
                return jsonify({
                    'error': 'Invalid limit',
                    'message': 'limit must be an integer',
                    'provided': limit_str
                }), 400
        
        # Parse and validate min_message_count
        min_msg_str = request.args.get('min_message_count')
        min_message_count = None
        if min_msg_str:
            try:
                min_message_count = int(min_msg_str)
                if min_message_count < 0:
                    return jsonify({
                        'error': 'Invalid min_message_count',
                        'message': 'min_message_count must be a positive integer',
                        'provided': min_msg_str
                    }), 400
            except ValueError:
                return jsonify({
                    'error': 'Invalid min_message_count',
                    'message': 'min_message_count must be an integer',
                    'provided': min_msg_str
                }), 400
        
        # Delegate to application service
        result = _graph_service.get_graph_data(
            node_type=node_type,
            limit=limit,
            min_message_count=min_message_count
        )
        
        # Extract just the graph data for direct consumption
        if result.get('success') and 'data' in result:
            graph_data = result['data']
            # Ensure we have the expected structure
            if 'nodes' in graph_data and 'links' in graph_data:
                return jsonify(graph_data)
        
        # Fallback: return empty graph structure
        return jsonify({
            'nodes': [],
            'links': []
        })
        
    except Exception as e:
        logger.error(f"Error fetching graph data: {e}")
        return jsonify({
            'error': 'Failed to fetch graph data',
            'message': str(e)
        }), 500


@graph_bp.route('/api/graph/data')
def get_graph_data():
    """
    Primary endpoint for graph visualization data.
    
    Query Parameters:
        - node_type: Optional filter ('person', 'topic') 
        - limit: Maximum nodes to return
        - min_message_count: Filter persons by message count
        
    Returns:
        JSON with graph nodes, links, and metadata including data source info
    """
    if _graph_service is None:
        return jsonify({
            'error': 'Graph service not initialized',
            'message': 'Dependency injection not properly configured'
        }), 500
    
    try:
        # Extract and validate query parameters
        node_type = request.args.get('node_type')
        
        # Validate node_type if provided
        if node_type and node_type not in ['person', 'topic', 'message']:
            return jsonify({
                'error': 'Invalid node_type',
                'message': f'node_type must be one of: person, topic, message. Got: {node_type}',
                'valid_values': ['person', 'topic', 'message']
            }), 400
        
        # Parse and validate limit
        limit_str = request.args.get('limit')
        limit = None
        if limit_str:
            try:
                limit = int(limit_str)
                if limit < 0:
                    return jsonify({
                        'error': 'Invalid limit',
                        'message': 'limit must be a positive integer',
                        'provided': limit_str
                    }), 400
                if limit > 1000:  # Reasonable upper bound
                    return jsonify({
                        'error': 'Invalid limit', 
                        'message': 'limit cannot exceed 1000',
                        'provided': limit_str
                    }), 400
            except ValueError:
                return jsonify({
                    'error': 'Invalid limit',
                    'message': 'limit must be an integer',
                    'provided': limit_str
                }), 400
        
        # Parse and validate min_message_count
        min_msg_str = request.args.get('min_message_count')
        min_message_count = None
        if min_msg_str:
            try:
                min_message_count = int(min_msg_str)
                if min_message_count < 0:
                    return jsonify({
                        'error': 'Invalid min_message_count',
                        'message': 'min_message_count must be a positive integer',
                        'provided': min_msg_str
                    }), 400
            except ValueError:
                return jsonify({
                    'error': 'Invalid min_message_count',
                    'message': 'min_message_count must be an integer',
                    'provided': min_msg_str
                }), 400
        
        # Delegate to application service
        result = _graph_service.get_graph_data(
            node_type=node_type,
            limit=limit,
            min_message_count=min_message_count
        )
        
        # Log the request with enhanced logger if available
        try:
            from src.application.utils import get_enhanced_logger
            from src.application.utils.data_source import DataSource
            enhanced_logger = get_enhanced_logger(__name__)
            
            # Create proper DataSource object
            data_source = DataSource(
                type='real' if result.get('success') else 'fallback',
                location='graph_service',
                confidence=1.0 if result.get('success') else 0.5
            )
            
            enhanced_logger.log_web_response(
                endpoint='/api/graph/data',
                response_data=result,
                data_source=data_source,
                performance_ms=result.get('metadata', {}).get('performance', {}).get('duration_ms', 0.0)
            )
        except ImportError:
            pass  # Enhanced logger not available
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error fetching graph data: {e}")
        return jsonify({
            'error': 'Failed to fetch graph data',
            'message': str(e)
        }), 500


@graph_bp.route('/api/graph/search')
def search_graph():
    """
    Search the knowledge graph.
    
    Query Parameters:
        - q: Search query string
        - type: Search type ('person', 'topic', 'message', 'all') 
        - limit: Maximum results (default: 10)
        
    Returns:
        JSON with search results and metadata
    """
    if _graph_service is None:
        return jsonify({'error': 'Graph service not initialized'}), 500
    
    try:
        query = request.args.get('q', '').strip()
        search_type = request.args.get('type', 'all')
        limit = request.args.get('limit', 10, type=int)
        
        if not query:
            return jsonify({
                'error': 'Query parameter required',
                'message': 'Please provide a search query using ?q=...'
            }), 400
        
        # Delegate to application service
        result = _graph_service.search_graph(
            query=query,
            search_type=search_type,
            limit=limit
        )
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error searching graph: {e}")
        return jsonify({
            'error': 'Search failed',
            'message': str(e)
        }), 500


@graph_bp.route('/api/graph/statistics')
def get_graph_statistics():
    """
    Get overall graph statistics.
    
    Returns:
        JSON with node counts, relationship counts, and graph metrics
    """
    if _graph_service is None:
        return jsonify({'error': 'Graph service not initialized'}), 500
    
    try:
        result = _graph_service.get_graph_statistics()
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error fetching statistics: {e}")
        return jsonify({
            'error': 'Failed to fetch statistics', 
            'message': str(e)
        }), 500