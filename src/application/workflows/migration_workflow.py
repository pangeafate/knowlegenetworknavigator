"""
Migration workflow domain component.

Contains business rules and validation logic for data migration workflow.
Pure domain logic with no I/O operations or display utilities.
"""
from dataclasses import dataclass
from typing import List, Dict, Set, Optional
import logging

from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession

logger = logging.getLogger(__name__)


@dataclass
class MigrationPlan:
    """Represents a complete migration plan with validation rules."""
    messages: List[Message]
    persons: List[Person] 
    chat_sessions: List[ChatSession]
    enable_graph_import: bool = True
    enable_vector_import: bool = True
    create_relationships: bool = True


@dataclass
class MigrationValidationResult:
    """Result of migration plan validation."""
    is_valid: bool
    error_message: Optional[str] = None
    warnings: List[str] = None
    
    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []


@dataclass
class MigrationStatistics:
    """Statistical analysis of migration results."""
    graph_success_rate: float
    vector_success_rate: float
    overall_success_rate: float
    total_processed: int
    total_successful: int
    total_failed: int


class MigrationWorkflow:
    """
    Domain component for migration workflow business rules.
    
    Handles validation logic, workflow determination, and success assessment
    without any I/O operations or display formatting.
    """
    
    def validate_migration_plan(self, plan: MigrationPlan) -> MigrationValidationResult:
        """
        Validate migration plan according to business rules.
        
        Args:
            plan: MigrationPlan to validate
            
        Returns:
            MigrationValidationResult with validation outcome
        """
        # Rule 1: Cannot migrate empty dataset
        if not plan.messages and not plan.persons and not plan.chat_sessions:
            return MigrationValidationResult(
                is_valid=False,
                error_message="Cannot migrate empty dataset - at least one entity type required"
            )
        
        # Rule 2: All message authors must exist in persons
        person_ids = {person.user_id for person in plan.persons}
        for message in plan.messages:
            if message.author not in person_ids:
                return MigrationValidationResult(
                    is_valid=False,
                    error_message=f"Message {message.id} references unknown author: {message.author}"
                )
        
        # Rule 3: All message threads must exist in chat_sessions  
        thread_names = {session.chat_name for session in plan.chat_sessions}
        for message in plan.messages:
            if message.thread_id and message.thread_id not in thread_names:
                return MigrationValidationResult(
                    is_valid=False,
                    error_message=f"Message {message.id} references unknown thread: {message.thread_id}"
                )
        
        # Rule 4: If creating relationships, must enable graph import
        if plan.create_relationships and not plan.enable_graph_import:
            return MigrationValidationResult(
                is_valid=False,
                error_message="Cannot create relationships without enabling graph import"
            )
        
        return MigrationValidationResult(is_valid=True)
    
    def assess_migration_completion(self, graph_result, vector_result) -> bool:
        """
        Assess if migration completed successfully based on results.
        
        Args:
            graph_result: Graph import result object
            vector_result: Vector import result object
            
        Returns:
            True if migration considered successful
        """
        # Migration successful if all enabled imports succeeded
        if graph_result and not graph_result.success:
            return False
        
        if vector_result and not vector_result.success:
            return False
        
        return True
    
    def calculate_migration_statistics(self, graph_result, vector_result) -> MigrationStatistics:
        """
        Calculate comprehensive migration statistics.
        
        Args:
            graph_result: Graph import result object
            vector_result: Vector import result object
            
        Returns:
            MigrationStatistics with calculated metrics
        """
        graph_success_rate = 0.0
        vector_success_rate = 0.0
        total_processed = 0
        total_successful = 0
        total_failed = 0
        
        if graph_result:
            if graph_result.total_processed > 0:
                graph_success_rate = graph_result.success_count / graph_result.total_processed
            total_processed += graph_result.total_processed
            total_successful += graph_result.success_count
            total_failed += graph_result.failure_count
        
        if vector_result:
            if vector_result.total_processed > 0:
                vector_success_rate = vector_result.success_count / vector_result.total_processed
            total_processed += vector_result.total_processed
            total_successful += vector_result.success_count
            total_failed += vector_result.failure_count
        
        overall_success_rate = 0.0
        if total_processed > 0:
            overall_success_rate = total_successful / total_processed
        
        return MigrationStatistics(
            graph_success_rate=graph_success_rate,
            vector_success_rate=vector_success_rate,
            overall_success_rate=overall_success_rate,
            total_processed=total_processed,
            total_successful=total_successful,
            total_failed=total_failed
        )
    
    def determine_workflow_steps(self, plan: MigrationPlan) -> List[str]:
        """
        Determine workflow steps based on migration plan configuration.
        
        Args:
            plan: MigrationPlan with configuration
            
        Returns:
            List of workflow steps to execute
        """
        steps = ["validate_data"]
        
        if plan.enable_graph_import:
            if plan.persons:
                steps.append("import_persons_to_graph")
            if plan.messages:
                steps.append("import_messages_to_graph")
        
        if plan.enable_vector_import:
            if plan.persons:
                steps.append("import_persons_to_vector")
            if plan.messages:
                steps.append("import_messages_to_vector")
        
        if plan.create_relationships and plan.enable_graph_import:
            steps.append("create_relationships")
        
        return steps
    
    def validate_entity_consistency(self, plan: MigrationPlan) -> List[str]:
        """
        Validate entity consistency and return warnings.
        
        Args:
            plan: MigrationPlan to check for consistency
            
        Returns:
            List of warning messages about potential inconsistencies
        """
        warnings = []
        
        # Check person message counts match actual messages
        person_message_counts = {}
        for message in plan.messages:
            author = message.author
            person_message_counts[author] = person_message_counts.get(author, 0) + 1
        
        for person in plan.persons:
            actual_count = person_message_counts.get(person.user_id, 0)
            if person.message_count != actual_count:
                warnings.append(
                    f"Person {person.user_id} message_count ({person.message_count}) "
                    f"doesn't match actual messages ({actual_count})"
                )
        
        # Check thread message counts
        thread_message_counts = {}
        for message in plan.messages:
            if message.thread_id:
                thread_id = message.thread_id
                thread_message_counts[thread_id] = thread_message_counts.get(thread_id, 0) + 1
        
        for session in plan.chat_sessions:
            actual_count = thread_message_counts.get(session.chat_name, 0)
            if session.message_count != actual_count:
                warnings.append(
                    f"Thread {session.chat_name} message_count ({session.message_count}) "
                    f"doesn't match actual messages ({actual_count})"
                )
        
        return warnings