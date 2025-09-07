"""
Reality Check: MCP Integration Tests

Tests that EXPOSE the gap between existing test claims and actual application behavior.

OBJECTIVE: Prove that existing unit tests for Neo4j client pass (they should) while 
real MCP tools are unavailable when running the app (this should fail).

This test demonstrates that unit tests create FALSE CONFIDENCE about MCP integration.
"""
import pytest
import requests
import subprocess
import sys
from pathlib import Path
from typing import Dict, Any, List
import logging

from src.infrastructure.adapters.neo4j_graph_service import Neo4jGraphService

# Configure logging to capture service warnings
logging.basicConfig(level=logging.WARNING)


class TestMCPIntegrationReality:
    """Reality checks that expose the gap between test claims and actual functionality."""
    
    @pytest.fixture
    def base_url(self):
        """Base URL for the running Flask application."""
        return "http://localhost:5002"
    
    @pytest.fixture
    def app_is_running(self, base_url):
        """Verify the Flask app is running before tests."""
        try:
            response = requests.get(f"{base_url}/", timeout=5)
            assert response.status_code in [200, 302], f"App not responding correctly: {response.status_code}"
            return True
        except Exception as e:
            pytest.skip(f"Flask app not running at {base_url}: {e}")
    
    def test_existing_unit_tests_pass_with_mocks(self):
        """
        BASELINE TEST: Prove existing unit tests pass because they use mocks.
        
        This test runs the actual unit test file and proves it passes.
        The unit tests should pass because they mock the MCP calls.
        """
        # Run the existing unit test for Neo4j service
        test_file = "test/unit/infrastructure/adapters/test_neo4j_graph_service.py"
        result = subprocess.run([
            sys.executable, "-m", "pytest", 
            test_file, 
            "-v", 
            "--tb=short"
        ], 
        capture_output=True, 
        text=True,
        cwd=Path(__file__).parent.parent.parent.parent
        )
        
        # Assert the unit tests pass
        assert result.returncode == 0, f"Unit tests failed unexpectedly:\n{result.stdout}\n{result.stderr}"
        
        # Verify specific test methods ran and passed
        assert "test_get_persons_with_stats_success PASSED" in result.stdout
        assert "test_get_topics_with_stats_success PASSED" in result.stdout
        assert "test_get_persons_fallback_to_mock_data PASSED" in result.stdout
        
        print("\n✅ BASELINE CONFIRMED: Unit tests pass because they use mocks")
        print(f"Unit test output:\n{result.stdout}")
    
    def test_mcp_tools_not_available_in_reality(self):
        """
        REALITY CHECK: Prove MCP tools are NOT available when running the service.
        
        This test directly instantiates the service and verifies it falls back to mock data
        because the MCP tools import fails.
        """
        service = Neo4jGraphService()
        
        # Capture log messages to verify fallback warnings
        with pytest.raises(ImportError):
            # Try to import MCP tools directly - this should fail
            from main import mcp__neo4j_database__read_neo4j_cypher
            
        # The service should return mock data, not real data
        persons = service.get_persons_with_stats()
        topics = service.get_topics_with_stats()
        relationships = service.get_relationships_with_stats()
        stats = service.get_graph_statistics()
        
        # Verify we get the exact mock data (proving MCP isn't working)
        assert len(persons) == 3
        assert persons[0]['id'] == 'person1'
        assert persons[0]['name'] == 'Alice'
        assert persons[0]['message_count'] == 45
        
        assert len(topics) == 2
        assert topics[0]['id'] == 'topic1' 
        assert topics[0]['name'] == 'Machine Learning'
        
        # Stats should match mock values exactly
        assert stats['totalNodes'] == 7
        assert stats['personNodes'] == 3
        assert stats['topicNodes'] == 2
        
        print("\n❌ REALITY EXPOSED: Service uses mock data because MCP tools unavailable")
        print(f"Persons returned: {len(persons)} (mock data)")
        print(f"Topics returned: {len(topics)} (mock data)")
        print(f"Stats: {stats} (mock data)")
    
    def test_live_web_endpoints_return_mock_data(self, app_is_running, base_url):
        """
        REALITY CHECK: Prove live web endpoints return mock data, not real Neo4j data.
        
        This tests the actual running Flask application to show it serves mock data.
        """
        # Test graph data endpoint
        response = requests.get(f"{base_url}/api/graph/data")
        assert response.status_code == 200
        
        graph_data = response.json()
        
        # Verify we get mock data structure
        assert 'nodes' in graph_data
        assert 'links' in graph_data
        
        nodes = graph_data['nodes']
        links = graph_data['links']
        
        # Check for mock data signatures
        person_nodes = [n for n in nodes if n.get('group') == 1]  # Person nodes
        topic_nodes = [n for n in nodes if n.get('group') == 2]   # Topic nodes
        
        # Should find the mock persons and topics
        alice_found = any(n.get('id') == 'person1' or 'Alice' in str(n.get('name', '')) for n in person_nodes)
        ml_topic_found = any('Machine Learning' in str(n.get('name', '')) for n in topic_nodes)
        
        assert alice_found, f"Mock person 'Alice' not found in nodes: {person_nodes}"
        assert ml_topic_found, f"Mock topic 'Machine Learning' not found in nodes: {topic_nodes}"
        
        # Test stats endpoint
        stats_response = requests.get(f"{base_url}/api/graph/stats")
        assert stats_response.status_code == 200
        
        stats = stats_response.json()
        
        # These should match the mock statistics exactly
        assert stats['totalNodes'] == 7
        assert stats['personNodes'] == 3
        assert stats['topicNodes'] == 2
        assert stats['avgConnections'] == 1.3
        
        print(f"\n❌ LIVE APP EXPOSED: Web endpoints serve mock data")
        print(f"Graph nodes: {len(nodes)} (contains mock data)")
        print(f"Stats: {stats} (exact mock values)")
    
    def test_unit_tests_claim_to_test_mcp_but_dont(self):
        """
        DOCUMENTATION TEST: Prove unit tests claim to test MCP integration but don't.
        
        This examines the unit test file to show it has tests named as if they test
        MCP functionality, but they actually mock it completely.
        """
        test_file_path = Path(__file__).parent.parent.parent / "unit/infrastructure/adapters/test_neo4j_graph_service.py"
        
        with open(test_file_path, 'r') as f:
            test_content = f.read()
        
        # Find test methods that claim to test MCP functionality
        misleading_tests = []
        
        lines = test_content.split('\n')
        current_test = None
        
        for i, line in enumerate(lines):
            if line.strip().startswith('def test_'):
                current_test = line.strip().split('def ')[1].split('(')[0]
            
            # Look for tests that patch MCP calls (meaning they don't actually test MCP)
            if current_test and 'mcp__neo4j_database__read_neo4j_cypher' in line and 'patch' in line:
                misleading_tests.append({
                    'test_name': current_test,
                    'line_number': i + 1,
                    'mocking_line': line.strip()
                })
        
        # Assert we found tests that mock MCP calls
        assert len(misleading_tests) > 0, "No tests found that mock MCP calls"
        
        # These tests claim to test Neo4j functionality but actually mock it
        mcp_related_tests = [t for t in misleading_tests if any(keyword in t['test_name'] for keyword in ['person', 'topic', 'neo4j', 'cypher'])]
        
        assert len(mcp_related_tests) > 0, "No MCP-related tests found that use mocks"
        
        print(f"\n📋 TEST ANALYSIS: Found {len(mcp_related_tests)} tests that mock MCP integration:")
        for test in mcp_related_tests:
            print(f"  - {test['test_name']} (line {test['line_number']})")
            print(f"    Mocks: {test['mocking_line']}")
        
        print("\n❌ CONCLUSION: These tests claim to verify Neo4j functionality but mock all MCP calls")
    
    def test_gap_summary_mcp_integration(self):
        """
        SUMMARY TEST: Document the complete gap between test claims and reality.
        """
        gaps = {
            "unit_tests_pass": "✅ Unit tests pass because they mock MCP calls",
            "mcp_tools_missing": "❌ MCP tools not available in runtime environment", 
            "service_uses_fallback": "❌ Neo4jGraphService falls back to hardcoded mock data",
            "web_endpoints_serve_mock": "❌ Live Flask app serves mock data, not real Neo4j data",
            "no_real_integration_tests": "❌ No tests verify actual MCP tool availability",
            "false_confidence": "❌ Tests create false confidence about MCP integration"
        }
        
        print("\n🔍 MCP INTEGRATION REALITY GAP SUMMARY:")
        print("=" * 60)
        for gap, description in gaps.items():
            print(f"{description}")
        
        print("\n📊 IMPACT:")
        print("- Unit tests: 100% pass rate (using mocks)")
        print("- Real MCP integration: 0% functional (ImportError)")
        print("- Production behavior: Serves mock data only")
        print("- Test coverage gap: MCP tool availability not tested")
        
        # This assertion will always pass, but serves as documentation
        assert True, "This test documents the reality gap in MCP integration"


if __name__ == "__main__":
    # Run this file directly to see the reality checks
    pytest.main([__file__, "-v", "-s"])