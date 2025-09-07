"""
Embedding workflow domain component.

Contains business rules and validation logic for embedding pipeline workflow.
Pure domain logic with no I/O operations or display utilities.
"""
from dataclasses import dataclass
from typing import List, Dict, Optional
import logging

from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession

logger = logging.getLogger(__name__)


@dataclass
class EmbeddingPlan:
    """Represents a complete embedding processing plan with validation rules."""
    messages: List[Message]
    persons: List[Person] 
    sessions: List[ChatSession]
    enable_message_embedding: bool = True
    enable_profile_building: bool = True
    quality_validation: bool = True


@dataclass
class EmbeddingValidationResult:
    """Result of embedding plan validation."""
    is_valid: bool
    error_message: Optional[str] = None
    warnings: List[str] = None
    
    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []


@dataclass
class EmbeddingProcessingSteps:
    """Represents the processing steps for embedding workflow."""
    steps: List[str]
    estimated_time: Optional[float] = None
    complexity_score: Optional[float] = None


@dataclass
class EmbeddingStatistics:
    """Statistical analysis of embedding processing results."""
    message_success_rate: float
    profile_success_rate: float
    overall_success_rate: float
    total_processed: int
    total_successful: int
    total_failed: int


class EmbeddingWorkflow:
    """
    Domain component for embedding workflow business rules.
    
    Handles validation logic, workflow determination, and success assessment
    without any I/O operations or display formatting.
    """
    
    def validate_embedding_plan(self, plan: EmbeddingPlan) -> EmbeddingValidationResult:
        """
        Validate embedding plan according to business rules.
        
        Args:
            plan: EmbeddingPlan to validate
            
        Returns:
            EmbeddingValidationResult with validation outcome
        """
        # Rule 1: Cannot process empty dataset
        if not plan.messages and not plan.persons and not plan.sessions:
            return EmbeddingValidationResult(
                is_valid=False,
                error_message="Cannot process empty dataset - at least messages required for embedding"
            )
        
        # Rule 2: Must have messages for embedding processing
        if not plan.messages:
            return EmbeddingValidationResult(
                is_valid=False,
                error_message="Cannot generate embeddings without messages"
            )
        
        # Rule 3: All message authors must exist in persons for profile building
        if plan.enable_profile_building:
            person_ids = {person.user_id for person in plan.persons}
            for message in plan.messages:
                if message.author not in person_ids:
                    return EmbeddingValidationResult(
                        is_valid=False,
                        error_message=f"Message {message.id} references unknown author: {message.author}"
                    )
        
        # Rule 4: Quality validation requires profile building
        if plan.quality_validation and not plan.enable_profile_building:
            return EmbeddingValidationResult(
                is_valid=False,
                error_message="Quality validation requires profile building to be enabled"
            )
        
        # Rule 5: Messages must have minimum content for embedding
        for message in plan.messages:
            if not message.content or not message.content.strip():
                return EmbeddingValidationResult(
                    is_valid=False,
                    error_message=f"Message {message.id} has empty content - cannot generate embedding"
                )
        
        return EmbeddingValidationResult(is_valid=True)
    
    def determine_embedding_steps(self, plan: EmbeddingPlan) -> List[str]:
        """
        Determine workflow steps based on embedding plan configuration.
        
        Args:
            plan: EmbeddingPlan with configuration
            
        Returns:
            List of workflow steps to execute
        """
        steps = ["validate_data"]
        
        if plan.enable_message_embedding:
            steps.append("process_message_embeddings")
        
        if plan.enable_profile_building:
            steps.append("build_person_profiles")
        
        if plan.quality_validation:
            steps.append("validate_quality")
        
        steps.append("finalize_results")
        
        return steps
    
    def calculate_embedding_statistics(
        self, 
        message_results, 
        profile_results=None
    ) -> EmbeddingStatistics:
        """
        Calculate comprehensive embedding processing statistics.
        
        Args:
            message_results: Message embedding processing results
            profile_results: Profile building results (optional)
            
        Returns:
            EmbeddingStatistics with calculated metrics
        """
        message_success_rate = 0.0
        profile_success_rate = 0.0
        total_processed = 0
        total_successful = 0
        total_failed = 0
        
        if message_results:
            if message_results.total_processed > 0:
                message_success_rate = message_results.success_count / message_results.total_processed
            total_processed += message_results.total_processed
            total_successful += message_results.success_count
            total_failed += message_results.failure_count
        
        if profile_results:
            if profile_results.total_processed > 0:
                profile_success_rate = profile_results.success_count / profile_results.total_processed
            total_processed += profile_results.total_processed
            total_successful += profile_results.success_count
            total_failed += profile_results.failure_count
        
        overall_success_rate = 0.0
        if total_processed > 0:
            overall_success_rate = total_successful / total_processed
        
        return EmbeddingStatistics(
            message_success_rate=message_success_rate,
            profile_success_rate=profile_success_rate,
            overall_success_rate=overall_success_rate,
            total_processed=total_processed,
            total_successful=total_successful,
            total_failed=total_failed
        )
    
    def group_embeddings_by_author(self, embeddings: List) -> Dict[str, List]:
        """
        Group embeddings by author for profile building.
        
        Args:
            embeddings: List of embedding objects with author_id attribute
            
        Returns:
            Dictionary mapping author_id to list of their embeddings
        """
        grouped = {}
        for embedding in embeddings:
            author_id = embedding.author_id
            if author_id not in grouped:
                grouped[author_id] = []
            grouped[author_id].append(embedding)
        
        return grouped
    
    def validate_embedding_consistency(
        self, 
        messages: List[Message], 
        persons: List[Person]
    ) -> List[str]:
        """
        Validate consistency between messages and persons for embedding processing.
        
        Args:
            messages: List of messages to embed
            persons: List of persons for profile building
            
        Returns:
            List of warning messages about potential inconsistencies
        """
        warnings = []
        
        # Check that all message authors have person records
        person_ids = {person.user_id for person in persons}
        authors_without_persons = set()
        
        for message in messages:
            if message.author not in person_ids:
                authors_without_persons.add(message.author)
        
        if authors_without_persons:
            warnings.append(
                f"Found {len(authors_without_persons)} authors without person records: "
                f"{', '.join(list(authors_without_persons)[:5])}"
                + ("..." if len(authors_without_persons) > 5 else "")
            )
        
        # Check message count consistency
        message_counts_by_author = {}
        for message in messages:
            author = message.author
            message_counts_by_author[author] = message_counts_by_author.get(author, 0) + 1
        
        for person in persons:
            actual_count = message_counts_by_author.get(person.user_id, 0)
            if person.message_count != actual_count:
                warnings.append(
                    f"Person {person.user_id} message_count ({person.message_count}) "
                    f"doesn't match actual messages ({actual_count})"
                )
        
        return warnings
    
    def estimate_processing_complexity(self, plan: EmbeddingPlan) -> float:
        """
        Estimate processing complexity for resource planning.
        
        Args:
            plan: EmbeddingPlan to analyze
            
        Returns:
            Complexity score (higher = more complex)
        """
        complexity_score = 0.0
        
        # Base complexity from message count
        complexity_score += len(plan.messages) * 0.1
        
        # Additional complexity for profile building
        if plan.enable_profile_building:
            complexity_score += len(plan.persons) * 0.5
        
        # Additional complexity for quality validation
        if plan.quality_validation:
            complexity_score += len(plan.messages) * 0.05
        
        return complexity_score