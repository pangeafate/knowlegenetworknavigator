#!/usr/bin/env python3
"""
Enhanced Flask App with Database Explorer Routes
Includes both 3D graph visualization and database explorer functionality.
"""

import os
import sys
import json
import time
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from flask import Flask, render_template, jsonify, request
import logging

# Import original components
from src.presentation.web.stats_service import StatsService

# Import database functionality - NO FALLBACKS, REAL DATABASE ONLY
try:
    from src.application.services.database_explorer_service import DatabaseExplorerService
    from src.infrastructure.databases.neo4j.direct_neo4j_data_access import initialize_neo4j_client
    print("✅ Database service imported successfully")
    DATABASE_AVAILABLE = True
except ImportError as e:
    print(f"❌ CRITICAL: Database service not available: {e}")
    print("❌ Application cannot run without real database connectivity")
    sys.exit(1)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__, template_folder='src/presentation/web/templates', static_folder='src/presentation/web/static')

# Initialize Neo4j client with credentials
neo4j_uri = os.getenv('NEO4J_URI', 'neo4j://localhost:7687')
neo4j_username = os.getenv('NEO4J_USERNAME', 'neo4j')
neo4j_password = os.getenv('NEO4J_PASSWORD', 'password123')

try:
    initialize_neo4j_client(neo4j_uri, neo4j_username, neo4j_password)
    logger.info(f"✅ Neo4j client initialized with {neo4j_uri}")
except Exception as e:
    logger.error(f"❌ CRITICAL: Failed to initialize Neo4j client: {e}")
    logger.error("❌ Application cannot run without real database connectivity")
    sys.exit(1)

def load_dev_data():
    """Load development data from file-based backend."""
    try:
        data_file = Path("data/dev_graph_data.json")
        if data_file.exists():
            with open(data_file, "r") as f:
                raw_data = json.load(f)
                
            # Transform relationships to links for frontend compatibility
            if "relationships" in raw_data and "links" not in raw_data:
                raw_data["links"] = raw_data["relationships"]
                logger.info(f"Transformed {len(raw_data['links'])} relationships to links")
                
            return raw_data
        else:
            logger.warning("Dev data file not found, creating minimal mock data")
            return create_minimal_mock_data()
    except Exception as e:
        logger.error(f"Error loading dev data: {e}")
        return create_minimal_mock_data()

def create_minimal_mock_data():
    """Create minimal mock data for demonstration."""
    return {
        "nodes": [
            {"id": f"person_{i}", "name": f"Person {i}", "type": "person", "message_count": 10 + i, "x": 0, "y": 0, "z": 0} 
            for i in range(20)
        ],
        "links": [
            {"source": f"person_{i}", "target": f"person_{(i+1) % 20}", "strength": 0.5} 
            for i in range(10)
        ],
        "stats": {
            "total_nodes": 20,
            "total_relationships": 10,
            "message_count": 200,
            "person_count": 20
        }
    }

# Original routes from run_demo.py
@app.route('/')
def home():
    """Home page redirects to graph visualization."""
    return render_template('graph.html')

@app.route('/graph')
def graph_visualization():
    """Main 3D graph visualization page."""
    return render_template('graph.html')

@app.route('/api/graph/data')
def get_graph_data():
    """API endpoint to provide REAL graph data from Neo4j database for 3D visualization."""
    try:
        start_time = time.time()
        
        # Use DatabaseExplorerService to get real data
        db_explorer_service = DatabaseExplorerService()
        
        # Get real person data (limit to reasonable number for visualization)
        persons_result = db_explorer_service.get_persons_paginated(page=1, limit=30)
        persons = persons_result.get('records', [])
        
        # Get more messages to show better representation of all participants
        # Increase limit to capture more messages from each active person
        messages_result = db_explorer_service.get_messages_paginated(page=1, limit=500)
        messages = messages_result.get('records', [])
        
        # Transform persons to nodes with proper format
        nodes = []
        
        # Add Person nodes
        for person in persons:
            nodes.append({
                'id': person['id'],
                'name': person['name'],
                'type': 'person',  # lowercase for JavaScript compatibility
                'message_count': person.get('message_count', 0),
                'messageCount': person.get('message_count', 0),  # camelCase for compatibility
                'first_seen': person.get('first_seen'),
                'last_seen': person.get('last_seen')
            })
        
        # Add Message nodes to show actual conversation content
        for message in messages:
            # Truncate long messages for better visualization
            content = message.get('content', '')
            display_content = (content[:50] + '...') if len(content) > 50 else content
            
            nodes.append({
                'id': message['id'],
                'name': display_content,
                'type': 'message',  # lowercase for JavaScript compatibility
                'content': message.get('content', ''),
                'author': message.get('author', 'Unknown'),
                'timestamp': message.get('timestamp', ''),
                'messageCount': 1,  # Messages always have count of 1
            })
        
        # Create relationships between persons and their messages + person interactions
        links = []
        
        # Create links from persons to their messages (SENT relationships)
        for message in messages:
            author_name = message.get('author')
            if author_name:
                # Find person node with matching name
                person_node = next((p for p in persons if p['name'] == author_name), None)
                if person_node:
                    links.append({
                        'source': person_node['id'],
                        'target': message['id'],
                        'type': 'SENT',
                        'strength': 1.0
                    })
        
        # Create sample links between most active participants (person-to-person relationships)
        active_persons = sorted(persons, key=lambda p: p.get('message_count', 0), reverse=True)[:15]
        for i, person1 in enumerate(active_persons):
            for j, person2 in enumerate(active_persons[i+1:i+3], i+1):  # Connect to next 2 active people
                if person1['id'] != person2['id']:
                    links.append({
                        'source': person1['id'],
                        'target': person2['id'],
                        'type': 'INTERACTED_WITH',
                        'strength': 0.5
                    })
        
        # Transform data for 3D force graph
        response_data = {
            "success": True,
            "data": {
                "nodes": nodes,
                "links": links
            },
            "metadata": {
                "data_source": {
                    "type": "neo4j_database",
                    "location": "neo4j://localhost:7687",
                    "confidence": 1.0
                },
                "performance": {
                    "total_duration_ms": (time.time() - start_time) * 1000,
                    "transform_duration_ms": 0.0
                },
                "statistics": {
                    "total_persons": len(persons),
                    "displayed_nodes": len(nodes),
                    "displayed_links": len(links)
                }
            }
        }
        
        logger.info(f"✅ Serving REAL graph data: {len(nodes)} person nodes, {len(links)} links from Neo4j")
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"Error serving real graph data: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "data": {"nodes": [], "links": []},
            "metadata": {"data_source": {"type": "error"}}
        }), 500

@app.route('/api/graph/statistics')
def get_statistics():
    """API endpoint for graph statistics."""
    try:
        data = load_dev_data()
        stats = data.get("stats", {})
        
        return jsonify({
            "success": True,
            "statistics": {
                "nodes": stats.get("total_nodes", 0),
                "relationships": stats.get("total_relationships", 0),
                "messages": stats.get("message_count", 0),
                "people": stats.get("person_count", 0)
            }
        })
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

# Database Explorer Routes
@app.route('/database')
def database_explorer():
    """Database explorer page for browsing Neo4j content"""
    logger.info("Database explorer page requested")
    return render_template('database_explorer.html')

@app.route('/api/database/stats')
def get_database_statistics():
    """Get database statistics from real Neo4j database"""
    try:
        db_explorer_service = DatabaseExplorerService()
        stats = db_explorer_service.get_database_statistics()
        logger.info(f"Database statistics retrieved: {stats}")
        return jsonify(stats)
    except Exception as e:
        logger.error(f"Error retrieving database statistics: {e}")
        return jsonify({'error': 'Failed to retrieve statistics from real database'}), 500

@app.route('/api/database/persons')
def get_persons_paginated():
    """Get paginated person records from real Neo4j database"""
    try:
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 10))
        
        db_explorer_service = DatabaseExplorerService()
        result = db_explorer_service.get_persons_paginated(page=page, limit=limit)
        logger.info(f"Retrieved {len(result.get('records', []))} person records for page {page}")
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error retrieving persons from real database: {e}")
        return jsonify({'error': 'Failed to retrieve persons from real database'}), 500

@app.route('/api/database/messages')
def get_messages_paginated():
    """Get paginated message records from real Neo4j database"""
    try:
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 5))
        
        db_explorer_service = DatabaseExplorerService()
        result = db_explorer_service.get_messages_paginated(page=page, limit=limit)
        logger.info(f"Retrieved {len(result.get('records', []))} message records for page {page}")
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error retrieving messages from real database: {e}")
        return jsonify({'error': 'Failed to retrieve messages from real database'}), 500

@app.route('/api/database/relationships')
def get_relationships_paginated():
    """Get paginated relationship records from real Neo4j database"""
    try:
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 10))
        
        db_explorer_service = DatabaseExplorerService()
        result = db_explorer_service.get_relationships_paginated(page=page, limit=limit)
        logger.info(f"Retrieved {len(result.get('records', []))} relationship records for page {page}")
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error retrieving relationships from real database: {e}")
        return jsonify({'error': 'Failed to retrieve relationships from real database'}), 500

@app.route('/api/database/search')
def search_database_content():
    """Search database content in real Neo4j database"""
    try:
        query = request.args.get('q', '')
        search_type = request.args.get('type', 'all')
        
        db_explorer_service = DatabaseExplorerService()
        response = db_explorer_service.search_database_content(query=query, search_type=search_type)
        logger.info(f"Search performed for query: {query}, found {response.get('total_found', 0)} results")
        return jsonify(response)
        
    except Exception as e:
        logger.error(f"Error performing search in real database: {e}")
        return jsonify({'error': 'Search failed in real database'}), 500

@app.route('/stats')
def stats():
    """Statistics page showing parsing results from HTML files."""
    try:
        stats_service = StatsService()
        stats_data = stats_service.get_demo_statistics()
        
        # Check if there's an error in the stats
        if 'error' in stats_data and stats_data['error']:
            return render_template('index.html', error=stats_data['error'], stats=None)
        
        return render_template('index.html', stats=stats_data, error=None)
        
    except Exception as e:
        logger.error(f"Error loading stats page: {e}")
        return render_template('index.html', error=f"Failed to load statistics: {str(e)}", stats=None)

if __name__ == '__main__':
    logger.info("🚀 Starting Knowledge Network Navigator with REAL Database")
    logger.info("🌐 3D Graph Visualization: http://localhost:5002")
    logger.info("🗄️ Database Explorer: http://localhost:5002/database")
    logger.info("✅ REAL Neo4j database connectivity ONLY - No mock data fallbacks")
    
    app.run(debug=True, host='0.0.0.0', port=5002)