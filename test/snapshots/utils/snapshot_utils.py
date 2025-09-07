"""
Snapshot Comparison and Management Utilities

Provides functions for comparing snapshots, generating diffs, and managing
snapshot files for regression testing.
"""

import json
import os
from typing import Dict, Any, List, Optional, Union
from pathlib import Path
import difflib

from .normalization import normalize_snapshot


def compare_snapshots(
    snapshot1: Any,
    snapshot2: Any,
    remove_fields: Optional[List[str]] = None,
    sort_arrays: Optional[List[str]] = None
) -> bool:
    """
    Compare two snapshots semantically after normalization.
    
    Args:
        snapshot1: First snapshot to compare
        snapshot2: Second snapshot to compare
        remove_fields: Fields to ignore during comparison
        sort_arrays: Arrays to sort before comparison
        
    Returns:
        True if snapshots are semantically equivalent, False otherwise
    """
    normalized1 = normalize_snapshot(snapshot1, remove_fields, sort_arrays)
    normalized2 = normalize_snapshot(snapshot2, remove_fields, sort_arrays)
    
    return normalized1 == normalized2


def generate_snapshot_diff(
    old_snapshot: Any,
    new_snapshot: Any,
    remove_fields: Optional[List[str]] = None,
    sort_arrays: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Generate a semantic diff between two snapshots.
    
    Args:
        old_snapshot: Original snapshot
        new_snapshot: Updated snapshot
        remove_fields: Fields to ignore in diff
        sort_arrays: Arrays to sort before comparison
        
    Returns:
        Dictionary containing diff information
    """
    normalized_old = normalize_snapshot(old_snapshot, remove_fields, sort_arrays)
    normalized_new = normalize_snapshot(new_snapshot, remove_fields, sort_arrays)
    
    if normalized_old == normalized_new:
        return {"has_changes": False, "diff": None}
    
    # Convert to JSON for readable diff
    old_json = json.dumps(normalized_old, indent=2, sort_keys=True)
    new_json = json.dumps(normalized_new, indent=2, sort_keys=True)
    
    # Generate unified diff
    diff_lines = list(difflib.unified_diff(
        old_json.splitlines(keepends=True),
        new_json.splitlines(keepends=True),
        fromfile="old_snapshot",
        tofile="new_snapshot",
        lineterm=""
    ))
    
    return {
        "has_changes": True,
        "diff": "".join(diff_lines),
        "old_snapshot": normalized_old,
        "new_snapshot": normalized_new
    }


def load_snapshot_file(filepath: Union[str, Path]) -> Any:
    """
    Load snapshot data from a JSON file.
    
    Args:
        filepath: Path to the snapshot file
        
    Returns:
        Loaded snapshot data
        
    Raises:
        FileNotFoundError: If snapshot file doesn't exist
        json.JSONDecodeError: If file contains invalid JSON
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_snapshot_file(data: Any, filepath: Union[str, Path]) -> None:
    """
    Save snapshot data to a JSON file.
    
    Args:
        data: Data to save
        filepath: Path where to save the snapshot
    """
    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, sort_keys=True, ensure_ascii=False)


def snapshot_exists(filepath: Union[str, Path]) -> bool:
    """
    Check if a snapshot file exists.
    
    Args:
        filepath: Path to check
        
    Returns:
        True if file exists, False otherwise
    """
    return Path(filepath).exists()


class SnapshotAssertion:
    """
    Context manager for snapshot-based testing.
    
    Usage:
        with SnapshotAssertion("test_name") as snap:
            result = some_function()
            snap.assert_match(result)
    """
    
    def __init__(
        self,
        test_name: str,
        snapshot_dir: Union[str, Path] = "test/snapshots/data",
        remove_fields: Optional[List[str]] = None,
        sort_arrays: Optional[List[str]] = None,
        auto_approve: bool = False
    ):
        """
        Initialize snapshot assertion.
        
        Args:
            test_name: Name of the test (used for filename)
            snapshot_dir: Directory to store snapshots
            remove_fields: Fields to ignore during comparison
            sort_arrays: Arrays to sort before comparison
            auto_approve: Whether to automatically approve new snapshots
        """
        self.test_name = test_name
        self.snapshot_dir = Path(snapshot_dir)
        self.remove_fields = remove_fields or []
        self.sort_arrays = sort_arrays or []
        self.auto_approve = auto_approve
        self.snapshot_file = self.snapshot_dir / f"{test_name}.json"
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        pass
    
    def assert_match(self, actual_data: Any) -> None:
        """
        Assert that actual data matches the stored snapshot.
        
        Args:
            actual_data: Data to compare against snapshot
            
        Raises:
            AssertionError: If snapshots don't match
        """
        if not self.snapshot_file.exists():
            if self.auto_approve:
                # Create new snapshot
                normalized_data = normalize_snapshot(
                    actual_data, 
                    self.remove_fields, 
                    self.sort_arrays
                )
                save_snapshot_file(normalized_data, self.snapshot_file)
                return
            else:
                raise AssertionError(
                    f"Snapshot file {self.snapshot_file} does not exist. "
                    f"Run with auto_approve=True to create it."
                )
        
        # Load existing snapshot
        expected_data = load_snapshot_file(self.snapshot_file)
        
        # Compare snapshots
        if not compare_snapshots(
            expected_data, 
            actual_data, 
            self.remove_fields, 
            self.sort_arrays
        ):
            diff = generate_snapshot_diff(
                expected_data,
                actual_data,
                self.remove_fields,
                self.sort_arrays
            )
            
            raise AssertionError(
                f"Snapshot mismatch for {self.test_name}:\n{diff['diff']}"
            )
    
    def update_snapshot(self, new_data: Any) -> None:
        """
        Update the snapshot with new data.
        
        Args:
            new_data: New snapshot data
        """
        normalized_data = normalize_snapshot(
            new_data,
            self.remove_fields,
            self.sort_arrays
        )
        save_snapshot_file(normalized_data, self.snapshot_file)