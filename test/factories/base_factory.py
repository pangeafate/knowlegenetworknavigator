"""
Base factory pattern infrastructure for test data generation.

Provides abstract base classes and utilities for implementing
the Factory pattern for test data generation with proper
sequencing, constraints, and realistic data patterns.
"""
import random
import string
from abc import ABC, abstractmethod
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional, TypeVar, Generic, Callable, Iterator
from faker import Faker

T = TypeVar('T')


class BaseFactory(ABC, Generic[T]):
    """
    Abstract base class for all test data factories.
    
    Provides common functionality for sequence generation,
    realistic data patterns, and constraint handling.
    """
    
    _sequences: Dict[str, int] = {}
    _faker = Faker(['en_US'])
    
    @classmethod
    @abstractmethod
    def create(cls, **kwargs) -> T:
        """Create a single instance of the target type."""
        pass
    
    @classmethod
    def create_batch(cls, count: int, **kwargs) -> List[T]:
        """Create multiple instances of the target type."""
        return [cls.create(**kwargs) for _ in range(count)]
    
    @classmethod
    def _next_sequence(cls, sequence_name: str = "default") -> int:
        """Get next value in a sequence for unique IDs."""
        if sequence_name not in cls._sequences:
            cls._sequences[sequence_name] = 0
        cls._sequences[sequence_name] += 1
        return cls._sequences[sequence_name]
    
    @classmethod
    def _reset_sequences(cls):
        """Reset all sequences to 0."""
        cls._sequences.clear()
    
    @classmethod
    def _generate_id(cls, prefix: str = "test") -> str:
        """Generate a unique ID with the given prefix."""
        sequence = cls._next_sequence(f"{prefix}_id")
        random_suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
        return f"{prefix}_{sequence:04d}_{random_suffix}"
    
    @classmethod
    def _random_timestamp(cls, 
                         start: Optional[datetime] = None,
                         end: Optional[datetime] = None) -> datetime:
        """Generate a random timestamp within the given range."""
        if start is None:
            start = datetime.now(timezone.utc) - timedelta(days=30)
        if end is None:
            end = datetime.now(timezone.utc)
        
        # Ensure timezone aware
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)
        
        timestamp = cls._faker.date_time_between(start, end)
        return timestamp.replace(tzinfo=timezone.utc)
    
    @classmethod
    def _random_choice(cls, choices: List[Any], weights: Optional[List[float]] = None) -> Any:
        """Make a weighted random choice from a list."""
        if weights:
            return random.choices(choices, weights=weights, k=1)[0]
        return random.choice(choices)
    
    @classmethod
    @contextmanager
    def sequence(cls, start_value: int = 0):
        """Context manager for controlled sequence generation."""
        original_sequences = cls._sequences.copy()
        cls._reset_sequences()
        if start_value > 0:
            for key in original_sequences:
                cls._sequences[key] = start_value
        try:
            yield
        finally:
            cls._sequences = original_sequences


class RealisticDataGenerator:
    """
    Utility class for generating realistic test data patterns.
    
    Provides methods for creating realistic names, content,
    timing patterns, and relationships between entities.
    """
    
    _faker = Faker(['en_US'])
    
    # Realistic username patterns
    USERNAME_PATTERNS = [
        "{first_name}_{last_name}",
        "{first_name}.{last_name}",
        "{first_name}{last_name}",
        "{first_name}_{year}",
        "{first_name}{number}",
        "@{first_name}",
        "{first_name}_{word}",
    ]
    
    # Technical terms for realistic content
    TECH_TERMS = [
        "API", "database", "function", "class", "method", "variable",
        "algorithm", "framework", "library", "module", "interface",
        "error", "debug", "refactor", "optimize", "deploy", "test",
        "authentication", "authorization", "encryption", "security",
        "performance", "scalability", "architecture", "design pattern"
    ]
    
    # Common conversation starters and patterns
    CONVERSATION_PATTERNS = {
        "question": [
            "How do you", "What is", "Can someone help", "Does anyone know",
            "Is there a way", "Why does", "When should", "Where can I find"
        ],
        "statement": [
            "I think", "In my experience", "The way I see it", "Generally speaking",
            "From what I understand", "Based on", "It seems like", "I've found that"
        ],
        "greeting": [
            "Hi everyone", "Hello", "Good morning", "Hey there", "Greetings"
        ],
        "agreement": [
            "I agree", "Exactly", "That's right", "Yes", "Absolutely",
            "You're correct", "That makes sense", "Good point"
        ]
    }
    
    @classmethod
    def realistic_username(cls) -> str:
        """Generate a realistic username."""
        pattern = random.choice(cls.USERNAME_PATTERNS)
        first_name = cls._faker.first_name().lower()
        last_name = cls._faker.last_name().lower()
        year = random.randint(1990, 2005)
        number = random.randint(1, 999)
        word = cls._faker.word().lower()
        
        return pattern.format(
            first_name=first_name,
            last_name=last_name,
            year=year,
            number=number,
            word=word
        )[:30]  # Limit length
    
    @classmethod
    def realistic_message_content(cls, content_type: str = "general") -> str:
        """Generate realistic message content based on type."""
        if content_type == "short":
            return cls._faker.sentence(nb_words=random.randint(2, 8))
        
        elif content_type == "minimal":
            responses = ["ok", "thanks", "yes", "no", "sure", "got it", "agreed"]
            return random.choice(responses)
        
        elif content_type == "technical":
            tech_term = random.choice(cls.TECH_TERMS)
            patterns = [
                f"Has anyone worked with {tech_term} before?",
                f"I'm having issues with {tech_term}",
                f"The {tech_term} is not working as expected",
                f"Can someone explain {tech_term}?",
                f"Best practices for {tech_term}?",
                f"I found a bug in the {tech_term} implementation"
            ]
            return random.choice(patterns)
        
        elif content_type == "question":
            starter = random.choice(cls.CONVERSATION_PATTERNS["question"])
            topic = cls._faker.sentence(nb_words=random.randint(3, 8)).rstrip('.')
            return f"{starter} {topic}?"
        
        else:  # general content
            content_types = [
                cls._faker.sentence(nb_words=random.randint(5, 20)),
                cls._faker.text(max_nb_chars=random.randint(50, 300)),
                f"{random.choice(cls.CONVERSATION_PATTERNS['statement'])} {cls._faker.sentence()}",
                f"{cls._faker.sentence()} {cls._faker.sentence()}"
            ]
            return random.choice(content_types)
    
    @classmethod
    def business_hours_timestamp(cls, 
                                base_date: Optional[datetime] = None) -> datetime:
        """Generate timestamp during business hours."""
        if base_date is None:
            base_date = datetime.now(timezone.utc)
        
        # Adjust to business hours (9 AM - 5 PM)
        hour = random.randint(9, 17)
        minute = random.randint(0, 59)
        second = random.randint(0, 59)
        
        return base_date.replace(
            hour=hour, 
            minute=minute, 
            second=second,
            tzinfo=timezone.utc
        )
    
    @classmethod
    def conversation_gap(cls) -> timedelta:
        """Generate realistic gap between conversation messages."""
        gap_types = [
            timedelta(seconds=random.randint(5, 30)),    # Quick responses
            timedelta(minutes=random.randint(1, 5)),     # Normal responses
            timedelta(minutes=random.randint(10, 60)),   # Delayed responses
            timedelta(hours=random.randint(1, 8)),       # Much later responses
        ]
        
        weights = [0.4, 0.4, 0.15, 0.05]  # Most responses are quick or normal
        return random.choices(gap_types, weights=weights, k=1)[0]
    
    @classmethod
    def realistic_participant_count(cls, conversation_type: str = "general") -> int:
        """Generate realistic participant count for conversations."""
        participant_ranges = {
            "direct": (2, 2),          # Direct messages
            "small_group": (3, 6),     # Small group chats
            "team": (5, 15),           # Team discussions
            "channel": (10, 50),       # Channel discussions
            "general": (2, 10)         # General conversations
        }
        
        min_count, max_count = participant_ranges.get(conversation_type, (2, 10))
        return random.randint(min_count, max_count)


class ConstraintManager:
    """
    Manages constraints and validation for factory-generated data.
    
    Ensures that generated data meets specific requirements,
    relationships are valid, and edge cases are handled properly.
    """
    
    @staticmethod
    def validate_id_uniqueness(ids: List[str]) -> bool:
        """Validate that all IDs in the list are unique."""
        return len(ids) == len(set(ids))
    
    @staticmethod
    def validate_timestamp_ordering(timestamps: List[datetime]) -> bool:
        """Validate that timestamps are in chronological order."""
        return timestamps == sorted(timestamps)
    
    @staticmethod
    def validate_relationship_integrity(items: List[Any], 
                                      id_field: str,
                                      reference_field: str) -> bool:
        """Validate that referenced IDs exist in the collection."""
        all_ids = {getattr(item, id_field) for item in items}
        
        for item in items:
            ref_value = getattr(item, reference_field, None)
            if ref_value is not None and ref_value not in all_ids:
                return False
        
        return True
    
    @staticmethod
    def ensure_minimum_variety(values: List[Any], min_unique: int) -> bool:
        """Ensure minimum variety in generated values."""
        unique_values = set(values)
        return len(unique_values) >= min(min_unique, len(values))