"""
Conversation builder for complex conversation test scenarios.

Provides builders for creating realistic conversations with proper timing,
participant behavior, and content progression patterns.
"""
import random
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Optional, Tuple

from .shared_dataclasses import (
    MessageFactory, PersonFactory, EmbeddingFactory, Message, Person, MessageType,
    MessageVector, generate_topic_content, localize_content, apply_emotional_context
)


@dataclass
class ConversationResult:
    """Result of building a conversation."""
    messages: List[Message]
    participants: List[Person]
    topic: str
    duration_hours: float
    message_vectors: List[MessageVector] = field(default_factory=list)
    
    def get_message_by_author(self, author: str) -> List[Message]:
        return [msg for msg in self.messages if msg.author == author]
    
    def get_chronological_flow(self) -> List[Message]:
        return sorted(self.messages, key=lambda m: m.timestamp)


class ConversationBuilder:
    """Builder for complex conversation scenarios."""
    
    def __init__(self):
        self._topic = "General discussion"
        self._participants = 3
        self._duration_hours = 1.0
        self._expertise_levels = {"intermediate": 3}
        self._message_types = {"discussion": 1.0}
        self._languages = ["en"]
        self._has_translation = False
        self._conflict_pattern = None
        self._emotional_progression = None
    
    def with_topic(self, topic: str) -> 'ConversationBuilder':
        self._topic = topic
        return self
    
    def with_participants(self, count: int) -> 'ConversationBuilder':
        self._participants = count
        return self
    
    def with_duration_hours(self, hours: float) -> 'ConversationBuilder':
        self._duration_hours = hours
        return self
    
    def with_expertise_levels(self, levels: Dict[str, int]) -> 'ConversationBuilder':
        self._expertise_levels = levels
        return self
    
    def with_message_types(self, types: Dict[str, float]) -> 'ConversationBuilder':
        self._message_types = types
        return self
    
    def with_languages(self, languages: List[str]) -> 'ConversationBuilder':
        self._languages = languages
        return self
    
    def with_translation_patterns(self) -> 'ConversationBuilder':
        self._has_translation = True
        return self
    
    def with_conflict_pattern(self, pattern: str) -> 'ConversationBuilder':
        self._conflict_pattern = pattern
        return self
    
    def with_emotional_progression(self, start: str, middle: str, end: str) -> 'ConversationBuilder':
        self._emotional_progression = (start, middle, end)
        return self
    
    def build(self) -> ConversationResult:
        """Build the conversation with all specified parameters."""
        # Create participants with expertise levels
        participants = self._create_participants()
        
        # Calculate message count based on duration
        base_messages_per_hour = 15
        total_messages = int(self._duration_hours * base_messages_per_hour * self._participants / 3)
        
        # Generate messages with specified characteristics
        messages = self._generate_messages(participants, total_messages)
        
        # Create embeddings if needed
        message_vectors = self._create_message_vectors(messages)
        
        return ConversationResult(
            messages=messages,
            participants=participants,
            topic=self._topic,
            duration_hours=self._duration_hours,
            message_vectors=message_vectors
        )
    
    def _create_participants(self) -> List[Person]:
        participants = []
        
        # Calculate total needed participants vs what's specified in expertise levels
        total_from_expertise = sum(self._expertise_levels.values())
        
        # If expertise levels don't match participant count, adjust
        if total_from_expertise != self._participants:
            # Create participants to match the specified count
            for i in range(self._participants):
                # Distribute by expertise levels proportionally
                if i < self._participants // 3:
                    person = PersonFactory.create_with_activity_pattern(1, "heavy_user")[0]  # expert
                elif i < 2 * self._participants // 3:
                    person = PersonFactory.create_with_activity_pattern(1, "occasional")[0]  # intermediate  
                else:
                    person = PersonFactory.create_with_activity_pattern(1, "new_user")[0]  # beginner
                participants.append(person)
        else:
            # Use expertise levels as specified
            for level, count in self._expertise_levels.items():
                for i in range(count):
                    if level == "expert":
                        person = PersonFactory.create_with_activity_pattern(1, "heavy_user")[0]
                    elif level == "beginner":
                        person = PersonFactory.create_with_activity_pattern(1, "new_user")[0]
                    else:  # intermediate
                        person = PersonFactory.create_with_activity_pattern(1, "occasional")[0]
                    participants.append(person)
        
        return participants
    
    def _generate_messages(self, participants: List[Person], count: int) -> List[Message]:
        messages = []
        current_time = datetime.now(timezone.utc) - timedelta(hours=self._duration_hours)
        time_increment = timedelta(hours=self._duration_hours) / count
        
        # Determine content types based on message types
        content_types = []
        for msg_type, weight in self._message_types.items():
            content_types.extend([msg_type] * int(weight * count))
        
        # Pad or trim to exact count
        while len(content_types) < count:
            content_types.append("discussion")
        content_types = content_types[:count]
        
        for i in range(count):
            author = random.choice(participants).name
            content_type = content_types[i] if i < len(content_types) else "discussion"
            
            # Generate content based on type and topic
            content = generate_topic_content(content_type, self._topic, i)
            
            # Handle multilingual content
            if len(self._languages) > 1:
                language = random.choice(self._languages)
                content = localize_content(content, language)
            
            # Handle conflict and emotional progression
            if self._conflict_pattern and self._emotional_progression:
                content = apply_emotional_context(content, i, count, self._emotional_progression)
            
            message = Message(
                id=f"msg_{i:04d}",
                content=content,
                timestamp=current_time + (time_increment * i),
                author=author,
                message_type=MessageType.USER
            )
            messages.append(message)
        
        return messages
    
    def _create_message_vectors(self, messages: List[Message]) -> List[MessageVector]:
        vectors = []
        for message in messages:
            vector = EmbeddingFactory.create_message_vector(
                message_id=message.id,
                content=message.content,
                author=message.author,
                timestamp=message.timestamp,
                semantic_content=self._topic.lower().replace(" ", "_")
            )
            vectors.append(vector)
        return vectors