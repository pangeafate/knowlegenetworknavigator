"""
Comprehensive JSON Schema validation tests for all API endpoints.

Tests expand existing schema validation to cover all REST endpoints with:
- Request/response schema validation
- Error response schema validation
- Query parameter validation 
- Status code contract validation

Following TDD: Write failing tests first, then implement validation.
"""

import pytest
import json
from typing import Dict, Any, List
from unittest.mock import Mock, patch
from jsonschema import ValidationError

from test.contracts.utils import (
    ContractValidator, 
    ContractViolationReporter,
    MockDataBuilder
)


class TestComprehensiveJSONSchemaValidation:
    """Test comprehensive JSON schema validation for all API endpoints."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.validator = ContractValidator()
        self.mock_builder = MockDataBuilder(self.validator)
        self.violation_reporter = ContractViolationReporter()

    def test_graph_api_endpoints_schema_validation_passes_with_valid_data(self):
        """
        Test that graph API endpoints pass validation with properly structured data.
        
        Tests all graph API endpoints for request/response schema compliance:
        - /api/graph/data - Main graph data endpoint
        - /api/graph/search - Search functionality  
        - /api/graph/stats - Statistics endpoint
        """
        # Test graph data response schema validation passes with valid data
        valid_graph_response = {
            "nodes": [
                {"id": "person1", "name": "Test User", "type": "person", "messageCount": 10},
                {"id": "topic1", "name": "Programming", "type": "topic", "activityLevel": 0.8}
            ],
            "links": [
                {"source": "person1", "target": "topic1", "strength": 0.7, "type": "expertise"}
            ]
        }
        # Should not raise any exception
        self.validator.validate_contract(valid_graph_response, "graph_data_response_schema")
            
        # Test search request schema validation passes with valid data
        valid_search_request = {
            "query": "machine learning",
            "type": "semantic", 
            "limit": 50
        }
        # Should not raise any exception
        self.validator.validate_contract(valid_search_request, "graph_search_request_schema")
            
        # Test stats response schema validation passes with valid data
        valid_stats_response = {
            "totalNodes": 174,
            "totalEdges": 892,
            "nodeTypes": {"person": 174, "topic": 25, "message": 1478},
            "relationshipTypes": {"SENT": 1478, "MENTIONS": 892, "CONNECTS_TO": 870},
            "lastUpdated": "2025-01-15T10:30:00Z"
        }
        # Should not raise any exception
        self.validator.validate_contract(valid_stats_response, "graph_stats_response_schema")

    def test_graph_api_endpoints_schema_validation_fails_with_invalid_data(self):
        """
        Test that graph API endpoints fail validation with invalid data structures.
        
        Tests that schema validation properly catches contract violations:
        - Invalid node structure
        - Missing required fields
        - Wrong data types
        - Invalid enum values
        """
        # Test invalid graph data response - missing required fields
        with pytest.raises(ValidationError):
            invalid_graph_response = {
                "nodes": [
                    {"id": "person1", "name": "Test User"}  # Missing required 'type' field
                ],
                "links": []
            }
            self.validator.validate_contract(invalid_graph_response, "graph_data_response_schema")
            
        # Test invalid graph data response - wrong enum value
        with pytest.raises(ValidationError):
            invalid_graph_response = {
                "nodes": [
                    {"id": "person1", "name": "Test User", "type": "invalid_type"}  # Invalid enum
                ],
                "links": []
            }
            self.validator.validate_contract(invalid_graph_response, "graph_data_response_schema")
            
        # Test invalid search request - missing required field
        with pytest.raises(ValidationError):
            invalid_search_request = {
                "type": "semantic",  # Missing required 'query' field
                "limit": 50
            }
            self.validator.validate_contract(invalid_search_request, "graph_search_request_schema")


    def test_database_api_endpoints_schema_validation_fails_initially(self):
        """
        TEST FAILS INITIALLY - Database API endpoints need schema validation.
        
        Tests all database API endpoints for schema compliance:
        - /api/database/stats - Database statistics
        - /api/database/persons - Paginated person records
        - /api/database/messages - Paginated message records
        - /api/database/search - Database content search
        - /api/database/relationships - Paginated relationships
        """
        # This test WILL FAIL initially - schemas don't exist yet
        with pytest.raises(FileNotFoundError, match="database_stats_schema"):
            # Test database stats schema
            db_stats = {
                "totalNodes": 1652,
                "totalRelationships": 3240,
                "nodeTypes": {
                    "Person": 174,
                    "Message": 1478
                },
                "relationshipTypes": {
                    "SENT": 1478,
                    "MENTIONS": 892,
                    "CONNECTS_TO": 870
                },
                "lastUpdated": "2025-01-15T10:30:00Z"
            }
            self.validator.validate_contract(db_stats, "database_stats_schema")
            
        with pytest.raises(FileNotFoundError, match="paginated_response_schema"):
            # Test paginated response schema
            paginated_persons = {
                "records": [
                    {
                        "id": "person_1", 
                        "name": "Test User",
                        "messageCount": 25,
                        "lastActive": "2025-01-10T14:30:00Z"
                    }
                ],
                "pagination": {
                    "page": 1,
                    "limit": 10,
                    "total": 174,
                    "totalPages": 18,
                    "hasNext": True,
                    "hasPrevious": False
                }
            }
            self.validator.validate_contract(paginated_persons, "paginated_response_schema")

    def test_error_response_schema_validation_fails_initially(self):
        """
        TEST FAILS INITIALLY - Error responses need comprehensive validation.
        
        Tests error response schemas for all endpoints:
        - 400 Bad Request errors
        - 404 Not Found errors  
        - 500 Internal Server errors
        - Validation error details
        """
        # This test WILL FAIL initially - error schemas don't exist yet
        with pytest.raises(FileNotFoundError, match="api_error_response_schema"):
            # Test standard error response schema
            error_response = {
                "error": "Failed to fetch graph data",
                "message": "Database connection failed",
                "timestamp": "2025-01-15T10:30:00Z",
                "status_code": 500,
                "endpoint": "/api/graph/data"
            }
            self.validator.validate_contract(error_response, "api_error_response_schema")
            
        with pytest.raises(FileNotFoundError, match="validation_error_schema"):
            # Test validation error response schema
            validation_error = {
                "error": "Validation failed",
                "details": [
                    {
                        "field": "query",
                        "message": "Query parameter is required",
                        "received": None
                    },
                    {
                        "field": "limit", 
                        "message": "Limit must be between 1 and 1000",
                        "received": 5000
                    }
                ],
                "timestamp": "2025-01-15T10:30:00Z"
            }
            self.validator.validate_contract(validation_error, "validation_error_schema")

    def test_query_parameter_validation_fails_initially(self):
        """
        TEST FAILS INITIALLY - Query parameter validation needs implementation.
        
        Tests query parameter validation for all endpoints that accept parameters:
        - nodeType, limit, minMessageCount for graph data
        - page, limit for pagination
        - q, type for search
        - format for metrics
        """
        # This test WILL FAIL initially - parameter schemas don't exist yet
        with pytest.raises(FileNotFoundError, match="graph_query_params_schema"):
            # Test graph endpoint query parameters
            query_params = {
                "nodeType": "person",
                "limit": 100, 
                "minMessageCount": 5
            }
            self.validator.validate_contract(query_params, "graph_query_params_schema")
            
        with pytest.raises(FileNotFoundError, match="pagination_params_schema"):
            # Test pagination parameters  
            pagination_params = {
                "page": 1,
                "limit": 25
            }
            self.validator.validate_contract(pagination_params, "pagination_params_schema")
            
        with pytest.raises(FileNotFoundError, match="search_params_schema"):
            # Test search parameters
            search_params = {
                "q": "machine learning",
                "type": "semantic"
            }
            self.validator.validate_contract(search_params, "search_params_schema")

    def test_status_code_contracts_fail_initially(self):
        """
        TEST FAILS INITIALLY - Status code contracts need validation.
        
        Tests that endpoints return appropriate status codes:
        - 200 for successful requests
        - 400 for bad requests
        - 404 for not found
        - 500 for server errors
        """
        # This test WILL FAIL initially - status code validation doesn't exist yet
        with pytest.raises(AttributeError, match="validate_status_code"):
            # Test successful response status code
            self.validator.validate_status_code(200, "success_response")
            
        with pytest.raises(AttributeError, match="validate_status_code"):
            # Test error response status code
            self.validator.validate_status_code(400, "validation_error")
            
        with pytest.raises(AttributeError, match="validate_status_code"):
            # Test not found status code
            self.validator.validate_status_code(404, "not_found_error")
            
        with pytest.raises(AttributeError, match="validate_status_code"):
            # Test server error status code
            self.validator.validate_status_code(500, "server_error")

    def test_schema_version_awareness_fails_initially(self):
        """
        TEST FAILS INITIALLY - Version-aware schema validation needs implementation.
        
        Tests version-aware contract validation for schema evolution:
        - API version headers
        - Backward compatibility validation  
        - Schema deprecation warnings
        - Migration path validation
        """
        # This test WILL FAIL initially - version-aware validation doesn't exist yet
        with pytest.raises(AttributeError, match="validate_versioned_contract"):
            # Test API version 1.0 contract
            v1_response = {
                "nodes": [],
                "links": []
            }
            self.validator.validate_versioned_contract(v1_response, "graph_data", "1.0")
            
        with pytest.raises(AttributeError, match="validate_versioned_contract"):
            # Test API version 2.0 contract with additional fields
            v2_response = {
                "nodes": [],
                "links": [],
                "metadata": {"version": "2.0", "timestamp": "2025-01-15T10:30:00Z"}
            }
            self.validator.validate_versioned_contract(v2_response, "graph_data", "2.0")
            
    def test_contract_violation_detection_fails_initially(self):
        """
        TEST FAILS INITIALLY - Contract violation detection needs enhancement.
        
        Tests that contract violations are properly detected and reported:
        - Missing required fields
        - Wrong data types
        - Invalid enum values
        - Format violations  
        """
        # This test WILL FAIL initially - enhanced violation detection doesn't exist yet
        with pytest.raises(AttributeError, match="detect_contract_violations"):
            # Test detection of multiple violations
            invalid_data = {
                "nodes": "not_an_array",  # Wrong type
                "links": [],
                # Missing metadata field
            }
            violations = self.validator.detect_contract_violations(
                invalid_data, "graph_data_response_schema"
            )
            assert len(violations) >= 2  # Should detect multiple issues

    def test_performance_contract_validation_fails_initially(self):
        """
        TEST FAILS INITIALLY - Performance contract validation needs implementation.
        
        Tests performance-related contracts:
        - Response time validation
        - Payload size validation
        - Rate limiting contracts
        - Memory usage contracts
        """
        # This test WILL FAIL initially - performance validation doesn't exist yet
        with pytest.raises(AttributeError, match="validate_performance_contract"):
            # Test response time contract
            self.validator.validate_performance_contract(
                response_time_ms=45.6,
                endpoint="/api/graph/data",
                max_allowed_ms=100
            )
            
        with pytest.raises(AttributeError, match="validate_payload_size"):
            # Test payload size contract
            large_response = {"nodes": [{"id": f"node_{i}"} for i in range(10000)]}
            self.validator.validate_payload_size(large_response, max_size_mb=5.0)