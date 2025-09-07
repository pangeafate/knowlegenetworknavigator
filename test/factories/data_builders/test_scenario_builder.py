"""
Test scenario builder for complete test scenario creation.

Provides builders for creating comprehensive test scenarios with realistic
data volumes, behavior patterns, system constraints, and error conditions.
"""
import random
from dataclasses import dataclass, field
from datetime import timedelta
from typing import List, Dict, Any

from .shared_dataclasses import MessageFactory, PersonFactory, EmbeddingFactory, Message, Person


@dataclass
class TestScenarioResult:
    """Result of building a complete test scenario."""
    type: str
    test_messages: List[Message] = field(default_factory=list)
    test_users: List[Person] = field(default_factory=list)
    test_vectors: List[List[float]] = field(default_factory=list)
    message_frequency_distribution: Dict[str, float] = field(default_factory=dict)
    user_activity_patterns: Dict[str, Any] = field(default_factory=dict)
    memory_constraints: Dict[str, Any] = field(default_factory=dict)
    performance_requirements: Dict[str, Any] = field(default_factory=dict)
    expected_outcomes: List[str] = field(default_factory=list)
    load_pattern: str = ""
    ramp_up_duration: timedelta = field(default_factory=timedelta)
    performance_targets: Dict[str, float] = field(default_factory=dict)
    edge_cases: List[str] = field(default_factory=list)
    error_conditions: List[str] = field(default_factory=list)
    recovery_expectations: List[str] = field(default_factory=list)
    test_data: Dict[str, List[Any]] = field(default_factory=dict)


class TestScenarioBuilder:
    """Builder for complete test scenarios."""
    
    def __init__(self):
        self._scenario_type = "general"
        self._data_volume = "small"
        self._has_realistic_behavior = False
        self._has_system_constraints = False
        self._has_expected_outcomes = False
        self._load_patterns = "constant"
        self._performance_targets = {}
        self._edge_cases = []
        self._has_error_conditions = False
        self._has_recovery_expectations = False
    
    def with_scenario_type(self, scenario_type: str) -> 'TestScenarioBuilder':
        self._scenario_type = scenario_type
        return self
    
    def with_test_data_volume(self, volume: str) -> 'TestScenarioBuilder':
        self._data_volume = volume
        return self
    
    def with_realistic_user_behavior(self) -> 'TestScenarioBuilder':
        self._has_realistic_behavior = True
        return self
    
    def with_system_constraints(self) -> 'TestScenarioBuilder':
        self._has_system_constraints = True
        return self
    
    def with_expected_outcomes(self) -> 'TestScenarioBuilder':
        self._has_expected_outcomes = True
        return self
    
    def with_load_patterns(self, pattern: str) -> 'TestScenarioBuilder':
        self._load_patterns = pattern
        return self
    
    def with_performance_targets(self, targets: Dict[str, float]) -> 'TestScenarioBuilder':
        self._performance_targets = targets
        return self
    
    def with_edge_cases(self, edge_cases: List[str]) -> 'TestScenarioBuilder':
        self._edge_cases = edge_cases
        return self
    
    def with_error_conditions(self) -> 'TestScenarioBuilder':
        self._has_error_conditions = True
        return self
    
    def with_recovery_expectations(self) -> 'TestScenarioBuilder':
        self._has_recovery_expectations = True
        return self
    
    def build(self) -> TestScenarioResult:
        # Determine data volumes
        volume_mapping = {
            "small": (50, 5, 100),
            "medium": (500, 20, 1000),
            "large": (5000, 100, 10000)
        }
        message_count, user_count, vector_count = volume_mapping.get(self._data_volume, (50, 5, 100))
        
        # Create test data
        test_messages = MessageFactory.create_batch(message_count)
        test_users = PersonFactory.create_batch(user_count)
        test_vectors = EmbeddingFactory.create_realistic_embedding_batch(vector_count)
        
        # Create behavior patterns
        message_frequency_distribution = {}
        user_activity_patterns = {}
        
        if self._has_realistic_behavior:
            message_frequency_distribution = self._create_frequency_distribution()
            user_activity_patterns = self._create_activity_patterns()
        
        # Create system constraints
        memory_constraints = {}
        performance_requirements = {}
        
        if self._has_system_constraints:
            memory_constraints = {"max_memory_mb": 1024, "gc_threshold": 0.8}
            performance_requirements = {"max_latency_ms": 100, "min_throughput": 1000}
        
        # Create expected outcomes
        expected_outcomes = []
        if self._has_expected_outcomes:
            expected_outcomes = self._create_expected_outcomes()
        
        # Create load pattern details
        ramp_up_duration = timedelta()
        if self._load_patterns == "gradual_ramp_up":
            ramp_up_duration = timedelta(minutes=10)
        
        # Create edge case data
        test_data = {}
        if self._edge_cases:
            test_data = self._create_edge_case_data()
        
        # Create error conditions
        error_conditions = []
        recovery_expectations = []
        
        if self._has_error_conditions:
            error_conditions = ["network_timeout", "memory_overflow", "invalid_input"]
        
        if self._has_recovery_expectations:
            recovery_expectations = ["graceful_degradation", "automatic_retry", "error_logging"]
        
        return TestScenarioResult(
            type=self._scenario_type,
            test_messages=test_messages,
            test_users=test_users,
            test_vectors=test_vectors,
            message_frequency_distribution=message_frequency_distribution,
            user_activity_patterns=user_activity_patterns,
            memory_constraints=memory_constraints,
            performance_requirements=performance_requirements,
            expected_outcomes=expected_outcomes,
            load_pattern=self._load_patterns,
            ramp_up_duration=ramp_up_duration,
            performance_targets=self._performance_targets,
            edge_cases=self._edge_cases,
            error_conditions=error_conditions,
            recovery_expectations=recovery_expectations,
            test_data=test_data
        )
    
    def _create_frequency_distribution(self) -> Dict[str, float]:
        return {
            "high_frequency": 0.1,
            "medium_frequency": 0.6,
            "low_frequency": 0.3
        }
    
    def _create_activity_patterns(self) -> Dict[str, Any]:
        return {
            "peak_hours": [9, 10, 11, 14, 15, 16],
            "low_activity_hours": [0, 1, 2, 3, 4, 5, 22, 23],
            "weekly_pattern": "weekday_heavy",
            "seasonal_variation": 0.2
        }
    
    def _create_expected_outcomes(self) -> List[str]:
        return [
            "all_messages_processed",
            "no_data_loss",
            "performance_targets_met",
            "proper_error_handling",
            "resource_cleanup"
        ]
    
    def _create_edge_case_data(self) -> Dict[str, List[Any]]:
        data = {}
        
        for edge_case in self._edge_cases:
            if edge_case == "empty_input":
                data[edge_case] = [[], "", None, {}]
            elif edge_case == "malformed_data":
                data[edge_case] = [
                    {"incomplete": "data"},
                    "invalid json string",
                    [1, 2, "mixed", None],
                ]
            elif edge_case == "memory_pressure":
                # Create large data structures
                large_list = list(range(10000))
                large_dict = {f"key_{i}": f"value_{i}" * 100 for i in range(1000)}
                data[edge_case] = [large_list, large_dict]
        
        return data