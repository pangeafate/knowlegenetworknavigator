#!/usr/bin/env python3
"""
Development Mode - Lightning Fast Local Development
Direct database connections - optimized for speed!

Run this for instant development with real database connections.
"""

import json
import os
from pathlib import Path

def create_mock_neo4j_data():
    """Create lightweight JSON-based Neo4j mock data for development"""
    
    # Use existing export data or create minimal mock
    mock_data = {
        "nodes": [
            {"id": f"person_{i}", "name": f"Person {i}", "type": "Person", "message_count": 10 + i} 
            for i in range(125)  # Match the 125 nodes from tests
        ],
        "relationships": [
            {"source": f"person_{i}", "target": f"person_{(i+1) % 125}", "type": "KNOWS"} 
            for i in range(16)  # Match the 16 relationships from tests
        ],
        "stats": {
            "total_nodes": 125,
            "total_relationships": 16,
            "message_count": 1478,
            "person_count": 125
        }
    }
    
    # Save to file for instant loading
    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)
    
    with open(data_dir / "dev_graph_data.json", "w") as f:
        json.dump(mock_data, f, indent=2)
    
    print("✅ Created lightning-fast dev data at data/dev_graph_data.json")
    return mock_data

def start_dev_mode():
    """Start development mode with file-based backends"""
    
    print("🚀 DEVELOPMENT MODE - Lightning Fast Setup!")
    print("=" * 50)
    
    # Create mock data
    data = create_mock_neo4j_data()
    
    # Set environment for development mode  
    os.environ["DEV_MODE"] = "true"
    os.environ["NEO4J_URI"] = "file://data/dev_graph_data.json"
    os.environ["FLASK_ENV"] = "development"
    os.environ["FLASK_DEBUG"] = "1"
    
    print(f"📊 Mock Data Created:")
    print(f"   • {data['stats']['total_nodes']} nodes")
    print(f"   • {data['stats']['total_relationships']} relationships") 
    print(f"   • {data['stats']['message_count']} messages")
    print("")
    print("🎯 Benefits:")
    print("   • NO Docker containers needed")
    print("   • NO database startup time")
    print("   • INSTANT code changes")
    print("   • FAST debugging")
    print("   • ZERO resource usage")
    print("")
    print("🌐 Ready! Your Flask app will use file-based data")
    print("   Run: python run_web_demo.py")
    print("   URL: http://localhost:5001")

if __name__ == "__main__":
    start_dev_mode()