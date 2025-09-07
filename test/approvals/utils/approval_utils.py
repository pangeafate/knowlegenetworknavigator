"""
Approval utilities for complex output testing.

Provides helper functions to integrate approvaltests framework with
the Knowledge Network Navigator's complex business operations.
"""
import os
import json
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

from .output_normalizer import (
    OutputNormalizer,
    TelegramExportNormalizer,
    GraphVisualizationNormalizer,
    VectorSearchNormalizer
)


class ApprovalTestHelper:
    """
    Helper class for approval testing of complex outputs.
    
    Provides methods to set up approval tests with proper normalization
    and consistent file management.
    """
    
    def __init__(self, test_name: str, base_dir: Optional[str] = None):
        """
        Initialize approval test helper.
        
        Args:
            test_name: Name of the test for file naming
            base_dir: Base directory for approval files (defaults to test/approvals)
        """
        self.test_name = test_name
        self.base_dir = Path(base_dir or self._get_default_approvals_dir())
        self.approved_dir = self.base_dir / "approved"
        self.received_dir = self.base_dir / "received"
        
        # Ensure directories exist
        self.approved_dir.mkdir(parents=True, exist_ok=True)
        self.received_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_default_approvals_dir(self) -> str:
        """Get default approvals directory relative to test file."""
        # Navigate up from current file to find test directory
        current_dir = Path(__file__).parent
        while current_dir.name != "test" and current_dir.parent != current_dir:
            current_dir = current_dir.parent
        
        return str(current_dir / "approvals")
    
    def verify_telegram_export(self, export_data: Dict[str, Any]) -> None:
        """Verify Telegram export processing output."""
        normalizer = TelegramExportNormalizer()
        normalized_output = normalizer.normalize_telegram_export(export_data)
        
        self._verify_normalized_json(
            normalized_output,
            f"{self.test_name}_telegram_export"
        )
    
    def verify_graph_visualization(self, graph_data: Dict[str, Any]) -> None:
        """Verify 3D graph visualization data structure."""
        normalizer = GraphVisualizationNormalizer()
        normalized_output = normalizer.normalize_graph_data(graph_data)
        
        self._verify_normalized_json(
            normalized_output,
            f"{self.test_name}_graph_visualization"
        )
    
    def verify_vector_search_results(self, search_results: Dict[str, Any]) -> None:
        """Verify vector search results with similarity scores."""
        normalizer = VectorSearchNormalizer()
        normalized_output = normalizer.normalize_search_results(search_results)
        
        self._verify_normalized_json(
            normalized_output,
            f"{self.test_name}_vector_search"
        )
    
    def verify_api_error_response(self, error_response: Dict[str, Any]) -> None:
        """Verify web API error response structure."""
        normalizer = OutputNormalizer(
            timestamp_fields={'timestamp', 'error_time'},
            id_fields={'error_id', 'request_id', 'trace_id'},
            sensitive_fields={'stack_trace'}  # Remove full stack traces
        )
        normalized_output = normalizer.normalize_json(error_response)
        
        self._verify_normalized_json(
            normalized_output,
            f"{self.test_name}_api_error"
        )
    
    def _verify_normalized_json(self, normalized_json: str, file_suffix: str) -> None:
        """Verify normalized JSON against approved version."""
        approved_file = self.approved_dir / f"{file_suffix}.approved.json"
        received_file = self.received_dir / f"{file_suffix}.received.json"
        
        # Write received file
        with open(received_file, 'w') as f:
            f.write(normalized_json)
        
        # Check if approved file exists
        if approved_file.exists():
            with open(approved_file, 'r') as f:
                approved_content = f.read()
            
            if approved_content.strip() != normalized_json.strip():
                # Content differs - raise assertion with diff information
                raise AssertionError(
                    f"Output differs from approved baseline for {file_suffix}\\n"
                    f"Approved file: {approved_file}\\n"
                    f"Received file: {received_file}\\n"
                    f"Run 'diff {approved_file} {received_file}' to see differences"
                )
        else:
            # No approved file exists - this should fail until manually approved
            print(f"No approved file found at {approved_file}")
            print("Please review the received file and copy to approved if correct:")
            print(f"cp {received_file} {approved_file}")
            raise AssertionError(f"No approved baseline found for {file_suffix}")


def create_approval_helper(test_function_name: str) -> ApprovalTestHelper:
    """
    Factory function to create approval test helper.
    
    Args:
        test_function_name: Name of the test function for file naming
        
    Returns:
        Configured ApprovalTestHelper instance
    """
    return ApprovalTestHelper(test_function_name)


def verify_complex_output(
    output_data: Any,
    test_name: str,
    output_type: str = "generic"
) -> None:
    """
    Convenience function for verifying complex outputs.
    
    Args:
        output_data: The complex output to verify
        test_name: Test identifier for file naming
        output_type: Type of output (telegram_export, graph_visualization, etc.)
    """
    helper = ApprovalTestHelper(test_name)
    
    if output_type == "telegram_export":
        helper.verify_telegram_export(output_data)
    elif output_type == "graph_visualization":
        helper.verify_graph_visualization(output_data)
    elif output_type == "vector_search":
        helper.verify_vector_search_results(output_data)
    elif output_type == "api_error":
        helper.verify_api_error_response(output_data)
    else:
        # Generic JSON verification
        normalizer = OutputNormalizer()
        normalized_output = normalizer.normalize_json(output_data)
        helper._verify_normalized_json(normalized_output, f"{test_name}_generic")