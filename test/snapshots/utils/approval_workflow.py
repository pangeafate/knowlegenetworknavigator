"""
Snapshot Approval Workflow Utilities

Provides tools for reviewing, approving, and managing snapshot changes
in a human-friendly way with clear diff visualization.
"""

import json
import sys
import subprocess
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import difflib
from datetime import datetime

from .snapshot_utils import load_snapshot_file, save_snapshot_file, generate_snapshot_diff
from .normalization import normalize_snapshot


class SnapshotApprovalError(Exception):
    """Exception raised during snapshot approval workflow."""
    pass


class SnapshotReviewSession:
    """
    Interactive session for reviewing and approving snapshot changes.
    
    Provides a clear workflow for developers to review snapshot changes,
    understand the impact, and make informed approval decisions.
    """
    
    def __init__(self, snapshot_dir: Path = None):
        """Initialize review session."""
        if snapshot_dir is None:
            snapshot_dir = Path("test/snapshots/data")
        self.snapshot_dir = Path(snapshot_dir)
        self.pending_changes: List[Dict[str, Any]] = []
        self.approved_changes: List[str] = []
        self.rejected_changes: List[str] = []
    
    def scan_for_changes(self) -> List[Dict[str, Any]]:
        """
        Scan for pending snapshot changes.
        
        Returns:
            List of pending changes with metadata
        """
        changes = []
        
        for snapshot_file in self.snapshot_dir.glob("*.json"):
            # Check if there's a .new file indicating pending changes
            new_file = snapshot_file.with_suffix(".json.new")
            if new_file.exists():
                try:
                    old_data = load_snapshot_file(snapshot_file)
                    new_data = load_snapshot_file(new_file)
                    
                    diff = generate_snapshot_diff(old_data, new_data)
                    
                    changes.append({
                        "snapshot_name": snapshot_file.stem,
                        "file_path": snapshot_file,
                        "new_file_path": new_file,
                        "old_data": old_data,
                        "new_data": new_data,
                        "diff": diff,
                        "has_changes": diff["has_changes"]
                    })
                except Exception as e:
                    print(f"Warning: Could not process {snapshot_file}: {e}")
        
        self.pending_changes = changes
        return changes
    
    def review_change_interactive(self, change: Dict[str, Any]) -> str:
        """
        Interactively review a single snapshot change.
        
        Args:
            change: Change dictionary from scan_for_changes
            
        Returns:
            Decision: 'approve', 'reject', or 'skip'
        """
        print(f"\n{'='*60}")
        print(f"SNAPSHOT CHANGE REVIEW: {change['snapshot_name']}")
        print(f"{'='*60}")
        
        if not change["has_changes"]:
            print("No changes detected in this snapshot.")
            return "skip"
        
        print("\nDIFF PREVIEW:")
        print("-" * 40)
        print(change["diff"]["diff"])
        print("-" * 40)
        
        print(f"\nCHANGE SUMMARY:")
        print(f"  Snapshot: {change['snapshot_name']}")
        print(f"  File: {change['file_path']}")
        print(f"  Has changes: {change['has_changes']}")
        
        while True:
            print(f"\nOPTIONS:")
            print(f"  [a]pprove - Accept these changes")
            print(f"  [r]eject  - Keep current snapshot")
            print(f"  [v]iew    - View full old and new data")
            print(f"  [s]kip    - Skip this change for now")
            print(f"  [q]uit    - Exit review session")
            
            choice = input("\nYour choice [a/r/v/s/q]: ").lower().strip()
            
            if choice in ['a', 'approve']:
                return 'approve'
            elif choice in ['r', 'reject']:
                return 'reject'
            elif choice in ['s', 'skip']:
                return 'skip'
            elif choice in ['q', 'quit']:
                sys.exit(0)
            elif choice in ['v', 'view']:
                self._display_full_data_comparison(change)
            else:
                print("Invalid choice. Please choose a, r, v, s, or q.")
    
    def _display_full_data_comparison(self, change: Dict[str, Any]):
        """Display full old and new data for detailed comparison."""
        print(f"\n{'='*30} OLD DATA {'='*30}")
        print(json.dumps(change["old_data"], indent=2, sort_keys=True))
        
        print(f"\n{'='*30} NEW DATA {'='*30}")
        print(json.dumps(change["new_data"], indent=2, sort_keys=True))
        
        input("\nPress Enter to continue...")
    
    def approve_change(self, change: Dict[str, Any]):
        """
        Approve a snapshot change.
        
        Args:
            change: Change dictionary to approve
        """
        # Replace old snapshot with new one
        save_snapshot_file(change["new_data"], change["file_path"])
        
        # Remove the .new file
        if change["new_file_path"].exists():
            change["new_file_path"].unlink()
        
        self.approved_changes.append(change["snapshot_name"])
        print(f"✓ Approved change to {change['snapshot_name']}")
    
    def reject_change(self, change: Dict[str, Any]):
        """
        Reject a snapshot change.
        
        Args:
            change: Change dictionary to reject
        """
        # Remove the .new file, keeping the original
        if change["new_file_path"].exists():
            change["new_file_path"].unlink()
        
        self.rejected_changes.append(change["snapshot_name"])
        print(f"✗ Rejected change to {change['snapshot_name']}")
    
    def run_interactive_session(self):
        """Run the complete interactive review session."""
        changes = self.scan_for_changes()
        
        if not changes:
            print("No pending snapshot changes found.")
            return
        
        print(f"Found {len(changes)} pending snapshot changes.")
        
        for change in changes:
            decision = self.review_change_interactive(change)
            
            if decision == 'approve':
                self.approve_change(change)
            elif decision == 'reject':
                self.reject_change(change)
            else:
                print(f"Skipped {change['snapshot_name']}")
        
        self._display_session_summary()
    
    def _display_session_summary(self):
        """Display summary of the review session."""
        print(f"\n{'='*60}")
        print(f"REVIEW SESSION COMPLETE")
        print(f"{'='*60}")
        print(f"Approved: {len(self.approved_changes)} snapshots")
        print(f"Rejected: {len(self.rejected_changes)} snapshots")
        
        if self.approved_changes:
            print(f"\nApproved snapshots:")
            for name in self.approved_changes:
                print(f"  ✓ {name}")
        
        if self.rejected_changes:
            print(f"\nRejected snapshots:")
            for name in self.rejected_changes:
                print(f"  ✗ {name}")


class SnapshotMaintenanceTools:
    """Tools for maintaining and organizing snapshot files."""
    
    def __init__(self, snapshot_dir: Path = None):
        """Initialize maintenance tools."""
        if snapshot_dir is None:
            snapshot_dir = Path("test/snapshots/data")
        self.snapshot_dir = Path(snapshot_dir)
    
    def cleanup_orphaned_snapshots(self) -> List[str]:
        """
        Clean up snapshot files that no longer have corresponding tests.
        
        Returns:
            List of cleaned up snapshot file names
        """
        # This is a placeholder - in a real implementation,
        # you'd scan test files to find which snapshots are still referenced
        orphaned = []
        
        print("Snapshot cleanup functionality would be implemented here.")
        print("It would scan test files and remove snapshots not referenced by any test.")
        
        return orphaned
    
    def validate_all_snapshots(self) -> Dict[str, Any]:
        """
        Validate all snapshot files for correctness.
        
        Returns:
            Validation report
        """
        report = {
            "total_snapshots": 0,
            "valid_snapshots": 0,
            "invalid_snapshots": [],
            "validation_errors": []
        }
        
        for snapshot_file in self.snapshot_dir.glob("*.json"):
            report["total_snapshots"] += 1
            
            try:
                data = load_snapshot_file(snapshot_file)
                # Basic validation - ensure it's valid JSON and not empty
                if data is not None:
                    report["valid_snapshots"] += 1
                else:
                    report["invalid_snapshots"].append(snapshot_file.name)
                    report["validation_errors"].append(f"{snapshot_file.name}: Empty snapshot")
            except Exception as e:
                report["invalid_snapshots"].append(snapshot_file.name)
                report["validation_errors"].append(f"{snapshot_file.name}: {str(e)}")
        
        return report
    
    def generate_snapshot_report(self) -> str:
        """
        Generate a comprehensive report of all snapshots.
        
        Returns:
            Report as formatted string
        """
        snapshots = list(self.snapshot_dir.glob("*.json"))
        
        report_lines = [
            "SNAPSHOT TEST REPORT",
            "=" * 50,
            f"Generated: {datetime.now().isoformat()}",
            f"Snapshot Directory: {self.snapshot_dir}",
            f"Total Snapshots: {len(snapshots)}",
            "",
            "SNAPSHOT DETAILS:",
            "-" * 30
        ]
        
        for snapshot_file in sorted(snapshots):
            try:
                data = load_snapshot_file(snapshot_file)
                size = snapshot_file.stat().st_size
                modified = datetime.fromtimestamp(snapshot_file.stat().st_mtime)
                
                report_lines.extend([
                    f"Name: {snapshot_file.stem}",
                    f"  Size: {size} bytes",
                    f"  Modified: {modified.strftime('%Y-%m-%d %H:%M:%S')}",
                    f"  Data Type: {type(data).__name__}",
                    f"  Structure: {self._describe_data_structure(data)}",
                    ""
                ])
            except Exception as e:
                report_lines.extend([
                    f"Name: {snapshot_file.stem}",
                    f"  ERROR: {str(e)}",
                    ""
                ])
        
        return "\n".join(report_lines)
    
    def _describe_data_structure(self, data: Any) -> str:
        """Describe the structure of snapshot data."""
        if isinstance(data, dict):
            return f"Dict with {len(data)} keys"
        elif isinstance(data, list):
            return f"List with {len(data)} items"
        elif isinstance(data, str):
            return f"String ({len(data)} chars)"
        else:
            return str(type(data).__name__)


def create_snapshot_diff_html(old_data: Any, new_data: Any, snapshot_name: str) -> str:
    """
    Create an HTML diff view for snapshot changes.
    
    Args:
        old_data: Original snapshot data
        new_data: New snapshot data
        snapshot_name: Name of the snapshot
        
    Returns:
        HTML string with diff visualization
    """
    old_json = json.dumps(old_data, indent=2, sort_keys=True)
    new_json = json.dumps(new_data, indent=2, sort_keys=True)
    
    diff = difflib.HtmlDiff(tabsize=2, wrapcolumn=80)
    html_diff = diff.make_file(
        old_json.splitlines(keepends=True),
        new_json.splitlines(keepends=True),
        f"Original: {snapshot_name}",
        f"Updated: {snapshot_name}",
        context=True,
        numlines=3
    )
    
    return html_diff


# Command-line interface
def main():
    """Main entry point for snapshot approval workflow."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Snapshot approval workflow")
    parser.add_argument(
        "command", 
        choices=["review", "validate", "report", "cleanup"],
        help="Command to execute"
    )
    parser.add_argument(
        "--snapshot-dir",
        type=Path,
        default="test/snapshots/data",
        help="Snapshot directory path"
    )
    
    args = parser.parse_args()
    
    if args.command == "review":
        session = SnapshotReviewSession(args.snapshot_dir)
        session.run_interactive_session()
    elif args.command == "validate":
        tools = SnapshotMaintenanceTools(args.snapshot_dir)
        report = tools.validate_all_snapshots()
        print(json.dumps(report, indent=2))
    elif args.command == "report":
        tools = SnapshotMaintenanceTools(args.snapshot_dir)
        report = tools.generate_snapshot_report()
        print(report)
    elif args.command == "cleanup":
        tools = SnapshotMaintenanceTools(args.snapshot_dir)
        cleaned = tools.cleanup_orphaned_snapshots()
        print(f"Cleaned up {len(cleaned)} orphaned snapshots")


if __name__ == "__main__":
    main()