"""
Contract tests for Database Services → Web API interface.

Tests ensure that graph data from Neo4j database services matches
the format expected by Flask web endpoints and frontend visualization,
preventing integration breaks through explicit schema validation.

Following TDD principles with failing tests first.
"""
import json
import pytest
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime

from jsonschema import validate, ValidationError
from test.utils.builders import MessageBuilder


class TestDatabaseApiContract:
    """Contract tests between Database Services and Web API."""
    
    @pytest.fixture
    def graph_visualization_schema(self) -> Dict[str, Any]:
        """Load graph visualization JSON schema."""
        schema_path = Path(__file__).parent / "schemas" / "graph_visualization_schema.json"
        with open(schema_path, 'r') as f:
            return json.load(f)
    
    @pytest.fixture
    def sample_graph_data(self) -> Dict[str, Any]:
        """Sample graph data that should comply with contract."""
        return {
            "nodes": [
                {
                    "id": "msg_123",
                    "label": "Hello world message",
                    "type": "message",
                    "metadata": {
                        "author": "John Doe",
                        "timestamp": "2024-01-15T10:30:00Z",
                        "content": "Hello world"
                    }
                },
                {
                    "id": "person_456", 
                    "label": "John Doe",
                    "type": "person",
                    "metadata": {
                        "message_count": 42
                    }
                }
            ],
            "edges": [
                {
                    "source": "person_456",
                    "target": "msg_123", 
                    "relationship": "SENT",
                    "weight": 1.0
                }
            ],
            "metadata": {
                "total_nodes": 2,
                "total_edges": 1,
                "node_types": {"message": 1, "person": 1},
                "generated_at": "2024-01-15T10:30:00Z"
            }
        }

    def test_graph_data_complies_with_schema(self, sample_graph_data, graph_visualization_schema):
        """FAILING TEST: Ensure graph data matches web API contract schema."""
        # Act & Assert
        # This should initially pass with our sample data
        validate(instance=sample_graph_data, schema=graph_visualization_schema)

    def test_neo4j_query_result_to_graph_format_contract(self):
        """FAILING TEST: Verify Neo4j results can convert to graph visualization format."""
        # Arrange - simulate Neo4j query result format
        mock_neo4j_result = {
            "records": [
                {
                    "node": {
                        "id": "msg_123",
                        "labels": ["Message"],
                        "properties": {
                            "content": "Hello world",
                            "author": "John Doe",
                            "timestamp": "2024-01-15T10:30:00Z"
                        }
                    },
                    "relationships": [
                        {
                            "type": "SENT",
                            "start_node": "person_456",
                            "end_node": "msg_123",
                            "properties": {"weight": 1.0}
                        }
                    ]
                }
            ]
        }
        
        # Act - convert to graph visualization format
        # This conversion logic doesn't exist yet - test should fail
        try:
            graph_data = self.convert_neo4j_to_graph_format(mock_neo4j_result)
            
            # Assert - verify converted data has required structure
            assert "nodes" in graph_data
            assert "edges" in graph_data
            assert "metadata" in graph_data
            
            # Verify node structure
            for node in graph_data["nodes"]:
                assert "id" in node
                assert "label" in node
                assert "type" in node
                
        except (AttributeError, NotImplementedError) as e:
            pytest.fail(f"Neo4j to graph format conversion not implemented: {e}")

    def convert_neo4j_to_graph_format(self, neo4j_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Convert Neo4j query result to graph visualization format.
        
        This method doesn't exist yet - will cause test to fail initially.
        """
        raise NotImplementedError("Neo4j to graph format conversion not implemented")

    def test_api_response_serialization_contract(self, sample_graph_data, graph_visualization_schema):
        """FAILING TEST: Verify graph data serializes correctly for JSON API response."""
        # Act - serialize to JSON (simulate Flask response)
        try:
            json_string = json.dumps(sample_graph_data)
            deserialized = json.loads(json_string)
            
            # Assert - verify deserialized data still complies with schema
            validate(instance=deserialized, schema=graph_visualization_schema)
            
            # Verify JSON serialization preserves types
            assert isinstance(deserialized["metadata"]["total_nodes"], int)
            assert isinstance(deserialized["edges"][0]["weight"], float)
            
        except (TypeError, ValueError) as e:
            pytest.fail(f"Graph data not JSON serializable: {e}")

    def test_statistics_calculation_contract(self):
        """FAILING TEST: Verify statistics calculations match API endpoint expectations.""" 
        # Arrange - simulate database statistics query result
        mock_stats_result = {
            "total_messages": 1000,
            "total_authors": 25,
            "date_range": {
                "start": "2024-01-01T00:00:00Z",
                "end": "2024-01-15T23:59:59Z"  
            },
            "top_authors": [
                {"name": "John Doe", "message_count": 150},
                {"name": "Jane Smith", "message_count": 120}
            ]
        }
        
        # Act - convert to API response format
        api_stats = self.format_statistics_for_api(mock_stats_result)
        
        # Assert - verify API statistics have expected structure
        required_fields = ["total_messages", "total_authors", "date_range", "top_authors"]
        for field in required_fields:
            assert field in api_stats, f"Missing required statistics field: {field}"
        
        # Verify data types for frontend consumption
        assert isinstance(api_stats["total_messages"], int)
        assert isinstance(api_stats["total_authors"], int)
        assert isinstance(api_stats["top_authors"], list)

    def format_statistics_for_api(self, db_stats: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format database statistics for API response.
        
        This method doesn't exist yet - will cause test to fail initially.
        """
        raise NotImplementedError("Statistics formatting not implemented")

    def test_error_response_contract_consistency(self):
        """FAILING TEST: Verify error responses follow consistent API contract."""
        # Arrange - simulate different error scenarios
        database_error = {"error": "Database connection failed", "code": "DB_ERROR"}
        validation_error = {"error": "Invalid query parameters", "code": "VALIDATION_ERROR"}
        not_found_error = {"error": "Resource not found", "code": "NOT_FOUND"}
        
        errors = [database_error, validation_error, not_found_error]
        
        # Act & Assert - all errors should follow same contract
        for error in errors:
            assert "error" in error, "Error response missing 'error' field"
            assert "code" in error, "Error response missing 'code' field"
            assert isinstance(error["error"], str), "Error message must be string"
            assert isinstance(error["code"], str), "Error code must be string"
            assert error["error"].strip(), "Error message cannot be empty"
            assert error["code"].strip(), "Error code cannot be empty"

    def test_graph_node_type_contract_compliance(self, sample_graph_data, graph_visualization_schema):
        """FAILING TEST: Verify all node types are supported by visualization."""
        # Act & Assert
        validate(instance=sample_graph_data, schema=graph_visualization_schema)
        
        # Verify node types are from allowed set
        allowed_types = {"message", "person", "thread"}
        for node in sample_graph_data["nodes"]:
            assert node["type"] in allowed_types, f"Unsupported node type: {node['type']}"

    def test_bidirectional_database_api_contract(self, sample_graph_data):
        """FAILING TEST: Test database→API→frontend data flow consistency."""
        # Arrange - simulate database query result
        db_result = {
            "nodes": [
                {"id": "msg_123", "type": "Message", "properties": {"content": "Hello", "author": "John"}}
            ],
            "relationships": [
                {"type": "SENT", "start": "person_456", "end": "msg_123", "weight": 1.0}
            ]
        }
        
        # Act - convert through the pipeline: database → API → frontend
        try:
            # Step 1: Database → API format
            api_format = self.convert_db_to_api_format(db_result)
            
            # Step 2: API → Frontend format (JSON serialization)
            json_string = json.dumps(api_format)
            frontend_format = json.loads(json_string)
            
            # Assert - verify data consistency through pipeline
            assert api_format["metadata"]["total_nodes"] == len(api_format["nodes"])
            assert frontend_format["metadata"]["total_nodes"] == len(frontend_format["nodes"])
            
        except (NotImplementedError, KeyError, TypeError) as e:
            pytest.fail(f"Bidirectional contract not implemented: {e}")

    def convert_db_to_api_format(self, db_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Convert database result to API format.
        
        This method doesn't exist yet - will cause test to fail initially.
        """
        raise NotImplementedError("Database to API format conversion not implemented")

    def test_contract_violation_detection_actionable_errors(self, graph_visualization_schema):
        """Test that contract violations produce clear, actionable error messages."""
        # Arrange - create graph data with multiple violations
        invalid_graph_data = {
            "nodes": [
                {
                    "id": "",  # Empty ID - violation
                    "label": "Valid label",
                    "type": "invalid_type"  # Invalid type - violation
                }
            ],
            "edges": [
                {
                    "source": "valid_id",
                    "target": "",  # Empty target - violation
                    "relationship": "SENT",
                    "weight": -1  # Negative weight - violation
                }
            ],
            "metadata": {
                "total_nodes": "not_a_number"  # Wrong type - violation
                # Missing required total_edges field - violation
            }
        }
        
        # Act & Assert
        with pytest.raises(ValidationError) as exc_info:
            validate(instance=invalid_graph_data, schema=graph_visualization_schema)
        
        # Verify error message is actionable
        error_msg = str(exc_info.value).lower()
        assert any(keyword in error_msg for keyword in [
            "minlength", "enum", "minimum", "type", "required"
        ]), f"Error message not actionable: {exc_info.value}"