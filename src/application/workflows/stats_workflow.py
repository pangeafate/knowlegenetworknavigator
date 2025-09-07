"""
Stats workflow domain component.

Contains business rules and validation logic for statistics processing.
Pure domain logic with no I/O operations or display utilities.
"""
from dataclasses import dataclass
from typing import List, Dict, Optional
import logging

from src.domain.entities.message import Message
from src.domain.entities.person import Person

logger = logging.getLogger(__name__)


@dataclass
class StatsPlan:
    """Represents a complete statistics processing plan with validation rules."""
    messages: List[Message]
    persons: List[Person]
    enable_accuracy_calculation: bool = True
    enable_participant_deduplication: bool = False
    accuracy_threshold: float = 0.85


@dataclass
class StatsValidationResult:
    """Result of statistics plan validation."""
    is_valid: bool
    error_message: Optional[str] = None
    warnings: List[str] = None
    
    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []


@dataclass
class StatsCalculationResult:
    """Result of statistics calculation processing."""
    success: bool
    total_messages: int
    total_participants: int
    estimated_accuracy: float
    message_to_participant_ratio: float
    error_message: Optional[str] = None


@dataclass
class BasicStatistics:
    """Basic statistical metrics for messages and participants."""
    total_messages: int
    total_participants: int
    message_to_participant_ratio: float


class StatsWorkflow:
    """
    Domain component for statistics workflow business rules.
    
    Handles validation logic, calculations, and success assessment
    without any I/O operations or display formatting.
    """
    
    def validate_stats_plan(self, plan: StatsPlan) -> StatsValidationResult:
        """
        Validate statistics plan according to business rules.
        
        Args:
            plan: StatsPlan to validate
            
        Returns:
            StatsValidationResult with validation outcome
        """
        # Rule 1: Cannot process empty dataset
        if not plan.messages and not plan.persons:
            return StatsValidationResult(
                is_valid=False,
                error_message="Cannot process empty dataset - need messages or persons for stats"
            )
        
        # Rule 2: Messages should have content for meaningful statistics
        if plan.messages:
            empty_messages = [msg for msg in plan.messages if not msg.content or not msg.content.strip()]
            if len(empty_messages) > len(plan.messages) * 0.5:  # More than 50% empty
                return StatsValidationResult(
                    is_valid=False,
                    error_message="Too many messages with empty content for reliable statistics"
                )
        
        # Rule 3: Accuracy threshold should be reasonable
        if plan.accuracy_threshold > 1.0 or plan.accuracy_threshold < 0.0:
            return StatsValidationResult(
                is_valid=False,
                error_message="Accuracy threshold must be between 0.0 and 1.0"
            )
        
        return StatsValidationResult(is_valid=True)
    
    def calculate_basic_statistics(
        self, 
        messages: List[Message], 
        persons: List[Person]
    ) -> BasicStatistics:
        """
        Calculate basic statistical metrics.
        
        Args:
            messages: List of messages to analyze
            persons: List of persons to count
            
        Returns:
            BasicStatistics with calculated metrics
        """
        total_messages = len(messages)
        total_participants = len(persons)
        
        ratio = 0.0
        if total_participants > 0:
            ratio = total_messages / total_participants
        
        return BasicStatistics(
            total_messages=total_messages,
            total_participants=total_participants,
            message_to_participant_ratio=ratio
        )
    
    def calculate_estimated_accuracy(
        self, 
        message_count: int, 
        person_count: int
    ) -> float:
        """
        Calculate estimated parsing accuracy based on success metrics.
        
        Args:
            message_count: Number of messages parsed
            person_count: Number of persons identified
            
        Returns:
            Estimated accuracy percentage (0-100)
        """
        if message_count == 0:
            return 0.0
        
        # Base accuracy if we successfully parsed messages
        base_accuracy = 95.0
        
        # Bonus for reasonable person-to-message ratio
        if person_count > 0:
            ratio = person_count / message_count
            # Reasonable ratio: 1-50% participants relative to messages
            if 0.01 <= ratio <= 0.5:
                base_accuracy += 2.0
        
        # Cap at 98% for estimated accuracy (never claim perfect)
        return min(base_accuracy, 98.0)
    
    def deduplicate_participants(self, persons: List[Person]) -> List[Person]:
        """
        Remove duplicate participants based on user_id.
        
        Args:
            persons: List of person objects potentially with duplicates
            
        Returns:
            Deduplicated list of persons with merged data
        """
        unique_persons = {}
        
        for person in persons:
            if person.user_id in unique_persons:
                # Merge data from duplicate - create new instance since Person is frozen
                existing = unique_persons[person.user_id]
                merged_message_count = existing.message_count + person.message_count
                merged_last_seen = existing.last_seen
                
                # Update last seen if newer
                if person.last_seen and (not existing.last_seen or person.last_seen > existing.last_seen):
                    merged_last_seen = person.last_seen
                
                # Create new merged person
                unique_persons[person.user_id] = Person(
                    name=existing.name,
                    user_id=existing.user_id,
                    first_seen=existing.first_seen,
                    last_seen=merged_last_seen,
                    message_count=merged_message_count
                )
            else:
                unique_persons[person.user_id] = person
        
        return list(unique_persons.values())
    
    def group_messages_by_author(self, messages: List[Message]) -> Dict[str, List[Message]]:
        """
        Group messages by author for analysis.
        
        Args:
            messages: List of messages to group
            
        Returns:
            Dictionary mapping author_id to list of their messages
        """
        grouped = {}
        
        for message in messages:
            author = message.author or "unknown"
            if author not in grouped:
                grouped[author] = []
            grouped[author].append(message)
        
        return grouped
    
    def calculate_comprehensive_statistics(self, plan: StatsPlan) -> StatsCalculationResult:
        """
        Calculate comprehensive statistics from a stats plan.
        
        Args:
            plan: StatsPlan with configuration and data
            
        Returns:
            StatsCalculationResult with calculated metrics
        """
        try:
            # Validate plan first
            validation = self.validate_stats_plan(plan)
            if not validation.is_valid:
                return StatsCalculationResult(
                    success=False,
                    total_messages=0,
                    total_participants=0,
                    estimated_accuracy=0.0,
                    message_to_participant_ratio=0.0,
                    error_message=validation.error_message
                )
            
            # Deduplicate participants if enabled
            persons = plan.persons
            if plan.enable_participant_deduplication:
                persons = self.deduplicate_participants(persons)
            
            # Calculate basic statistics
            basic_stats = self.calculate_basic_statistics(plan.messages, persons)
            
            # Calculate accuracy if enabled
            estimated_accuracy = 0.0
            if plan.enable_accuracy_calculation:
                estimated_accuracy = self.calculate_estimated_accuracy(
                    basic_stats.total_messages,
                    basic_stats.total_participants
                )
            
            return StatsCalculationResult(
                success=True,
                total_messages=basic_stats.total_messages,
                total_participants=basic_stats.total_participants,
                estimated_accuracy=estimated_accuracy,
                message_to_participant_ratio=basic_stats.message_to_participant_ratio
            )
            
        except Exception as e:
            logger.error(f"Failed to calculate comprehensive statistics: {str(e)}")
            return StatsCalculationResult(
                success=False,
                total_messages=0,
                total_participants=0,
                estimated_accuracy=0.0,
                message_to_participant_ratio=0.0,
                error_message=f"Calculation failed: {str(e)}"
            )