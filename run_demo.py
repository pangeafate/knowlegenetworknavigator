#!/usr/bin/env python3
"""
Simple Flask App Runner for Development
Creates a minimal Flask app to demonstrate the 3D graph visualization.
"""

import os
import sys
import json
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from flask import Flask, render_template, jsonify, request
import logging
from src.presentation.web.stats_service import StatsService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__, template_folder='src/presentation/web/templates', static_folder='src/presentation/web/static')

def load_dev_data():
    """Load development data from file-based backend."""
    try:
        data_file = Path("data/dev_graph_data.json")
        if data_file.exists():
            with open(data_file, "r") as f:
                return json.load(f)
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
    """API endpoint to provide graph data for 3D visualization."""
    try:
        data = load_dev_data()
        
        # Transform data for 3D force graph
        response_data = {
            "success": True,
            "data": {
                "nodes": data.get("nodes", []),
                "links": data.get("links", [])
            },
            "metadata": {
                "data_source": {
                    "type": "dev_mode",
                    "location": "file://data/dev_graph_data.json",
                    "confidence": 0.8
                },
                "performance": {
                    "total_duration_ms": 5.0,
                    "transform_duration_ms": 1.0
                }
            }
        }
        
        logger.info(f"Serving graph data: {len(response_data['data']['nodes'])} nodes, {len(response_data['data']['links'])} links")
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"Error serving graph data: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "data": {"nodes": [], "links": []}
        }), 500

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

if __name__ == '__main__':
    logger.info("🚀 Starting Knowledge Network Navigator Demo")
    logger.info("🌐 3D Graph Visualization will be available at: http://localhost:5001")
    logger.info("📊 Using file-based development data (no databases required)")
    
    app.run(debug=True, host='0.0.0.0', port=5001)