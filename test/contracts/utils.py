"""
Contract testing utilities and helpers.

Provides common functionality for contract validation, schema loading,
and contract violation reporting across all contract test files.
"""
import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from jsonschema import validate, ValidationError, Draft202012Validator


class ContractValidator:
    """Utility class for contract validation operations."""
    
    def __init__(self, schema_dir: Optional[Path] = None):
        """
        Initialize contract validator.
        
        Args:
            schema_dir: Directory containing JSON schema files
        """
        if schema_dir is None:
            schema_dir = Path(__file__).parent / "schemas"
        self.schema_dir = schema_dir
        self._schema_cache: Dict[str, Dict[str, Any]] = {}
    
    def load_schema(self, schema_name: str) -> Dict[str, Any]:
        """
        Load JSON schema from file with caching.
        
        Args:
            schema_name: Name of schema file (without .json extension)
            
        Returns:
            Loaded JSON schema dictionary
        """
        if schema_name not in self._schema_cache:
            schema_path = self.schema_dir / f"{schema_name}.json"
            with open(schema_path, 'r') as f:
                self._schema_cache[schema_name] = json.load(f)
        
        return self._schema_cache[schema_name]
    
    def validate_contract(self, data: Any, schema_name: str) -> None:
        """
        Validate data against contract schema.
        
        Args:
            data: Data to validate
            schema_name: Name of schema to validate against
            
        Raises:
            ValidationError: If data doesn't match schema
        """
        schema = self.load_schema(schema_name)
        validate(instance=data, schema=schema)
    
    def get_validation_errors(self, data: Any, schema_name: str) -> List[str]:
        """
        Get all validation errors for data against schema.
        
        Args:
            data: Data to validate
            schema_name: Name of schema to validate against
            
        Returns:
            List of validation error messages
        """
        schema = self.load_schema(schema_name)
        validator = Draft202012Validator(schema)
        errors = []
        
        for error in validator.iter_errors(data):
            errors.append(f"{error.json_path}: {error.message}")
        
        return errors


class ContractViolationReporter:
    """Utility for generating actionable contract violation reports."""
    
    @staticmethod
    def format_violation_report(
        violation_error: ValidationError,
        service_name: str,
        contract_name: str
    ) -> str:
        """
        Format contract violation into actionable report.
        
        Args:
            violation_error: The validation error
            service_name: Name of service that violated contract
            contract_name: Name of contract that was violated
            
        Returns:
            Formatted violation report
        """
        return f"""
CONTRACT VIOLATION DETECTED

Service: {service_name}
Contract: {contract_name}
Path: {violation_error.json_path}
Issue: {violation_error.message}

Expected: {violation_error.schema}
Received: {violation_error.instance}

Action Required: 
{ContractViolationReporter._suggest_fix_action(violation_error)}
        """.strip()
    
    @staticmethod
    def _suggest_fix_action(error: ValidationError) -> str:
        """Suggest specific action to fix contract violation."""
        error_msg = error.message.lower()
        
        if "does not match" in error_msg and "pattern" in error_msg:
            return "Update data format to match the expected pattern"
        elif "minlength" in error_msg:
            return "Provide non-empty value for required field"
        elif "type" in error_msg:
            return "Correct the data type of the field"
        elif "required" in error_msg:
            return "Add the missing required field"
        elif "enum" in error_msg:
            return "Use one of the allowed enumeration values"
        elif "minimum" in error_msg:
            return "Increase value to meet minimum requirement"
        elif "minitems" in error_msg or "maxitems" in error_msg:
            return "Adjust array length to meet requirements"
        else:
            return "Review schema requirements and adjust data accordingly"


class MockDataBuilder:
    """Builder for creating mock data that complies with contracts."""
    
    def __init__(self, validator: ContractValidator):
        """Initialize with contract validator."""
        self.validator = validator
    
    def build_valid_parsed_message(self) -> Dict[str, Any]:
        """Build valid parsed message data for testing."""
        return {
            "id": "message_123",
            "content": "Sample message content",
            "timestamp": "2024-01-15T10:30:00Z",
            "author": "Test Author",
            "type": "user"
        }
    
    def build_valid_message_embedding(self) -> Dict[str, Any]:
        """Build valid message embedding data for testing."""
        return {
            "message_id": "msg_123",
            "vector": [0.1] * 768,  # 768-dimensional vector
            "preprocessed_text": "preprocessed text content",
            "original_text": "original message text"
        }
    
    def build_valid_graph_data(self) -> Dict[str, Any]:
        """Build valid graph visualization data for testing."""
        return {
            "nodes": [
                {
                    "id": "node_1",
                    "label": "Test Node",
                    "type": "message",
                    "metadata": {"author": "Test User"}
                }
            ],
            "edges": [
                {
                    "source": "node_1",
                    "target": "node_2", 
                    "relationship": "CONNECTS_TO",
                    "weight": 1.0
                }
            ],
            "metadata": {
                "total_nodes": 1,
                "total_edges": 1,
                "generated_at": "2024-01-15T10:30:00Z"
            }
        }
    
    def build_valid_mcp_response(self, success: bool = True) -> Dict[str, Any]:
        """Build valid MCP tool response for testing."""
        if success:
            return {
                "success": True,
                "data": {"result": "operation completed"},
                "metadata": {
                    "execution_time": 0.123,
                    "tool_name": "test-tool",
                    "timestamp": "2024-01-15T10:30:00Z"
                }
            }
        else:
            return {
                "success": False,
                "error": {
                    "message": "Operation failed",
                    "code": "TEST_ERROR"
                },
                "metadata": {
                    "execution_time": 0.050,
                    "tool_name": "test-tool", 
                    "timestamp": "2024-01-15T10:30:00Z"
                }
            }
    
    def build_contract_violation_data(self, schema_name: str) -> Dict[str, Any]:
        """Build data that intentionally violates contract for testing."""
        violations = {
            "parsed_message_schema": {
                "id": "",  # Empty ID violation
                "content": None,  # None content violation
                "timestamp": "invalid-format",  # Format violation
                "author": "",  # Empty author violation
                "type": "invalid_type"  # Enum violation
            },
            "message_embedding_schema": {
                "message_id": "",  # Empty ID violation
                "vector": [0.1] * 256,  # Wrong dimensions violation
                "preprocessed_text": None,  # None violation
                "original_text": 123  # Wrong type violation
            },
            "graph_visualization_schema": {
                "nodes": "not_array",  # Wrong type violation
                "edges": [],
                "metadata": {
                    "total_nodes": "not_number"  # Wrong type violation
                    # Missing required total_edges
                }
            },
            "mcp_tool_response_schema": {
                "success": "not_boolean",  # Wrong type violation
                "data": {"result": "data"},
                "error": {
                    "message": "",  # Empty message violation
                    "code": ""  # Empty code violation
                }
                # Conflicting success=true with error present
            }
        }
        
        return violations.get(schema_name, {})


# Global contract validator instance
contract_validator = ContractValidator()

# Convenience functions for direct use in tests
def validate_parsed_message_contract(data: Dict[str, Any]) -> None:
    """Validate data against parsed message contract."""
    contract_validator.validate_contract(data, "parsed_message_schema")

def validate_embedding_contract(data: Dict[str, Any]) -> None:
    """Validate data against message embedding contract."""
    contract_validator.validate_contract(data, "message_embedding_schema")

def validate_graph_data_contract(data: Dict[str, Any]) -> None:
    """Validate data against graph visualization contract."""
    contract_validator.validate_contract(data, "graph_visualization_schema")

def validate_mcp_response_contract(data: Dict[str, Any]) -> None:
    """Validate data against MCP tool response contract."""
    contract_validator.validate_contract(data, "mcp_tool_response_schema")