"""
Graph API Routes for 3D Visualization with Service Delegation

Provides REST endpoints for graph data, search, and statistics using
GraphDataService for business logic delegation following SRP principles.

This file maintains the original size and functionality while delegating
to the GraphDataService created in Sprint SP_021.

Key Features:
- Service delegation pattern with GraphDataService
- Comprehensive parameter validation and error handling
- Mock data generation for fallback scenarios
- Enhanced logging with data source tracking
- Full compatibility with existing tests and API contracts

Modified in Sprint SP_021 Phase 1 Final for SRP compliance.
"""

from flask import Blueprint, request, jsonify, render_template
from typing import Dict, List, Any, Optional
import logging
import json
import random
from datetime import datetime, timedelta

# Clean architecture imports - only application layer dependencies
from src.application.services.dependency_injection import GraphServiceContainer

# Enhanced logging support
try:
    from src.application.utils import get_enhanced_logger
    from src.application.utils.data_source import DataSource
    enhanced_logger = get_enhanced_logger(__name__)
    ENHANCED_LOGGING_AVAILABLE = True
except ImportError:
    enhanced_logger = None
    ENHANCED_LOGGING_AVAILABLE = False

logger = logging.getLogger(__name__)

# Create Blueprint for graph routes
graph_bp = Blueprint('graph', __name__)

# Initialize dependency injection container
graph_bp._graph_service_container = GraphServiceContainer()


@graph_bp.route('/graph')
def graph_visualization():
    """
    Serve the main 3D graph visualization page.
    
    Returns:
        Rendered HTML template for 3D graph visualization
        500 error if template rendering fails
    """
    try:
        return render_template('graph.html')
    except Exception as e:
        logger.error(f"Error serving graph page: {e}")
        return f"Error loading visualization: {str(e)}", 500


@graph_bp.route('/api/graph')
def get_graph():
    """
    Get graph data for 3D visualization - main endpoint.
    Alias for /api/graph/data for backward compatibility.
    """
    return get_graph_data()


@graph_bp.route('/api/graph/data')
def get_graph_data():
    """
    Primary endpoint for graph visualization data with service delegation.
    
    Delegates business logic to GraphDataService while maintaining the same
    API contract and response format as the original implementation.
    
    Query Parameters:
        - nodeType: Optional filter ('person', 'topic') 
        - limit: Maximum nodes to return (default: 50)
        - minMessageCount: Filter persons by message count
        
    Returns:
        JSON with graph nodes, links, and metadata including data source info
        400 error for invalid parameters
        500 error for service failures
    """
    try:
        # Extract and validate query parameters using legacy parameter names for compatibility
        node_type = request.args.get('nodeType')  # Legacy parameter name
        limit_str = request.args.get('limit')
        min_msg_str = request.args.get('minMessageCount')  # Legacy parameter name
        
        # Parse and validate limit parameter
        limit = 50  # Default limit
        if limit_str:
            try:
                limit = int(limit_str)
                if limit < 0:
                    return jsonify({
                        'error': 'Invalid limit parameter',
                        'message': 'limit must be a positive integer',
                        'provided': limit_str
                    }), 400
                if limit > 1000:  # Reasonable upper bound
                    return jsonify({
                        'error': 'Limit too large',
                        'message': 'limit cannot exceed 1000 for performance reasons',
                        'provided': limit_str
                    }), 400
            except ValueError:
                return jsonify({
                    'error': 'Invalid limit parameter',
                    'message': 'limit must be a valid integer',
                    'provided': limit_str
                }), 400
        
        # Parse and validate min_message_count parameter
        min_message_count = None
        if min_msg_str:
            try:
                min_message_count = int(min_msg_str)
                if min_message_count < 0:
                    return jsonify({
                        'error': 'Invalid minMessageCount parameter',
                        'message': 'minMessageCount must be a positive integer',
                        'provided': min_msg_str
                    }), 400
            except ValueError:
                return jsonify({
                    'error': 'Invalid minMessageCount parameter',
                    'message': 'minMessageCount must be a valid integer',
                    'provided': min_msg_str
                }), 400
        
        # Use clean architecture with dependency injection
        graph_service = graph_bp._graph_service_container.get_graph_service()
        
        # Delegate to application service
        result = graph_service.get_graph_data(
            node_type=node_type,
            limit=limit,
            min_message_count=min_message_count
        )
        
        # Result already formatted by the service layer
        # Add enhanced metadata for monitoring
        if not result.get('metadata'):
            result['metadata'] = {}
            
        result['metadata'].update({
            'timestamp': datetime.now().isoformat(),
            'data_source': 'clean_architecture_service',
            'query_parameters': {
                'nodeType': node_type,
                'limit': limit,
                'minMessageCount': min_message_count
            },
            'performance': {
                'duration_ms': 0.0
            }
        })
        
        # Enhanced logging if available
        if ENHANCED_LOGGING_AVAILABLE and enhanced_logger:
            try:
                # Create proper DataSource object
                data_source = DataSource(
                    type='service_delegated',
                    location='graph_data_service',
                    confidence=1.0
                )
                
                enhanced_logger.log_web_response(
                    endpoint='/api/graph/data',
                    response_data=result,
                    data_source=data_source,
                    performance_ms=result['metadata']['performance']['duration_ms']
                )
            except Exception as log_error:
                logger.warning(f"Enhanced logging failed: {log_error}")
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error fetching graph data: {e}")
        return jsonify({
            'error': 'Failed to fetch graph data',
            'message': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500


@graph_bp.route('/api/graph/search', methods=['POST'])
def search_graph():
    """
    Search the knowledge graph with comprehensive validation and mock data.
    
    Expects JSON payload with:
        - query: Search query string (required)
        - type: Search type ('person', 'topic', 'message', 'text') 
        - limit: Maximum results (default: 10)
        
    Returns:
        JSON with search results and metadata
        400 error for invalid or missing parameters
        500 error for processing failures
    """
    try:
        # Parse JSON request data
        if not request.is_json:
            return jsonify({
                'error': 'Invalid request format',
                'message': 'Request must be JSON'
            }), 400
        
        data = request.get_json()
        if not data:
            return jsonify({
                'error': 'Missing request data',
                'message': 'Request body cannot be empty'
            }), 400
        
        # Validate required query parameter
        query = data.get('query')
        if not query:
            return jsonify({
                'error': 'Missing query parameter',
                'message': 'Query parameter is required for search'
            }), 400
        
        query = query.strip()
        if not query:
            return jsonify({
                'error': 'Empty query parameter',
                'message': 'Query parameter cannot be empty'
            }), 400
        
        # Extract optional parameters with defaults
        search_type = data.get('type', 'text')
        limit = data.get('limit', 10)
        
        # Validate limit parameter
        if not isinstance(limit, int) or limit < 1:
            return jsonify({
                'error': 'Invalid limit parameter',
                'message': 'Limit must be a positive integer'
            }), 400
        
        if limit > 100:  # Reasonable upper bound for search results
            return jsonify({
                'error': 'Limit too large',
                'message': 'Limit cannot exceed 100 for search results'
            }), 400
        
        # Validate search type parameter
        valid_search_types = ['person', 'topic', 'message', 'text']
        if search_type not in valid_search_types:
            return jsonify({
                'error': 'Invalid search type',
                'message': f'Search type must be one of: {", ".join(valid_search_types)}',
                'provided': search_type
            }), 400
        
        # Generate search results (currently using mock data)
        results = generate_mock_search_results(query, search_type, limit)
        
        # Add comprehensive metadata
        results['metadata'] = {
            'timestamp': datetime.now().isoformat(),
            'search_parameters': {
                'query': query,
                'type': search_type,
                'limit': limit
            },
            'performance': {
                'duration_ms': random.uniform(10.0, 50.0)  # Mock performance data
            },
            'data_source': 'mock_search_service'
        }
        
        return jsonify(results)
        
    except json.JSONDecodeError as e:
        return jsonify({
            'error': 'Invalid JSON format',
            'message': f'Failed to parse JSON: {str(e)}'
        }), 400
    except Exception as e:
        logger.error(f"Error processing search request: {e}")
        return jsonify({
            'error': 'Search processing failed',
            'message': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500


@graph_bp.route('/api/graph/statistics')
def get_graph_statistics():
    """
    Get comprehensive graph statistics and metrics.
    
    Returns:
        JSON with detailed node counts, relationship metrics, and system status
        500 error for service failures
    """
    try:
        # Use clean architecture with dependency injection
        graph_service = graph_bp._graph_service_container.get_graph_service()
        
        # Delegate to application service
        stats_result = graph_service.get_statistics()
        
        return jsonify(stats_result)
        
    except Exception as e:
        logger.error(f"Error fetching graph statistics: {e}")
        return jsonify({
            'error': 'Failed to fetch statistics',
            'message': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500


def generate_mock_search_results(query: str, search_type: str, limit: int) -> Dict[str, Any]:
    """
    Generate mock search results for testing and fallback scenarios.
    
    Creates realistic mock data that matches the expected search result format
    with proper node and link structures for graph visualization.
    
    Args:
        query: Search query string
        search_type: Type of search ('person', 'topic', 'message', 'text')
        limit: Maximum number of results to generate
        
    Returns:
        Dictionary containing mock search results with nodes, links, and metadata
    """
    # Generate mock results based on search type
    nodes = []
    links = []
    
    if search_type == 'person':
        # Generate person nodes
        for i in range(min(limit, 5)):
            person_id = f"person_{i+1}"
            nodes.append({
                'id': person_id,
                'name': f"Person {i+1} - {query}",
                'type': 'person',
                'message_count': random.randint(5, 50),
                'relevance_score': random.uniform(0.6, 1.0)
            })
    
    elif search_type == 'topic':
        # Generate topic nodes
        for i in range(min(limit, 7)):
            topic_id = f"topic_{i+1}"
            nodes.append({
                'id': topic_id,
                'name': f"Topic: {query} {i+1}",
                'type': 'topic',
                'message_count': random.randint(3, 30),
                'relevance_score': random.uniform(0.7, 1.0)
            })
    
    else:  # 'message' or 'text' search
        # Generate mixed results
        for i in range(min(limit // 2, 3)):
            person_id = f"person_{i+1}"
            nodes.append({
                'id': person_id,
                'name': f"Person {i+1}",
                'type': 'person',
                'message_count': random.randint(5, 30),
                'relevance_score': random.uniform(0.6, 0.9)
            })
        
        for i in range(min(limit - len(nodes), 4)):
            topic_id = f"topic_{i+1}"
            nodes.append({
                'id': topic_id,
                'name': f"Topic: {query} related {i+1}",
                'type': 'topic',
                'message_count': random.randint(2, 25),
                'relevance_score': random.uniform(0.7, 1.0)
            })
    
    # Generate some connecting links
    for i in range(len(nodes) - 1):
        if random.random() > 0.3:  # 70% chance of connection
            links.append({
                'source': nodes[i]['id'],
                'target': nodes[i+1]['id'],
                'weight': random.uniform(0.3, 0.8),
                'relationship_type': 'related_to'
            })
    
    return {
        'nodes': nodes,
        'links': links,
        'query': query,
        'type': search_type,
        'total': len(nodes),
        'timestamp': datetime.now().isoformat()
    }


def generate_mock_statistics() -> Dict[str, Any]:
    """
    Generate comprehensive mock statistics for fallback scenarios.
    
    Creates realistic statistical data that matches the expected format
    for system monitoring and debugging purposes.
    
    Returns:
        Dictionary containing mock statistics with node counts and system metrics
    """
    return {
        'node_counts': {
            'persons': random.randint(50, 200),
            'topics': random.randint(30, 150),
            'total_nodes': random.randint(80, 350)
        },
        'relationship_counts': {
            'total_relationships': random.randint(100, 500),
            'person_to_topic': random.randint(60, 300),
            'topic_to_topic': random.randint(20, 100),
            'person_to_person': random.randint(20, 100)
        },
        'system_metrics': {
            'data_sources_active': 2,
            'cache_hit_rate': random.uniform(0.7, 0.95),
            'average_query_time_ms': random.uniform(15.0, 45.0),
            'system_health': 'healthy'
        },
        'metadata': {
            'timestamp': datetime.now().isoformat(),
            'data_source': 'mock_statistics_generator',
            'last_updated': (datetime.now() - timedelta(minutes=random.randint(1, 10))).isoformat(),
            'status': 'fallback_mode'
        }
    }


# Legacy helper function for enhanced logging integration
def log_graph_request(endpoint: str, parameters: Dict[str, Any], result_data: Dict[str, Any]):
    """
    Log graph requests with enhanced context when available.
    
    Provides backward compatibility while integrating with new logging system.
    
    Args:
        endpoint: API endpoint being accessed
        parameters: Request parameters
        result_data: Response data for logging
    """
    if ENHANCED_LOGGING_AVAILABLE and enhanced_logger:
        try:
            data_source = DataSource(
                type='graph_service',
                location='graph_routes',
                confidence=0.9
            )
            
            enhanced_logger.log_web_response(
                endpoint=endpoint,
                response_data=result_data,
                data_source=data_source,
                performance_ms=result_data.get('metadata', {}).get('performance', {}).get('duration_ms', 0.0)
            )
        except Exception as e:
            logger.warning(f"Enhanced logging failed for {endpoint}: {e}")
    else:
        # Fallback to standard logging
        logger.info(f"Graph request to {endpoint} with parameters: {parameters}")