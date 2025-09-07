"""
Shared data classes and common utilities for data builders.

Contains common data structures, enums, and utility functions used across
multiple builder modules to avoid duplication and maintain consistency.
"""
import random
import math
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional, Tuple, Set
from enum import Enum

import numpy as np

from test.factories.message_factory import MessageFactory
from test.factories.person_factory import PersonFactory
from test.factories.embedding_factory import EmbeddingFactory
from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.enums.message_type import MessageType
from src.infrastructure.databases.qdrant.vector_models import MessageVector, PersonVector


@dataclass
class KnowledgeEdge:
    """Edge representing knowledge transfer."""
    from_person: str
    to_person: str
    domain: str
    strength: float


@dataclass
class PrerequisiteEdge:
    """Edge representing prerequisite relationship."""
    from_concept: str
    to_concept: str
    necessity: float  # 0.0 to 1.0


@dataclass
class SemanticCluster:
    """A cluster of related vectors."""
    name: str
    vectors: List[List[float]]
    center: List[float]
    
    def calculate_pairwise_similarities(self) -> List[float]:
        similarities = []
        for i in range(len(self.vectors)):
            for j in range(i+1, len(self.vectors)):
                sim = np.dot(self.vectors[i], self.vectors[j])
                similarities.append(sim)
        return similarities


def generate_topic_content(content_type: str, topic: str, index: int) -> str:
    """Generate content based on type and topic."""
    topic_lower = topic.lower()
    
    if content_type == "question":
        if "python" in topic_lower:
            questions = [
                "How do you handle async exceptions?",
                "What's the difference between async and await?",
                "Best practices for asyncio task management?",
                "How to debug async code effectively?"
            ]
        else:
            questions = [
                f"What do you think about {topic}?",
                f"Can someone explain {topic}?",
                f"Any experience with {topic}?",
                f"Best resources for {topic}?"
            ]
        return random.choice(questions)
    
    elif content_type == "answer":
        if "python" in topic_lower:
            answers = [
                "You can use try-except blocks with async functions",
                "async defines a coroutine, await calls it",
                "Use asyncio.create_task() for concurrent execution",
                "AsyncIO debug mode is very helpful"
            ]
        else:
            answers = [
                f"In my experience with {topic}...",
                f"I've found that {topic} works best when...",
                f"The key to {topic} is...",
                f"Here's how I approach {topic}..."
            ]
        return random.choice(answers)
    
    else:  # discussion
        if "python" in topic_lower:
            discussions = [
                "Async programming has really changed how I write Python",
                "The learning curve for asyncio is steep but worth it",
                "I prefer using async frameworks like FastAPI",
                "Debugging async code takes practice"
            ]
        else:
            discussions = [
                f"Interesting points about {topic}",
                f"I've been working with {topic} lately",
                f"The community around {topic} is great",
                f"Latest developments in {topic}"
            ]
        return random.choice(discussions)


def localize_content(content: str, language: str) -> str:
    """Apply language localization to content."""
    if language == "es":
        translations = {
            "How do you": "Cómo se",
            "What's": "Qué es",
            "thanks": "gracias",
            "hello": "hola"
        }
        for en, es in translations.items():
            content = content.replace(en, es)
    elif language == "fr":
        translations = {
            "How do you": "Comment",
            "What's": "Qu'est-ce que",
            "thanks": "merci",
            "hello": "bonjour"
        }
        for en, fr in translations.items():
            content = content.replace(en, fr)
    
    return content


def apply_emotional_context(content: str, index: int, total: int, emotional_progression: Optional[Tuple[str, str, str]]) -> str:
    """Apply emotional progression context to content."""
    if not emotional_progression:
        return content
    
    start, middle, end = emotional_progression
    progress = index / total
    
    if progress < 0.3:  # Start phase
        if start == "neutral":
            return content
    elif progress < 0.7:  # Middle phase
        if middle == "heated":
            conflict_words = ["disagree", "wrong", "but actually", "however"]
            if random.random() < 0.3:
                content = f"{random.choice(conflict_words)}, {content.lower()}"
    else:  # End phase
        if end == "resolved":
            resolution_words = ["I agree", "good point", "that makes sense", "compromise"]
            if random.random() < 0.3:
                content = f"{random.choice(resolution_words)}, {content.lower()}"
    
    return content