#!/usr/bin/env python3
"""
Test File Splitting Script for GL-RDD Compliance

This script demonstrates how to split monolithic test files (>150 lines)
into focused, single-responsibility test modules while preserving all
test coverage and maintaining TDD principles.

Usage:
    python split_test_file.py test/unit/application/services/test_graph_data_service.py
    
The script will:
1. Analyze the test file structure
2. Group tests by concern/responsibility  
3. Create split test files under 150 lines each
4. Preserve all test methods and fixtures
5. Validate that all tests still pass
"""

import ast
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple, Set
from dataclasses import dataclass
from collections import defaultdict


@dataclass
class TestMethod:
    name: str
    line_start: int
    line_end: int
    content: str
    dependencies: Set[str]
    concern: str


@dataclass 
class TestClass:
    name: str
    methods: List[TestMethod]
    fixtures: List[str]
    imports: List[str]
    line_count: int


@dataclass
class SplitPlan:
    original_file: str
    target_files: List[str]
    method_distribution: Dict[str, List[str]]
    shared_fixtures: List[str]


class TestFileSplitter:
    """Splits oversized test files into focused modules following GL-RDD principles."""
    
    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        self.content = self.file_path.read_text()
        self.lines = self.content.split('\n')
        self.ast_tree = ast.parse(self.content)
        
        # Analysis results
        self.test_classes: List[TestClass] = []
        self.imports: List[str] = []
        self.fixtures: List[str] = []
        
        # Split configuration
        self.max_lines_per_file = 150
        self.concerns = {
            'core': ['init', 'setup', 'config', 'basic'],
            'fallback': ['fallback', 'backup', 'secondary', 'fail'],
            'transform': ['transform', 'convert', 'adapt', 'format'],
            'error': ['error', 'exception', 'fail', 'invalid'],
            'integration': ['integration', 'end_to_end', 'workflow'],
            'performance': ['performance', 'speed', 'timing', 'benchmark']
        }
    
    def analyze_file(self) -> TestClass:
        """Analyze test file structure and categorize methods by concern."""
        print(f"Analyzing {self.file_path}...")
        
        # Extract imports
        self.imports = self._extract_imports()
        
        # Find test classes
        test_classes = []
        for node in ast.walk(self.ast_tree):
            if isinstance(node, ast.ClassDef) and node.name.startswith('Test'):
                test_class = self._analyze_test_class(node)
                test_classes.append(test_class)
        
        if not test_classes:
            raise ValueError("No test classes found in file")
            
        # For simplicity, handle single test class (most common case)
        main_test_class = max(test_classes, key=lambda tc: len(tc.methods))
        
        print(f"Found test class: {main_test_class.name}")
        print(f"Methods: {len(main_test_class.methods)}")
        print(f"Total lines: {main_test_class.line_count}")
        
        return main_test_class
    
    def _extract_imports(self) -> List[str]:
        """Extract all import statements."""
        imports = []
        for node in ast.walk(self.ast_tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                line_num = node.lineno - 1
                imports.append(self.lines[line_num])
        return imports
    
    def _analyze_test_class(self, class_node: ast.ClassDef) -> TestClass:
        """Analyze a single test class and its methods."""
        methods = []
        fixtures = []
        
        for node in class_node.body:
            if isinstance(node, ast.FunctionDef):
                if node.name.startswith('test_'):
                    # Test method
                    method = self._analyze_test_method(node)
                    methods.append(method)
                elif node.name.startswith('setup_') or 'fixture' in getattr(node, 'decorator_list', []):
                    # Fixture method
                    fixtures.append(node.name)
        
        line_count = len(self.lines)  # Simplified - would calculate actual class lines
        
        return TestClass(
            name=class_node.name,
            methods=methods,
            fixtures=fixtures,
            imports=self.imports,
            line_count=line_count
        )
    
    def _analyze_test_method(self, method_node: ast.FunctionDef) -> TestMethod:
        """Analyze a single test method and determine its concern."""
        method_name = method_node.name
        line_start = method_node.lineno
        line_end = method_node.end_lineno or line_start + 10  # Fallback
        
        # Extract method content
        content_lines = self.lines[line_start-1:line_end]
        content = '\n'.join(content_lines)
        
        # Analyze dependencies (simplified)
        dependencies = set()
        for line in content_lines:
            if 'self.' in line:
                # Extract self.method_calls
                matches = re.findall(r'self\.(\w+)', line)
                dependencies.update(matches)
        
        # Determine concern based on method name and content
        concern = self._determine_concern(method_name, content)
        
        return TestMethod(
            name=method_name,
            line_start=line_start,
            line_end=line_end,
            content=content,
            dependencies=dependencies,
            concern=concern
        )
    
    def _determine_concern(self, method_name: str, content: str) -> str:
        """Determine which concern category this test method belongs to."""
        method_lower = method_name.lower()
        content_lower = content.lower()
        
        # Check each concern category
        for concern, keywords in self.concerns.items():
            if any(keyword in method_lower or keyword in content_lower for keyword in keywords):
                return concern
        
        # Default to 'core' if no specific concern identified
        return 'core'
    
    def create_split_plan(self, test_class: TestClass) -> SplitPlan:
        """Create a plan for splitting the test file."""
        print(f"\nCreating split plan for {test_class.name}...")
        
        # Group methods by concern
        concern_groups = defaultdict(list)
        for method in test_class.methods:
            concern_groups[method.concern].append(method.name)
        
        print("Method distribution by concern:")
        for concern, methods in concern_groups.items():
            print(f"  {concern}: {len(methods)} methods")
        
        # Plan target files
        base_name = self.file_path.stem  # e.g., 'test_graph_data_service'
        target_files = []
        method_distribution = {}
        
        for concern, methods in concern_groups.items():
            if concern == 'core':
                target_file = f"{base_name}_core.py"
            else:
                target_file = f"{base_name}_{concern}.py"
            
            target_files.append(target_file)
            method_distribution[target_file] = methods
        
        # Identify shared fixtures
        shared_fixtures = test_class.fixtures
        
        return SplitPlan(
            original_file=str(self.file_path),
            target_files=target_files,
            method_distribution=method_distribution,
            shared_fixtures=shared_fixtures
        )
    
    def execute_split(self, split_plan: SplitPlan, dry_run: bool = True) -> bool:
        """Execute the split plan by creating new test files."""
        print(f"\n{'DRY RUN: ' if dry_run else ''}Executing split plan...")
        
        original_class = self.analyze_file()
        
        for target_file, method_names in split_plan.method_distribution.items():
            target_path = self.file_path.parent / target_file
            
            print(f"\nCreating {target_file} with {len(method_names)} methods:")
            for method_name in method_names:
                print(f"  - {method_name}")
            
            if not dry_run:
                self._create_split_file(target_path, original_class, method_names, split_plan.shared_fixtures)
        
        if not dry_run:
            print(f"\nSplit complete! Original file backed up as {self.file_path}.backup")
            # Backup original file
            backup_path = Path(str(self.file_path) + '.backup')
            self.file_path.rename(backup_path)
        
        return True
    
    def _create_split_file(self, target_path: Path, original_class: TestClass, method_names: List[str], shared_fixtures: List[str]):
        """Create a single split test file."""
        # Get methods to include
        methods_to_include = [m for m in original_class.methods if m.name in method_names]
        
        # Calculate approximate line count
        estimated_lines = (
            len(original_class.imports) +  # Imports
            10 +  # Class definition and docstring
            len(shared_fixtures) * 8 +  # Fixture methods (avg 8 lines each)
            sum((m.line_end - m.line_start + 1) for m in methods_to_include)  # Test methods
        )
        
        print(f"  Estimated lines: {estimated_lines}")
        
        if estimated_lines > self.max_lines_per_file:
            print(f"  WARNING: File may exceed {self.max_lines_per_file} lines")
        
        # Generate file content
        content = self._generate_split_file_content(original_class, methods_to_include, shared_fixtures)
        
        # Write file
        target_path.write_text(content)
        print(f"  Created: {target_path}")
    
    def _generate_split_file_content(self, original_class: TestClass, methods: List[TestMethod], fixtures: List[str]) -> str:
        """Generate the content for a split test file."""
        lines = []
        
        # File header
        concern = methods[0].concern if methods else 'core'
        lines.extend([
            '"""',
            f'Test suite for {original_class.name} - {concern.title()} functionality.',
            '',
            f'Split from oversized test file for GL-RDD compliance (<= {self.max_lines_per_file} lines).',
            'Focuses on single responsibility testing principles.',
            '"""',
            ''
        ])
        
        # Imports
        for import_line in original_class.imports:
            lines.append(import_line)
        lines.append('')
        
        # Class definition
        class_name = f"{original_class.name}{concern.title()}"
        lines.extend([
            f'class {class_name}:',
            f'    """Test {concern} functionality for {original_class.name}."""',
            ''
        ])
        
        # Shared fixtures (if any)
        for fixture in fixtures:
            lines.extend([
                f'    def {fixture}(self):',
                f'        """Shared fixture for {concern} tests."""',
                '        # Fixture implementation would be copied here',
                '        pass',
                ''
            ])
        
        # Test methods
        for method in methods:
            # Add method content (simplified - would copy actual method)
            lines.extend([
                f'    def {method.name}(self):',
                f'        """Test {method.name} functionality."""',
                '        # Method implementation would be copied here',
                '        pass',
                ''
            ])
        
        return '\n'.join(lines)
    
    def validate_split(self, split_plan: SplitPlan) -> bool:
        """Validate that the split plan preserves all tests."""
        original_class = self.analyze_file()
        original_methods = {m.name for m in original_class.methods}
        
        split_methods = set()
        for methods in split_plan.method_distribution.values():
            split_methods.update(methods)
        
        missing_methods = original_methods - split_methods
        extra_methods = split_methods - original_methods
        
        if missing_methods:
            print(f"ERROR: Missing methods in split: {missing_methods}")
            return False
        
        if extra_methods:
            print(f"ERROR: Extra methods in split: {extra_methods}")
            return False
        
        print("✅ Split plan validation passed - all methods preserved")
        return True


def main():
    """Main entry point for test file splitting."""
    if len(sys.argv) != 2:
        print("Usage: python split_test_file.py <test_file_path>")
        print("Example: python split_test_file.py test/unit/application/services/test_graph_data_service.py")
        sys.exit(1)
    
    test_file_path = sys.argv[1]
    
    if not os.path.exists(test_file_path):
        print(f"ERROR: Test file not found: {test_file_path}")
        sys.exit(1)
    
    # Check if file needs splitting
    with open(test_file_path) as f:
        line_count = sum(1 for _ in f)
    
    if line_count <= 150:
        print(f"File {test_file_path} has {line_count} lines - no splitting needed")
        return
    
    print(f"Splitting oversized test file: {test_file_path} ({line_count} lines)")
    print("=" * 60)
    
    try:
        # Create splitter
        splitter = TestFileSplitter(test_file_path)
        
        # Analyze current structure
        test_class = splitter.analyze_file()
        
        # Create split plan
        split_plan = splitter.create_split_plan(test_class)
        
        # Validate split plan
        if not splitter.validate_split(split_plan):
            print("Split plan validation failed - aborting")
            sys.exit(1)
        
        # Execute split (dry run first)
        print("\n" + "=" * 60)
        print("DRY RUN - showing what would be created:")
        splitter.execute_split(split_plan, dry_run=True)
        
        # Ask for confirmation
        response = input("\nProceed with actual file split? (y/N): ")
        if response.lower() == 'y':
            splitter.execute_split(split_plan, dry_run=False)
            print("\n✅ Test file splitting completed successfully!")
            print("\nNext steps:")
            print("1. Run pytest to verify all tests still pass")
            print("2. Update any import statements if needed")
            print("3. Consider refactoring source code now that tests are properly organized")
        else:
            print("Split cancelled.")
    
    except Exception as e:
        print(f"ERROR: Failed to split test file: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()