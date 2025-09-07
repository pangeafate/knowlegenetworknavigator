#!/usr/bin/env python3
"""
Mutation Testing Runner for Critical Modules
Phase 2, Step 8: Execute targeted mutation testing on business logic

This script runs mutation testing on critical modules to identify
weak tests and ensure 80%+ mutant kill rate on critical paths.
"""

import subprocess
import sys
import json
import time
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class MutationResult:
    """Results from mutation testing a single module."""
    module_name: str
    file_path: str
    total_mutants: int
    killed_mutants: int
    survived_mutants: int
    timeout_mutants: int
    kill_rate: float
    execution_time_seconds: float
    surviving_mutant_details: List[Dict[str, Any]]

@dataclass
class MutationTestSuite:
    """Complete mutation testing results for all critical modules."""
    total_modules: int
    total_mutants: int
    total_killed: int
    total_survived: int
    overall_kill_rate: float
    module_results: List[MutationResult]
    execution_time_seconds: float

class MutationTestRunner:
    """Runner for executing mutation tests on critical modules."""
    
    # Critical modules as defined in requirements
    CRITICAL_MODULES = {
        'neo4j_client': {
            'path': 'src/infrastructure/databases/neo4j/neo4j_client.py',
            'test_pattern': 'test/unit/infrastructure/test_neo4j_client.py'
        },
        'telegram_parsing': {
            'path': 'src/application/services/telegram_parsing_service.py', 
            'test_pattern': 'test/unit/services/test_telegram_parsing_service.py'
        },
        'vector_manager': {
            'path': 'src/infrastructure/embeddings/storage/vector_manager.py',
            'test_pattern': 'test/unit/embeddings/test_vector_manager_*.py'
        },
        'graph_routes': {
            'path': 'src/presentation/web/graph_routes.py',
            'test_pattern': 'test/unit/web/test_graph_routes.py'
        }
    }
    
    def __init__(self, project_root: Path):
        """Initialize mutation test runner."""
        self.project_root = project_root
        self.results_dir = project_root / "mutation_testing" / "results"
        self.results_dir.mkdir(exist_ok=True)
        
    def run_all_modules(self) -> MutationTestSuite:
        """Run mutation testing on all critical modules."""
        logger.info("=== Starting Mutation Testing on Critical Modules ===")
        start_time = time.time()
        
        module_results = []
        for module_name, config in self.CRITICAL_MODULES.items():
            logger.info(f"Running mutation tests for {module_name}...")
            result = self.run_module_mutations(module_name, config)
            module_results.append(result)
            
        total_time = time.time() - start_time
        
        # Calculate overall statistics
        total_mutants = sum(r.total_mutants for r in module_results)
        total_killed = sum(r.killed_mutants for r in module_results)
        overall_kill_rate = total_killed / total_mutants if total_mutants > 0 else 0.0
        
        suite_result = MutationTestSuite(
            total_modules=len(self.CRITICAL_MODULES),
            total_mutants=total_mutants,
            total_killed=total_killed, 
            total_survived=total_mutants - total_killed,
            overall_kill_rate=overall_kill_rate,
            module_results=module_results,
            execution_time_seconds=total_time
        )
        
        self._save_results(suite_result)
        self._print_summary(suite_result)
        
        return suite_result
    
    def run_module_mutations(self, module_name: str, config: Dict[str, str]) -> MutationResult:
        """Run mutation testing on a specific module."""
        module_path = self.project_root / config['path']
        
        if not module_path.exists():
            logger.warning(f"Module not found: {module_path}")
            return MutationResult(
                module_name=module_name,
                file_path=str(module_path),
                total_mutants=0, killed_mutants=0, survived_mutants=0, timeout_mutants=0,
                kill_rate=0.0, execution_time_seconds=0.0, surviving_mutant_details=[]
            )
        
        start_time = time.time()
        
        try:
            # Run mutmut on the specific module
            cmd = [
                sys.executable, "-m", "mutmut", "run",
                "--paths-to-mutate", str(module_path),
                "--runner", "python -m pytest -x --tb=short",
                "--use-coverage",
                "--no-progress"
            ]
            
            logger.info(f"Executing: {' '.join(cmd)}")
            
            # Run the mutation testing
            result = subprocess.run(
                cmd, 
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout per module
            )
            
            # Parse results
            mutant_results = self._parse_mutmut_results()
            surviving_mutants = self._get_surviving_mutants()
            
            execution_time = time.time() - start_time
            
            total_mutants = len(mutant_results) if mutant_results else 0
            killed_mutants = len([m for m in mutant_results if m.get('status') == 'killed']) if mutant_results else 0
            survived_mutants = len([m for m in mutant_results if m.get('status') == 'survived']) if mutant_results else 0
            timeout_mutants = len([m for m in mutant_results if m.get('status') == 'timeout']) if mutant_results else 0
            
            kill_rate = killed_mutants / total_mutants if total_mutants > 0 else 0.0
            
            return MutationResult(
                module_name=module_name,
                file_path=str(module_path),
                total_mutants=total_mutants,
                killed_mutants=killed_mutants,
                survived_mutants=survived_mutants,
                timeout_mutants=timeout_mutants, 
                kill_rate=kill_rate,
                execution_time_seconds=execution_time,
                surviving_mutant_details=surviving_mutants
            )
            
        except subprocess.TimeoutExpired:
            logger.error(f"Mutation testing timed out for {module_name}")
            return MutationResult(
                module_name=module_name, file_path=str(module_path),
                total_mutants=0, killed_mutants=0, survived_mutants=0, timeout_mutants=0,
                kill_rate=0.0, execution_time_seconds=300.0, surviving_mutant_details=[]
            )
        except Exception as e:
            logger.error(f"Error running mutations for {module_name}: {e}")
            return MutationResult(
                module_name=module_name, file_path=str(module_path),
                total_mutants=0, killed_mutants=0, survived_mutants=0, timeout_mutants=0,
                kill_rate=0.0, execution_time_seconds=0.0, surviving_mutant_details=[]
            )
    
    def _parse_mutmut_results(self) -> Optional[List[Dict[str, Any]]]:
        """Parse mutmut results from cache/results."""
        try:
            # mutmut stores results in .mutmut-cache
            cache_path = self.project_root / ".mutmut-cache"
            if not cache_path.exists():
                return None
            
            # Try to get results using mutmut show
            result = subprocess.run(
                [sys.executable, "-m", "mutmut", "results"],
                cwd=self.project_root,
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                # Parse the output - this is a simplified parser
                lines = result.stdout.strip().split('\n')
                results = []
                for line in lines:
                    if 'KILLED' in line or 'SURVIVED' in line or 'TIMEOUT' in line:
                        # Extract basic info from line
                        parts = line.split()
                        if len(parts) >= 3:
                            status = parts[1].lower()
                            mutant_id = parts[0] if parts[0].isdigit() else "unknown"
                            results.append({
                                'id': mutant_id,
                                'status': status,
                                'line': line
                            })
                return results
                
        except Exception as e:
            logger.warning(f"Could not parse mutmut results: {e}")
        
        return None
    
    def _get_surviving_mutants(self) -> List[Dict[str, Any]]:
        """Get details about surviving mutants for analysis."""
        surviving_mutants = []
        
        try:
            # Get surviving mutants details
            result = subprocess.run(
                [sys.executable, "-m", "mutmut", "show"],
                cwd=self.project_root,
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                # This would need more sophisticated parsing based on mutmut output format
                # For now, return basic structure
                surviving_mutants.append({
                    'mutant_info': 'See mutmut show output for details',
                    'recommendation': 'Add specific test cases to catch this logical error'
                })
                
        except Exception as e:
            logger.warning(f"Could not get surviving mutant details: {e}")
        
        return surviving_mutants
    
    def _save_results(self, results: MutationTestSuite) -> None:
        """Save mutation testing results to JSON file."""
        results_file = self.results_dir / f"mutation_results_{int(time.time())}.json"
        
        with open(results_file, 'w') as f:
            json.dump(asdict(results), f, indent=2)
        
        logger.info(f"Results saved to: {results_file}")
    
    def _print_summary(self, results: MutationTestSuite) -> None:
        """Print detailed summary of mutation testing results."""
        print("\n" + "="*80)
        print("MUTATION TESTING RESULTS - PHASE 2 STEP 8")
        print("="*80)
        
        print(f"Overall Kill Rate: {results.overall_kill_rate:.1%}")
        print(f"Total Mutants: {results.total_mutants}")
        print(f"Killed: {results.total_killed}")
        print(f"Survived: {results.total_survived}")
        print(f"Execution Time: {results.execution_time_seconds:.1f}s")
        
        # Success criteria check
        success_threshold = 0.80
        if results.overall_kill_rate >= success_threshold:
            print(f"✓ SUCCESS: Kill rate {results.overall_kill_rate:.1%} exceeds {success_threshold:.0%} threshold")
        else:
            print(f"✗ FAILURE: Kill rate {results.overall_kill_rate:.1%} below {success_threshold:.0%} threshold")
        
        print("\nPer-Module Results:")
        print("-" * 60)
        
        for result in results.module_results:
            status = "✓" if result.kill_rate >= success_threshold else "✗"
            print(f"{status} {result.module_name:20} {result.kill_rate:.1%} "
                  f"({result.killed_mutants}/{result.total_mutants} killed)")
            
            if result.survived_mutants > 0:
                print(f"   ⚠ {result.survived_mutants} surviving mutants - review test coverage")
        
        print("\nRecommendations:")
        print("-" * 60)
        
        for result in results.module_results:
            if result.kill_rate < success_threshold:
                print(f"• {result.module_name}: Add tests to catch logical errors in business logic")
                print(f"  - Focus on conditional logic, boundary conditions, and error handling")
                
        if results.overall_kill_rate >= success_threshold:
            print("• Overall test quality is strong - mutation testing goals achieved!")
        else:
            print("• Priority: Improve test coverage for surviving mutants")
            print("• Review test assertions to ensure they validate business logic, not just coverage")

def main():
    """Main entry point for mutation testing."""
    project_root = Path(__file__).parent.parent
    
    runner = MutationTestRunner(project_root)
    results = runner.run_all_modules()
    
    # Return appropriate exit code
    if results.overall_kill_rate >= 0.80:
        sys.exit(0)  # Success
    else:
        sys.exit(1)  # Failure - need better tests

if __name__ == "__main__":
    main()