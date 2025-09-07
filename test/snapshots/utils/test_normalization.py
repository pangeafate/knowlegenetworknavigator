"""
Test-Driven Development for Snapshot Normalization Utilities

Following TDD principles:
1. Write failing tests first
2. Implement minimal code to pass
3. Refactor while keeping tests green
"""

import pytest
from datetime import datetime, timezone
import json
from typing import Dict, Any, List
import uuid


class TestSnapshotNormalization:
    """Test normalization of snapshot data for deterministic comparison."""

    def test_normalize_timestamps_replaces_with_placeholder(self):
        """Test that timestamps are replaced with consistent placeholders."""
        from test.snapshots.utils.normalization import normalize_snapshot
        
        data = {
            "created_at": "2024-09-07T10:30:00Z",
            "timestamp": 1694078400,
            "last_modified": "2024-09-07T15:45:30.123Z",
            "metadata": {
                "processed_at": "2024-09-07T10:30:00Z"
            }
        }
        
        normalized = normalize_snapshot(data)
        
        # All timestamps should be replaced with placeholders
        assert normalized["created_at"] == "TIMESTAMP_PLACEHOLDER"
        assert normalized["timestamp"] == "TIMESTAMP_PLACEHOLDER"
        assert normalized["last_modified"] == "TIMESTAMP_PLACEHOLDER"
        assert normalized["metadata"]["processed_at"] == "TIMESTAMP_PLACEHOLDER"

    def test_normalize_uuids_replaces_with_placeholder(self):
        """Test that UUIDs are replaced with consistent placeholders."""
        from test.snapshots.utils.normalization import normalize_snapshot
        
        data = {
            "id": str(uuid.uuid4()),
            "message_id": "550e8400-e29b-41d4-a716-446655440000",
            "thread": {
                "thread_id": str(uuid.uuid4()),
                "parent_id": "6ba7b810-9dad-11d1-80b4-00c04fd430c8"
            },
            "regular_field": "should_remain_unchanged"
        }
        
        normalized = normalize_snapshot(data)
        
        # All UUIDs should be replaced with placeholders
        assert normalized["id"] == "UUID_PLACEHOLDER"
        assert normalized["message_id"] == "UUID_PLACEHOLDER"
        assert normalized["thread"]["thread_id"] == "UUID_PLACEHOLDER"
        assert normalized["thread"]["parent_id"] == "UUID_PLACEHOLDER"
        assert normalized["regular_field"] == "should_remain_unchanged"

    def test_normalize_arrays_sorts_when_specified(self):
        """Test that arrays are sorted when order is not semantically important."""
        from test.snapshots.utils.normalization import normalize_snapshot
        
        data = {
            "tags": ["python", "ai", "database", "api"],
            "categories": [{"name": "tech", "id": 2}, {"name": "ai", "id": 1}],
            "ordered_list": [1, 2, 3]  # Should not be sorted
        }
        
        normalized = normalize_snapshot(data, sort_arrays=["tags", "categories"])
        
        # Specified arrays should be sorted
        assert normalized["tags"] == ["ai", "api", "database", "python"]
        assert normalized["categories"] == [{"id": 1, "name": "ai"}, {"id": 2, "name": "tech"}]
        # Non-specified arrays remain unchanged
        assert normalized["ordered_list"] == [1, 2, 3]

    def test_normalize_removes_dynamic_fields(self):
        """Test that dynamic/non-deterministic fields are removed."""
        from test.snapshots.utils.normalization import normalize_snapshot
        
        data = {
            "content": "This should remain",
            "processing_time_ms": 1234,
            "memory_usage": 512,
            "random_seed": 42,
            "server_load": 0.75,
            "stable_field": "keep this"
        }
        
        remove_fields = ["processing_time_ms", "memory_usage", "random_seed", "server_load"]
        normalized = normalize_snapshot(data, remove_fields=remove_fields)
        
        # Dynamic fields should be removed
        assert "processing_time_ms" not in normalized
        assert "memory_usage" not in normalized
        assert "random_seed" not in normalized
        assert "server_load" not in normalized
        # Stable fields should remain
        assert normalized["content"] == "This should remain"
        assert normalized["stable_field"] == "keep this"

    def test_normalize_nested_data_structures(self):
        """Test normalization of deeply nested data structures."""
        from test.snapshots.utils.normalization import normalize_snapshot
        
        data = {
            "messages": [
                {
                    "id": str(uuid.uuid4()),
                    "created_at": "2024-09-07T10:30:00Z",
                    "content": "Hello world",
                    "metadata": {
                        "processing_time": 123,
                        "thread_id": str(uuid.uuid4())
                    }
                },
                {
                    "id": str(uuid.uuid4()),
                    "created_at": "2024-09-07T10:31:00Z",
                    "content": "Second message",
                    "metadata": {
                        "processing_time": 456,
                        "thread_id": str(uuid.uuid4())
                    }
                }
            ]
        }
        
        normalized = normalize_snapshot(
            data, 
            remove_fields=["processing_time"],
            sort_arrays=["messages"]
        )
        
        # Should handle nested normalization
        for message in normalized["messages"]:
            assert message["id"] == "UUID_PLACEHOLDER"
            assert message["created_at"] == "TIMESTAMP_PLACEHOLDER"
            assert "processing_time" not in message["metadata"]
            assert message["metadata"]["thread_id"] == "UUID_PLACEHOLDER"

    def test_normalize_preserves_business_logic_fields(self):
        """Test that business-critical fields are preserved exactly."""
        from test.snapshots.utils.normalization import normalize_snapshot
        
        data = {
            "message_count": 42,
            "thread_relationships": [
                {"parent": "msg1", "child": "msg2", "type": "reply"},
                {"parent": "msg2", "child": "msg3", "type": "reply"}
            ],
            "embedding_dimensions": 384,
            "graph_structure": {
                "nodes": 15,
                "edges": 23,
                "connected_components": 1
            }
        }
        
        normalized = normalize_snapshot(data)
        
        # Business logic should be preserved exactly
        assert normalized["message_count"] == 42
        assert normalized["embedding_dimensions"] == 384
        assert normalized["graph_structure"]["nodes"] == 15
        assert normalized["graph_structure"]["edges"] == 23
        assert normalized["graph_structure"]["connected_components"] == 1
        # Relationships should be preserved
        assert len(normalized["thread_relationships"]) == 2
        assert normalized["thread_relationships"][0]["type"] == "reply"


class TestSnapshotComparison:
    """Test semantic comparison of snapshots."""

    def test_snapshots_equal_when_normalized_data_matches(self):
        """Test that semantically equivalent snapshots are considered equal."""
        from test.snapshots.utils.snapshot_utils import compare_snapshots
        
        snapshot1 = {
            "id": "uuid-123",
            "created_at": "2024-09-07T10:30:00Z",
            "tags": ["python", "ai"],
            "message_count": 5
        }
        
        snapshot2 = {
            "id": "uuid-456",  # Different UUID
            "created_at": "2024-09-07T11:30:00Z",  # Different timestamp
            "tags": ["ai", "python"],  # Different order
            "message_count": 5
        }
        
        # Should be considered equal after normalization
        assert compare_snapshots(snapshot1, snapshot2, sort_arrays=["tags"])

    def test_snapshots_different_when_business_logic_differs(self):
        """Test that snapshots with different business logic are not equal."""
        from test.snapshots.utils.snapshot_utils import compare_snapshots
        
        snapshot1 = {
            "message_count": 5,
            "thread_count": 3
        }
        
        snapshot2 = {
            "message_count": 6,  # Different business data
            "thread_count": 3
        }
        
        # Should be considered different
        assert not compare_snapshots(snapshot1, snapshot2)

    def test_snapshot_diff_shows_meaningful_changes(self):
        """Test that snapshot diff shows only business-relevant changes."""
        from test.snapshots.utils.snapshot_utils import generate_snapshot_diff
        
        old_snapshot = {
            "message_count": 5,
            "processing_time": 123,
            "id": "uuid-old"
        }
        
        new_snapshot = {
            "message_count": 6,  # Business change
            "processing_time": 456,  # Non-business change
            "id": "uuid-new"  # Non-business change
        }
        
        diff = generate_snapshot_diff(
            old_snapshot, 
            new_snapshot, 
            remove_fields=["processing_time"]
        )
        
        # Should only show business-relevant changes
        assert "message_count" in str(diff["diff"])
        assert "processing_time" not in str(diff["diff"])
        # UUID placeholders should be the same, so no id changes in diff
        assert diff["old_snapshot"]["id"] == "UUID_PLACEHOLDER"
        assert diff["new_snapshot"]["id"] == "UUID_PLACEHOLDER"