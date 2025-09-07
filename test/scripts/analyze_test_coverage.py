#!/usr/bin/env python3
"""
Test Coverage Analysis Script for GL-RDD Compliance

Analyzes the Knowledge Network Navigator test suite to identify:
1. Test files that exceed GL-RDD line limits (150 lines)
2. Source files missing corresponding test coverage
3. Test architectural violations (layer boundary crossing)
4. Coverage gaps that need to be addressed during refactoring

Usage:
    python analyze_test_coverage.py

Output:
    - Detailed coverage report
    - List of oversized test files requiring splitting
    - Missing test files that should be created
    - Recommendations for test architecture improvements
"""

import os
import glob
from pathlib import Path
from typing import Dict, List, Tuple, Set
from dataclasses import dataclass
from collections import defaultdict
import re


@dataclass
class FileInfo:
    path: str
    line_count: int
    layer: str
    module_name: str


@dataclass 
class CoverageGap:
    source_file: str
    expected_test_file: str
    layer: str
    reason: str


@dataclass
class CoverageReport:
    total_source_files: int
    total_test_files: int
    oversized_tests: List[FileInfo]
    missing_tests: List[CoverageGap]
    coverage_percentage: float
    layer_coverage: Dict[str, float]
    violations: List[str]


class TestCoverageAnalyzer:
    """Analyzes test coverage and architectural compliance."""
    
    def __init__(self, project_root: str):
        self.project_root = Path(project_root)
        self.src_dir = self.project_root / "src"
        self.test_dir = self.project_root / "test" / "unit"
        
        # GL-RDD limits
        self.max_lines_per_file = 150
        self.max_lines_for_tests = 300  # Review threshold (double the limit)
        
        # Layer classification
        self.layers = {
            'domain': ['entities', 'value_objects', 'services', 'enums'],
            'application': ['services', 'use_cases', 'workflows', 'utils'],
            'infrastructure': ['adapters', 'databases', 'parsers', 'embeddings'],
            'presentation': ['web', 'cli', 'api']
        }
    
    def analyze(self) -> CoverageReport:
        """Perform comprehensive coverage analysis."""
        print("🔍 Analyzing test coverage and architectural compliance...")
        print("=" * 60)
        
        # Collect source files
        source_files = self._collect_source_files()
        print(f"📁 Found {len(source_files)} source files")
        
        # Collect test files
        test_files = self._collect_test_files()
        print(f"🧪 Found {len(test_files)} test files")
        
        # Analyze oversized test files
        oversized_tests = self._find_oversized_tests(test_files)
        print(f"⚠️  Found {len(oversized_tests)} oversized test files (>{self.max_lines_per_file} lines)")
        
        # Find missing test coverage
        missing_tests = self._find_missing_tests(source_files, test_files)
        print(f"❌ Found {len(missing_tests)} missing test files")
        
        # Calculate coverage percentages
        total_source = len(source_files)
        covered_source = total_source - len(missing_tests)
        coverage_percentage = (covered_source / total_source) * 100 if total_source > 0 else 0
        
        # Calculate layer-specific coverage
        layer_coverage = self._calculate_layer_coverage(source_files, missing_tests)
        
        # Find architectural violations
        violations = self._find_architectural_violations(test_files)
        
        return CoverageReport(
            total_source_files=total_source,
            total_test_files=len(test_files),
            oversized_tests=oversized_tests,
            missing_tests=missing_tests,
            coverage_percentage=coverage_percentage,
            layer_coverage=layer_coverage,
            violations=violations
        )
    
    def _collect_source_files(self) -> List[FileInfo]:
        """Collect all source files and classify by layer."""
        source_files = []
        
        for py_file in glob.glob(str(self.src_dir / "**" / "*.py"), recursive=True):
            if "__pycache__" in py_file or "egg-info" in py_file:
                continue
            
            path = Path(py_file)
            line_count = self._count_lines(path)
            layer = self._determine_layer(py_file)
            module_name = path.stem
            
            source_files.append(FileInfo(
                path=str(path),
                line_count=line_count,
                layer=layer,
                module_name=module_name
            ))
        
        return sorted(source_files, key=lambda f: f.path)
    
    def _collect_test_files(self) -> List[FileInfo]:
        """Collect all test files and classify by layer."""
        test_files = []
        
        for py_file in glob.glob(str(self.test_dir / "**" / "test_*.py"), recursive=True):
            path = Path(py_file)
            line_count = self._count_lines(path)
            layer = self._determine_test_layer(py_file)
            module_name = path.stem
            
            test_files.append(FileInfo(
                path=str(path),
                line_count=line_count,
                layer=layer,
                module_name=module_name
            ))
        
        return sorted(test_files, key=lambda f: f.line_count, reverse=True)
    
    def _count_lines(self, file_path: Path) -> int:
        """Count lines in a file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return sum(1 for _ in f)
        except Exception:
            return 0
    
    def _determine_layer(self, file_path: str) -> str:
        """Determine which architectural layer a source file belongs to."""
        path_parts = Path(file_path).parts
        
        for layer, indicators in self.layers.items():
            if any(indicator in path_parts for indicator in indicators):
                return layer
        
        # Default based on directory structure
        if 'domain' in path_parts:
            return 'domain'
        elif 'application' in path_parts:
            return 'application'
        elif 'infrastructure' in path_parts:
            return 'infrastructure'
        elif 'presentation' in path_parts:
            return 'presentation'
        
        return 'unknown'
    
    def _determine_test_layer(self, file_path: str) -> str:
        """Determine which layer a test file is testing."""
        # Test files should mirror source structure
        path_parts = Path(file_path).parts
        
        # Extract layer from test path structure
        if 'test/unit' in str(file_path):
            # Find the layer directory after test/unit
            unit_index = None
            for i, part in enumerate(path_parts):
                if part == 'unit':
                    unit_index = i
                    break
            
            if unit_index and unit_index + 1 < len(path_parts):
                potential_layer = path_parts[unit_index + 1]
                if potential_layer in self.layers:
                    return potential_layer
        
        return 'unknown'
    
    def _find_oversized_tests(self, test_files: List[FileInfo]) -> List[FileInfo]:
        """Find test files that exceed the GL-RDD line limit."""
        return [f for f in test_files if f.line_count > self.max_lines_per_file]
    
    def _find_missing_tests(self, source_files: List[FileInfo], test_files: List[FileInfo]) -> List[CoverageGap]:
        """Find source files that don't have corresponding test files."""
        missing_tests = []
        
        # Create mapping of test files
        test_modules = set()
        for test_file in test_files:
            # Extract module name from test file
            test_name = Path(test_file.path).stem
            if test_name.startswith('test_'):
                module_name = test_name[5:]  # Remove 'test_' prefix
                test_modules.add(module_name)
        
        # Check each source file
        for source_file in source_files:
            # Skip __init__.py files
            if source_file.module_name == '__init__':
                continue
            
            # Check if test exists
            if source_file.module_name not in test_modules:
                expected_test_path = self._generate_expected_test_path(source_file.path)
                
                missing_tests.append(CoverageGap(
                    source_file=source_file.path,
                    expected_test_file=expected_test_path,
                    layer=source_file.layer,
                    reason="No corresponding test file found"
                ))
        
        return missing_tests
    
    def _generate_expected_test_path(self, source_path: str) -> str:
        """Generate the expected test file path for a source file."""
        source = Path(source_path)
        
        # Convert src path to test path
        relative_path = source.relative_to(self.src_dir)
        test_path = self.test_dir / relative_path
        
        # Add test_ prefix to filename
        test_filename = f"test_{test_path.name}"
        expected_path = test_path.parent / test_filename
        
        return str(expected_path)
    
    def _calculate_layer_coverage(self, source_files: List[FileInfo], missing_tests: List[CoverageGap]) -> Dict[str, float]:
        """Calculate coverage percentage by architectural layer."""
        layer_source_count = defaultdict(int)
        layer_missing_count = defaultdict(int)
        
        # Count source files by layer
        for source_file in source_files:
            if source_file.module_name != '__init__':  # Skip __init__.py
                layer_source_count[source_file.layer] += 1
        
        # Count missing tests by layer
        for missing_test in missing_tests:
            layer_missing_count[missing_test.layer] += 1
        
        # Calculate coverage percentages
        layer_coverage = {}
        for layer in self.layers:
            total = layer_source_count[layer]
            missing = layer_missing_count[layer]
            covered = total - missing
            coverage = (covered / total) * 100 if total > 0 else 0
            layer_coverage[layer] = coverage
        
        return layer_coverage
    
    def _find_architectural_violations(self, test_files: List[FileInfo]) -> List[str]:
        """Find architectural violations in test organization."""
        violations = []
        
        # Check for layer boundary violations
        for test_file in test_files:
            try:
                with open(test_file.path, 'r') as f:
                    content = f.read()
                
                # Check for inappropriate imports
                if test_file.layer == 'domain':
                    # Domain tests should not import infrastructure or presentation
                    if 'from src.infrastructure' in content or 'import src.infrastructure' in content:
                        violations.append(f"Domain test imports infrastructure: {test_file.path}")
                    if 'from src.presentation' in content or 'import src.presentation' in content:
                        violations.append(f"Domain test imports presentation: {test_file.path}")
                
                elif test_file.layer == 'application':
                    # Application tests should not import presentation directly
                    if 'from src.presentation' in content or 'import src.presentation' in content:
                        violations.append(f"Application test imports presentation: {test_file.path}")
            
            except Exception:
                # Skip files that can't be read
                continue
        
        return violations
    
    def generate_report(self, report: CoverageReport) -> str:
        """Generate a comprehensive coverage report."""
        lines = [
            "# Test Coverage Analysis Report",
            "",
            f"**Generated**: {self._current_timestamp()}",
            f"**Project**: Knowledge Network Navigator", 
            f"**GL-RDD Compliance**: File limit {self.max_lines_per_file} lines",
            "",
            "## Executive Summary",
            "",
            f"- **Total Source Files**: {report.total_source_files}",
            f"- **Total Test Files**: {report.total_test_files}",
            f"- **Overall Coverage**: {report.coverage_percentage:.1f}%",
            f"- **Oversized Tests**: {len(report.oversized_tests)} files exceed limits",
            f"- **Missing Tests**: {len(report.missing_tests)} files need tests",
            f"- **Architectural Violations**: {len(report.violations)}",
            "",
        ]
        
        # Coverage by layer
        lines.extend([
            "## Coverage by Architectural Layer",
            "",
            "| Layer | Coverage | Status |",
            "|-------|----------|--------|",
        ])
        
        for layer, coverage in report.layer_coverage.items():
            status = "✅ Excellent" if coverage >= 90 else "⚠️ Needs Work" if coverage >= 70 else "❌ Critical"
            lines.append(f"| **{layer.title()}** | {coverage:.1f}% | {status} |")
        
        lines.append("")
        
        # Oversized test files (blocking refactoring)
        if report.oversized_tests:
            lines.extend([
                "## 🚨 Oversized Test Files (Blocking Refactoring)",
                "",
                f"These {len(report.oversized_tests)} test files exceed the GL-RDD limit of {self.max_lines_per_file} lines:",
                "",
            ])
            
            # Sort by line count (worst first)
            oversized_sorted = sorted(report.oversized_tests, key=lambda f: f.line_count, reverse=True)
            
            for i, file_info in enumerate(oversized_sorted[:10], 1):  # Top 10
                rel_path = str(Path(file_info.path).relative_to(self.project_root))
                lines.append(f"{i}. **{rel_path}** ({file_info.line_count} lines) - {file_info.layer} layer")
            
            if len(oversized_sorted) > 10:
                lines.append(f"\n... and {len(oversized_sorted) - 10} more files")
            
            lines.extend([
                "",
                "**Impact**: These files must be split before source refactoring can proceed safely.",
                "**Priority**: HIGH - Blocking critical path work",
                "",
            ])
        
        # Missing test coverage
        if report.missing_tests:
            lines.extend([
                "## ❌ Missing Test Coverage",
                "",
                f"These {len(report.missing_tests)} source files lack corresponding test files:",
                "",
            ])
            
            # Group by layer
            missing_by_layer = defaultdict(list)
            for gap in report.missing_tests:
                missing_by_layer[gap.layer].append(gap)
            
            for layer, gaps in missing_by_layer.items():
                lines.append(f"### {layer.title()} Layer ({len(gaps)} files)")
                for gap in gaps[:5]:  # Show first 5
                    rel_source = str(Path(gap.source_file).relative_to(self.project_root))
                    rel_test = str(Path(gap.expected_test_file).relative_to(self.project_root))
                    lines.append(f"- `{rel_source}` → `{rel_test}`")
                
                if len(gaps) > 5:
                    lines.append(f"- ... and {len(gaps) - 5} more files")
                lines.append("")
        
        # Architectural violations
        if report.violations:
            lines.extend([
                "## 🏗️ Architectural Violations",
                "",
                "These test files violate Clean Architecture boundaries:",
                "",
            ])
            
            for violation in report.violations:
                lines.append(f"- {violation}")
            
            lines.append("")
        
        # Recommendations
        lines.extend([
            "## 📋 Refactoring Recommendations",
            "",
            "### Phase 1: Test Architecture Fix (Critical - Week 1)",
            "",
        ])
        
        if report.oversized_tests:
            lines.extend([
                "**Priority 1: Split Oversized Test Files**",
                "",
                "These files must be split before source refactoring:",
                "",
            ])
            
            for file_info in oversized_sorted[:5]:  # Top 5 most critical
                rel_path = str(Path(file_info.path).relative_to(self.project_root))
                lines.append(f"- `{rel_path}` ({file_info.line_count} lines) → Split into 3-4 focused files")
            
            lines.extend([
                "",
                "**Splitting Strategy**:",
                "1. Group test methods by concern (core, fallback, transform, error)",
                "2. Create separate files per concern (~150 lines each)",
                "3. Preserve all test coverage during split",
                "4. Maintain fixture sharing where appropriate",
                "",
            ])
        
        lines.extend([
            "### Phase 2: Missing Test Coverage (Week 2)",
            "",
        ])
        
        if report.missing_tests:
            lines.extend([
                f"**Create {len(report.missing_tests)} missing test files**:",
                "",
                "Follow TDD approach:",
                "1. Write failing tests first",
                "2. Implement minimal code to pass",
                "3. Refactor with green tests",
                "",
            ])
        
        lines.extend([
            "### Phase 3: Source Refactoring (Weeks 3-4)",
            "",
            "With test architecture fixed:",
            "1. Refactor oversized source files with confidence",
            "2. Tests provide safety net for changes",
            "3. Maintain test-source alignment",
            "4. Add tests for new modules created during refactoring",
            "",
        ])
        
        # Success criteria
        lines.extend([
            "## ✅ Success Criteria",
            "",
            "### Test Architecture Compliance",
            "- [ ] **Zero test files > 150 lines** (GL-RDD compliance)",
            f"- [ ] **90%+ test coverage** (currently {report.coverage_percentage:.1f}%)",
            "- [ ] **Zero architectural violations**",
            "- [ ] **All layers have >80% coverage**",
            "",
            "### Performance Targets",
            "- [ ] **Unit test suite runs in <2 minutes**",
            "- [ ] **Integration tests run in <5 minutes**",
            "- [ ] **Full test suite runs in <10 minutes**",
            "",
        ])
        
        return "\n".join(lines)
    
    def _current_timestamp(self) -> str:
        """Get current timestamp string."""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def main():
    """Main entry point."""
    print("🔍 Knowledge Network Navigator - Test Coverage Analysis")
    print("=" * 60)
    
    # Find project root
    current_dir = Path.cwd()
    project_root = None
    
    # Look for project indicators
    for parent in [current_dir] + list(current_dir.parents):
        if (parent / "src").exists() and (parent / "test").exists():
            project_root = parent
            break
    
    if not project_root:
        print("❌ Could not find project root (looking for src/ and test/ directories)")
        return
    
    print(f"📁 Project root: {project_root}")
    
    # Run analysis
    analyzer = TestCoverageAnalyzer(str(project_root))
    report = analyzer.analyze()
    
    # Generate report
    report_content = analyzer.generate_report(report)
    
    # Save report
    report_path = project_root / "test" / "COVERAGE_ANALYSIS_REPORT.md"
    with open(report_path, 'w') as f:
        f.write(report_content)
    
    print(f"\n📊 Coverage report saved to: {report_path}")
    
    # Print summary
    print("\n" + "=" * 60)
    print("📈 COVERAGE ANALYSIS SUMMARY")
    print("=" * 60)
    print(f"Overall Coverage: {report.coverage_percentage:.1f}%")
    print(f"Oversized Tests: {len(report.oversized_tests)} files need splitting")
    print(f"Missing Tests: {len(report.missing_tests)} files need creation")
    print(f"Architectural Violations: {len(report.violations)}")
    
    if report.oversized_tests:
        print(f"\n🚨 CRITICAL: {len(report.oversized_tests)} test files exceed GL-RDD limits")
        print("   These must be split before source refactoring can proceed!")
    
    if report.coverage_percentage >= 90:
        print("\n✅ Excellent test coverage - ready for refactoring!")
    elif report.coverage_percentage >= 70:
        print("\n⚠️  Good coverage but some gaps need addressing")
    else:
        print("\n❌ Test coverage needs significant improvement")


if __name__ == "__main__":
    main()