"""
Stateful property-based tests for workflow state machines.

Tests complex workflow state transitions using Hypothesis stateful testing
to verify that workflows maintain consistency across sequences of operations.
"""
import pytest
from pathlib import Path
from typing import List, Dict, Set, Optional, Any
from unittest.mock import Mock, patch
from hypothesis import given, strategies as st, assume, settings, HealthCheck
from hypothesis.stateful import RuleBasedStateMachine, rule, initialize, precondition, multiple
import logging

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from src.application.workflows.embedding_workflow import (
    EmbeddingWorkflow, EmbeddingPlan, EmbeddingValidationResult, 
    EmbeddingProcessingSteps, EmbeddingStatistics
)
from src.domain.entities.message import Message, MessageType
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession


# Custom strategies for stateful testing
@st.composite
def valid_message_strategy(draw) -> Message:
    """Generate valid Message for workflow testing."""
    from datetime import datetime, timezone
    
    message_id = draw(st.text(min_size=1, max_size=20, alphabet="abcdefghijklmnopqrstuvwxyz0123456789"))
    content = draw(st.text(min_size=1, max_size=200))
    author = draw(st.text(min_size=1, max_size=50, alphabet="abcdefghijklmnopqrstuvwxyz0123456789"))
    msg_type = draw(st.sampled_from([MessageType.USER, MessageType.SERVICE]))
    timestamp = datetime.now(timezone.utc)
    
    return Message(
        id=message_id,
        content=content,
        author=author,
        message_type=msg_type,
        timestamp=timestamp
    )


@st.composite
def valid_person_strategy(draw) -> Person:
    """Generate valid Person for workflow testing."""
    from datetime import datetime, timezone, timedelta
    
    user_id = draw(st.text(min_size=1, max_size=20, alphabet="abcdefghijklmnopqrstuvwxyz0123456789"))
    name = draw(st.text(min_size=1, max_size=50))
    
    # Create reasonable timestamps
    now = datetime.now(timezone.utc)
    first_seen = now - timedelta(days=draw(st.integers(min_value=1, max_value=365)))
    last_seen = first_seen + timedelta(days=draw(st.integers(min_value=0, max_value=30)))
    message_count = draw(st.integers(min_value=0, max_value=1000))
    
    return Person(
        name=name,
        user_id=user_id,
        first_seen=first_seen,
        last_seen=last_seen,
        message_count=message_count
    )


class EmbeddingWorkflowStateMachine(RuleBasedStateMachine):
    """
    Stateful testing machine for embedding workflow state transitions.
    
    Tests that workflow state transitions maintain consistency and
    business rules across complex sequences of operations.
    """
    
    def __init__(self):
        super().__init__()
        self.workflow = EmbeddingWorkflow()
        self.current_plan: Optional[EmbeddingPlan] = None
        self.validation_result: Optional[EmbeddingValidationResult] = None
        self.processing_steps: List[str] = []
        self.messages: List[Message] = []
        self.persons: List[Person] = []
        self.sessions: List[ChatSession] = []
        
        # State tracking
        self.plan_validated = False
        self.steps_determined = False
        self.statistics_calculated = False
        
        # Configuration state
        self.message_embedding_enabled = True
        self.profile_building_enabled = True
        self.quality_validation_enabled = True
        
        # Invariant tracking
        self.invariant_violations = []
    
    @initialize()
    def setup(self):
        """Initialize the state machine with clean state."""
        self.messages = []
        self.persons = []
        self.sessions = []
        self.current_plan = None
        self.validation_result = None
        self.processing_steps = []
        self.plan_validated = False
        self.steps_determined = False
        self.statistics_calculated = False
        self.invariant_violations = []
    
    @rule(message=valid_message_strategy())
    def add_message(self, message: Message):
        """Add a message to the workflow state."""
        # Stateful operation: adding messages
        self.messages.append(message)
        
        # Invalidate dependent state
        self.plan_validated = False
        self.steps_determined = False
        self.statistics_calculated = False
        
        # Invariant: Messages should always be valid after addition
        assert message.content is not None, "Message content should not be None"
        assert message.id is not None, "Message ID should not be None"
        assert len(message.content.strip()) > 0, "Message content should not be empty"
    
    @rule(person=valid_person_strategy())
    def add_person(self, person: Person):
        """Add a person to the workflow state."""
        # Avoid duplicate person IDs
        if any(p.user_id == person.user_id for p in self.persons):
            return
        
        # Stateful operation: adding persons
        self.persons.append(person)
        
        # Invalidate dependent state
        self.plan_validated = False
        self.steps_determined = False
        
        # Invariant: Person should always be valid after addition
        assert person.user_id is not None, "Person user_id should not be None"
        assert person.name is not None, "Person name should not be None"
    
    @rule(enable=st.booleans())
    def toggle_message_embedding(self, enable: bool):
        """Toggle message embedding configuration."""
        self.message_embedding_enabled = enable
        
        # Invalidate dependent state
        self.plan_validated = False
        self.steps_determined = False
    
    @rule(enable=st.booleans())
    def toggle_profile_building(self, enable: bool):
        """Toggle profile building configuration."""
        self.profile_building_enabled = enable
        
        # Invalidate dependent state
        self.plan_validated = False
        self.steps_determined = False
        
        # Business rule: quality validation requires profile building
        if not enable:
            self.quality_validation_enabled = False
    
    @rule(enable=st.booleans())
    def toggle_quality_validation(self, enable: bool):
        """Toggle quality validation configuration."""
        # Business rule: quality validation requires profile building
        if enable and not self.profile_building_enabled:
            return  # Skip this operation to maintain invariant
        
        self.quality_validation_enabled = enable
        
        # Invalidate dependent state
        self.plan_validated = False
        self.steps_determined = False
    
    @rule()
    @precondition(lambda self: len(self.messages) > 0)
    def create_embedding_plan(self):
        """Create an embedding plan from current state."""
        # Stateful operation: create plan
        self.current_plan = EmbeddingPlan(
            messages=self.messages.copy(),
            persons=self.persons.copy(),
            sessions=self.sessions.copy(),
            enable_message_embedding=self.message_embedding_enabled,
            enable_profile_building=self.profile_building_enabled,
            quality_validation=self.quality_validation_enabled
        )
        
        # Reset validation state since plan changed
        self.plan_validated = False
        self.validation_result = None
        self.steps_determined = False
        self.processing_steps = []
        
        # Invariant: Plan should contain all current state
        assert len(self.current_plan.messages) == len(self.messages), "Plan should contain all messages"
        assert len(self.current_plan.persons) == len(self.persons), "Plan should contain all persons"
    
    @rule()
    @precondition(lambda self: self.current_plan is not None and not self.plan_validated)
    def validate_plan(self):
        """Validate the current embedding plan."""
        # Stateful operation: validate plan
        self.validation_result = self.workflow.validate_embedding_plan(self.current_plan)
        self.plan_validated = True
        
        # Invariant: Validation result should be consistent
        assert isinstance(self.validation_result, EmbeddingValidationResult), "Should return validation result"
        
        # Business rule invariants
        if not self.current_plan.messages:
            assert not self.validation_result.is_valid, "Empty messages should fail validation"
        
        if self.current_plan.quality_validation and not self.current_plan.enable_profile_building:
            assert not self.validation_result.is_valid, "Quality validation without profiles should fail"
        
        # Check author consistency for profile building
        if self.current_plan.enable_profile_building and self.validation_result.is_valid:
            person_ids = {p.user_id for p in self.current_plan.persons}
            for message in self.current_plan.messages:
                if message.author not in person_ids:
                    # Should have failed validation
                    assert not self.validation_result.is_valid, f"Missing author {message.author} should fail validation"
    
    @rule()
    @precondition(lambda self: self.current_plan is not None and not self.steps_determined)
    def determine_processing_steps(self):
        """Determine processing steps for current plan."""
        # Stateful operation: determine steps
        self.processing_steps = self.workflow.determine_embedding_steps(self.current_plan)
        self.steps_determined = True
        
        # Invariant: Steps should always include basic operations
        assert "validate_data" in self.processing_steps, "Should always include data validation"
        assert "finalize_results" in self.processing_steps, "Should always include finalization"
        
        # Configuration-dependent step invariants
        if self.current_plan.enable_message_embedding:
            assert "process_message_embeddings" in self.processing_steps, "Should include message embedding"
        
        if self.current_plan.enable_profile_building:
            assert "build_person_profiles" in self.processing_steps, "Should include profile building"
        
        if self.current_plan.quality_validation:
            assert "validate_quality" in self.processing_steps, "Should include quality validation"
        
        # Step ordering invariant
        assert self.processing_steps[0] == "validate_data", "Data validation should be first"
        assert self.processing_steps[-1] == "finalize_results", "Finalization should be last"
    
    @rule()
    @precondition(lambda self: len(self.messages) > 0 and len(self.persons) > 0)
    def validate_consistency(self):
        """Validate consistency between messages and persons."""
        # Stateful operation: consistency check
        warnings = self.workflow.validate_embedding_consistency(self.messages, self.persons)
        
        # Invariant: Should always return a list
        assert isinstance(warnings, list), "Should return list of warnings"
        
        # Check warning content consistency
        person_ids = {p.user_id for p in self.persons}
        authors_without_persons = set()
        
        for message in self.messages:
            if message.author not in person_ids:
                authors_without_persons.add(message.author)
        
        if authors_without_persons:
            # Should have at least one warning about missing authors
            assert any("authors without person records" in warning for warning in warnings), \
                "Should warn about missing person records"
    
    @rule()
    @precondition(lambda self: self.current_plan is not None)
    def calculate_complexity(self):
        """Calculate processing complexity for current plan."""
        # Stateful operation: complexity calculation
        complexity = self.workflow.estimate_processing_complexity(self.current_plan)
        
        # Invariant: Complexity should be non-negative
        assert complexity >= 0, "Complexity should be non-negative"
        
        # Complexity should increase with more messages
        base_complexity = len(self.current_plan.messages) * 0.1
        expected_complexity = base_complexity
        
        if self.current_plan.enable_profile_building:
            expected_complexity += len(self.current_plan.persons) * 0.5
        
        if self.current_plan.quality_validation:
            expected_complexity += len(self.current_plan.messages) * 0.05
        
        # Allow small floating point differences
        assert abs(complexity - expected_complexity) < 1e-10, \
            f"Complexity {complexity} should match expected {expected_complexity}"
    
    @rule()
    def check_global_invariants(self):
        """Check global state invariants that should always hold."""
        # Invariant: Quality validation requires profile building
        if self.quality_validation_enabled:
            assert self.profile_building_enabled, \
                "Quality validation should not be enabled without profile building"
        
        # Invariant: Message IDs should be unique
        message_ids = [m.id for m in self.messages]
        assert len(message_ids) == len(set(message_ids)), "Message IDs should be unique"
        
        # Invariant: Person IDs should be unique
        person_ids = [p.user_id for p in self.persons]
        assert len(person_ids) == len(set(person_ids)), "Person IDs should be unique"
        
        # Invariant: All messages should have non-empty content
        for message in self.messages:
            assert message.content and message.content.strip(), \
                f"Message {message.id} should have non-empty content"
        
        # Invariant: Plan consistency with current state
        if self.current_plan is not None:
            assert self.current_plan.enable_message_embedding == self.message_embedding_enabled
            assert self.current_plan.enable_profile_building == self.profile_building_enabled
            assert self.current_plan.quality_validation == self.quality_validation_enabled


# Concrete test class using the state machine
class TestEmbeddingWorkflowStateful:
    """Test class for stateful embedding workflow testing."""
    
    @settings(
        max_examples=20, 
        stateful_step_count=50,
        deadline=10000,
        suppress_health_check=[HealthCheck.large_base_example]
    )
    def test_embedding_workflow_state_machine_invariants(self):
        """
        Stateful test for embedding workflow invariants.
        
        This test runs the state machine through random sequences of operations
        and verifies that all invariants hold throughout the execution.
        """
        # This will be automatically executed by Hypothesis
        pass  # The state machine itself contains all the test logic
    
    def test_workflow_validation_business_rules(self):
        """
        Test specific business rule invariants for workflow validation.
        """
        workflow = EmbeddingWorkflow()
        
        # Test empty plan invariant
        empty_plan = EmbeddingPlan(messages=[], persons=[], sessions=[])
        result = workflow.validate_embedding_plan(empty_plan)
        assert not result.is_valid, "Empty plan should be invalid"
        
        # Test quality validation business rule
        from datetime import datetime, timezone
        
        message = Message(
            id="test", 
            content="test content", 
            author="author1",
            message_type=MessageType.USER,
            timestamp=datetime.now(timezone.utc)
        )
        person = Person(
            name="Test Author",
            user_id="author1", 
            first_seen=datetime.now(timezone.utc),
            last_seen=datetime.now(timezone.utc),
            message_count=1
        )
        
        plan_with_quality_no_profiles = EmbeddingPlan(
            messages=[message],
            persons=[person],
            sessions=[],
            enable_profile_building=False,
            quality_validation=True
        )
        
        result = workflow.validate_embedding_plan(plan_with_quality_no_profiles)
        assert not result.is_valid, "Quality validation without profiles should be invalid"
    
    def test_workflow_steps_configuration_invariants(self):
        """
        Test that workflow steps are correctly determined based on configuration.
        """
        workflow = EmbeddingWorkflow()
        from datetime import datetime, timezone
        
        message = Message(
            id="test", 
            content="test content", 
            author="author1",
            message_type=MessageType.USER,
            timestamp=datetime.now(timezone.utc)
        )
        person = Person(
            name="Test Author",
            user_id="author1", 
            first_seen=datetime.now(timezone.utc),
            last_seen=datetime.now(timezone.utc),
            message_count=1
        )
        
        # Test minimal configuration
        minimal_plan = EmbeddingPlan(
            messages=[message],
            persons=[person],
            sessions=[],
            enable_message_embedding=True,
            enable_profile_building=False,
            quality_validation=False
        )
        
        steps = workflow.determine_embedding_steps(minimal_plan)
        expected_steps = ["validate_data", "process_message_embeddings", "finalize_results"]
        assert steps == expected_steps, f"Minimal steps should be {expected_steps}, got {steps}"
        
        # Test full configuration
        full_plan = EmbeddingPlan(
            messages=[message],
            persons=[person],
            sessions=[],
            enable_message_embedding=True,
            enable_profile_building=True,
            quality_validation=True
        )
        
        full_steps = workflow.determine_embedding_steps(full_plan)
        expected_full_steps = [
            "validate_data", 
            "process_message_embeddings", 
            "build_person_profiles", 
            "validate_quality", 
            "finalize_results"
        ]
        assert full_steps == expected_full_steps, f"Full steps should be {expected_full_steps}, got {full_steps}"


# Configure Hypothesis to run the state machine
TestWorkflowStateMachine = EmbeddingWorkflowStateMachine.TestCase

# Settings for the state machine
TestWorkflowStateMachine.settings = settings(
    max_examples=10, 
    stateful_step_count=20,
    deadline=8000,
    suppress_health_check=[HealthCheck.large_base_example]
)