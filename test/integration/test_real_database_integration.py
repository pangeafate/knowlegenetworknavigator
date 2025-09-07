"""
Integration Test: Real Database Data vs Mock Data
Following GL-TDD.md principles - RED phase (failing test first)

This test verifies that the visualization uses REAL database data 
from Neo4j and Qdrant instead of mock/hardcoded data.
"""

import pytest
import requests
import json
from typing import Dict, Any, List


class TestRealDatabaseIntegration:
    """Test suite to verify real database integration"""

    @pytest.fixture
    def base_url(self) -> str:
        """Base URL for the Flask application"""
        return "http://localhost:5001"
    
    @pytest.fixture
    def api_headers(self) -> Dict[str, str]:
        """Standard API headers"""
        return {
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

    def test_graph_data_from_real_neo4j_not_mock(self, base_url: str, api_headers: Dict[str, str]):
        """
        RED PHASE: This test should FAIL initially because mock data is being used
        
        Test verifies that /api/graph/data returns real Neo4j data, not mock data.
        Mock data characteristics:
        - Fixed node IDs like 'person_1', 'person_2', 'topic_1'
        - Hardcoded names like 'Alice Johnson', 'Bob Smith'
        - Predictable message counts (5, 8, 12)
        """
        response = requests.get(f"{base_url}/api/graph/data", headers=api_headers)
        
        assert response.status_code == 200, f"API should be accessible, got {response.status_code}"
        
        data = response.json()
        assert "nodes" in data, "Response should contain nodes array"
        assert "links" in data, "Response should contain links array"
        assert len(data["nodes"]) > 0, "Should have at least one node"
        
        # Check for mock data patterns (these should NOT exist in real data)
        mock_indicators = [
            'person_1', 'person_2', 'person_3',  # Mock person IDs
            'topic_1', 'topic_2',                 # Mock topic IDs  
            'Alice Johnson', 'Bob Smith',         # Mock names
            'Charlie Wilson'
        ]
        
        nodes = data["nodes"]
        for node in nodes:
            node_id = node.get("id", "")
            node_name = node.get("name", "")
            
            # FAIL if mock data patterns are found
            assert node_id not in mock_indicators, f"Found mock node ID: {node_id}"
            assert node_name not in mock_indicators, f"Found mock node name: {node_name}"
        
        # Verify real database characteristics
        self._verify_real_database_structure(data)

    def test_search_uses_real_qdrant_not_mock(self, base_url: str, api_headers: Dict[str, str]):
        """
        RED PHASE: This test should FAIL initially because mock search is being used
        
        Test verifies that search functionality uses real Qdrant vector search,
        not mock search results.
        """
        search_payload = {
            "query": "technology discussion",
            "searchType": "semantic",
            "limit": 10
        }
        
        response = requests.post(
            f"{base_url}/api/graph/search", 
            headers=api_headers,
            json=search_payload
        )
        
        assert response.status_code == 200, f"Search API should be accessible, got {response.status_code}"
        
        results = response.json()
        assert "results" in results, "Search response should contain results array"
        
        # Check for mock search patterns (these should NOT exist in real search)
        mock_search_patterns = [
            "Mock person discussing technology",
            "Sample topic about innovation", 
            "Generated search result"
        ]
        
        if len(results["results"]) > 0:
            for result in results["results"]:
                description = result.get("description", "")
                name = result.get("name", "")
                
                # FAIL if mock search patterns are found  
                for mock_pattern in mock_search_patterns:
                    assert mock_pattern not in description, f"Found mock search pattern: {mock_pattern}"
                    assert mock_pattern not in name, f"Found mock search pattern in name: {mock_pattern}"

    def test_node_details_from_real_database(self, base_url: str, api_headers: Dict[str, str]):
        """
        RED PHASE: This test should FAIL initially because mock node details are used
        
        Test verifies that node detail endpoints return real database information.
        """
        # First get available nodes
        response = requests.get(f"{base_url}/api/graph/data", headers=api_headers)
        data = response.json()
        
        if len(data["nodes"]) > 0:
            node_id = data["nodes"][0]["id"]
            
            # Get node details
            detail_response = requests.get(
                f"{base_url}/api/graph/nodes/{node_id}", 
                headers=api_headers
            )
            
            if detail_response.status_code == 200:
                details = detail_response.json()
                
                # Verify this is not mock data
                assert "mock" not in str(details).lower(), "Node details should not contain mock data"
                assert "sample" not in str(details).lower(), "Node details should not contain sample data"
                assert "generated" not in str(details).lower(), "Node details should not contain generated data"

    def _verify_real_database_structure(self, data: Dict[str, Any]) -> None:
        """
        Helper method to verify real database data characteristics
        """
        nodes = data["nodes"]
        links = data["links"]
        
        # Real database should have more dynamic characteristics
        node_types = set(node.get("type") for node in nodes)
        assert len(node_types) > 0, "Should have at least one node type"
        
        # Verify node structure matches database schema
        for node in nodes[:3]:  # Check first 3 nodes
            assert "id" in node, "Node should have ID"
            assert "name" in node, "Node should have name" 
            assert "type" in node, "Node should have type"
            
            # Type should be from database schema (person, topic, message)
            assert node["type"] in ["person", "topic", "message"], f"Invalid node type: {node['type']}"
        
        # Verify links structure
        for link in links[:3]:  # Check first 3 links
            assert "source" in link, "Link should have source"
            assert "target" in link, "Link should have target"

    def test_database_connection_status(self, base_url: str):
        """
        Verify that real databases (Neo4j and Qdrant) are accessible
        """
        # This test checks if databases are actually running and accessible
        # If this fails, the mock data fallback might be justified
        
        # Try to get stats which should query real databases
        response = requests.get(f"{base_url}/api/graph/stats")
        
        if response.status_code == 200:
            stats = response.json()
            
            # Real database stats should have more detailed information
            assert "nodeCount" in stats or "totalNodes" in stats, "Stats should include node count"
            assert "linkCount" in stats or "totalLinks" in stats, "Stats should include link count"
            
            # Real stats should not have round numbers typical of mock data
            node_count = stats.get("nodeCount", stats.get("totalNodes", 0))
            if node_count > 0:
                # Mock data typically uses round numbers (5, 10, 15)
                # Real data is more likely to be irregular
                assert node_count != 5, "Suspicious round number - likely mock data"
                assert node_count != 10, "Suspicious round number - likely mock data"
                assert node_count != 15, "Suspicious round number - likely mock data"