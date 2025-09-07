"""Database explorer routes for browsing Neo4j content"""

from flask import Blueprint, render_template, request, jsonify
from typing import Optional, Dict, Any, List
import logging
from src.application.services.database_explorer_service import DatabaseExplorerService

# Create blueprint for database explorer routes
database_bp = Blueprint('database', __name__)
logger = logging.getLogger(__name__)

# Initialize service
db_explorer_service = DatabaseExplorerService()


@database_bp.route('/database')
def database_explorer():
    """Database explorer page for browsing Neo4j content"""
    logger.info("Database explorer page requested")
    return render_template('database_explorer.html')


@database_bp.route('/api/database/stats')
def get_database_statistics():
    """Get database statistics"""
    try:
        stats = db_explorer_service.get_database_statistics()
        logger.info(f"Database statistics retrieved: {stats}")
        return jsonify(stats)
    except Exception as e:
        logger.error(f"Error retrieving database statistics: {e}")
        return jsonify({'error': 'Failed to retrieve statistics'}), 500


@database_bp.route('/api/database/persons')
def get_persons_paginated():
    """Get paginated person records"""
    try:
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 10))
        
        result = db_explorer_service.get_persons_paginated(page=page, limit=limit)
        logger.info(f"Retrieved {len(result.get('records', []))} person records for page {page}")
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error retrieving persons: {e}")
        return jsonify({'error': 'Failed to retrieve persons'}), 500


@database_bp.route('/api/database/messages')
def get_messages_paginated():
    """Get paginated message records"""
    try:
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 5))
        
        result = db_explorer_service.get_messages_paginated(page=page, limit=limit)
        logger.info(f"Retrieved {len(result.get('records', []))} message records for page {page}")
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error retrieving messages: {e}")
        return jsonify({'error': 'Failed to retrieve messages'}), 500


@database_bp.route('/api/database/search')
def search_database_content():
    """Search database content"""
    try:
        query = request.args.get('q', '')
        search_type = request.args.get('type', 'all')
        
        response = db_explorer_service.search_database_content(query=query, search_type=search_type)
        logger.info(f"Search performed for query: {query}, found {response.get('total_found', 0)} results")
        return jsonify(response)
        
    except Exception as e:
        logger.error(f"Error performing search: {e}")
        return jsonify({'error': 'Search failed'}), 500


@database_bp.route('/api/database/relationships')
def get_relationships_paginated():
    """Get paginated relationship records"""
    try:
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 10))
        
        result = db_explorer_service.get_relationships_paginated(page=page, limit=limit)
        logger.info(f"Retrieved {len(result.get('records', []))} relationship records for page {page}")
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error retrieving relationships: {e}")
        return jsonify({'error': 'Failed to retrieve relationships'}), 500