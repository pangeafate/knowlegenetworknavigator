"""
MessageFactory for generating realistic test message data.

Creates Message domain entities with realistic content, proper relationships,
and configurable constraints for comprehensive testing scenarios.
"""
import random
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Tuple, Dict, Any

from test.factories.base_factory import BaseFactory, RealisticDataGenerator, ConstraintManager
from src.domain.entities.message import Message  
from src.domain.enums.message_type import MessageType


class MessageFactory(BaseFactory[Message]):
    """
    Factory for generating realistic Message test data.
    
    Creates Message entities with realistic content, proper timing,
    relationships, and diverse characteristics for testing.
    """
    
    _conversation_context: Dict[str, Any] = {}
    _chronological_mode = False
    _current_timestamp = None
    
    @classmethod
    def create(cls,
               id: Optional[str] = None,
               content: Optional[str] = None,
               author: Optional[str] = None,
               timestamp: Optional[datetime] = None,
               message_type: Optional[MessageType] = None,
               reply_to_id: Optional[str] = None,
               thread_id: Optional[str] = None,
               content_type: str = "general",
               date_range: Optional[Tuple[datetime, datetime]] = None) -> Message:
        """
        Create a single Message with realistic data.
        
        Args:
            id: Message ID (generated if not provided)
            content: Message content (generated if not provided)
            author: Message author (generated if not provided)
            timestamp: Message timestamp (generated if not provided)
            message_type: Type of message (generated if not provided)
            reply_to_id: ID of message being replied to
            thread_id: ID of thread containing message
            content_type: Type of content to generate (general, short, technical, etc.)
            date_range: Tuple of (start, end) dates for timestamp generation
            
        Returns:
            Message entity with realistic data
        """
        # Generate ID
        if id is None:
            id = cls._generate_id("msg")
        
        # Generate author
        if author is None:
            author = RealisticDataGenerator.realistic_username()
        
        # Generate content
        if content is None:
            content = RealisticDataGenerator.realistic_message_content(content_type)
        
        # Generate timestamp
        if timestamp is None:
            if date_range:
                timestamp = cls._random_timestamp(date_range[0], date_range[1])
            elif cls._chronological_mode and cls._current_timestamp:
                gap = RealisticDataGenerator.conversation_gap()
                timestamp = cls._current_timestamp + gap
                cls._current_timestamp = timestamp
            else:
                timestamp = cls._random_timestamp()
        
        # Store current timestamp for chronological mode
        if cls._chronological_mode:
            cls._current_timestamp = timestamp
        
        # Generate message type
        if message_type is None:
            # Most messages are USER type, some are SERVICE
            message_type = cls._random_choice(
                [MessageType.USER, MessageType.SERVICE, MessageType.DATE_MARKER],
                weights=[0.85, 0.10, 0.05]
            )
        
        return Message(
            id=id,
            content=content,
            timestamp=timestamp,
            author=author,
            message_type=message_type,
            reply_to_id=reply_to_id,
            thread_id=thread_id
        )
    
    @classmethod
    def create_batch(cls,
                     count: int,
                     date_range: Optional[Tuple[datetime, datetime]] = None,
                     **kwargs) -> List[Message]:
        """
        Create a batch of messages with variety in authors and content.
        
        Args:
            count: Number of messages to create
            date_range: Optional date range for timestamps
            **kwargs: Additional arguments passed to create()
            
        Returns:
            List of Message entities with realistic variety
        """
        messages = []
        
        # Generate a pool of authors for variety
        author_pool = [
            RealisticDataGenerator.realistic_username() 
            for _ in range(max(2, count // 3))
        ]
        
        for _ in range(count):
            # Vary the author
            if 'author' not in kwargs:
                kwargs['author'] = random.choice(author_pool)
            
            # Vary content types
            if 'content_type' not in kwargs:
                content_types = ["general", "short", "technical", "question"]
                kwargs['content_type'] = cls._random_choice(
                    content_types, 
                    weights=[0.5, 0.2, 0.2, 0.1]
                )
            
            message = cls.create(date_range=date_range, **kwargs)
            messages.append(message)
            
            # Reset varying parameters for next iteration
            kwargs.pop('author', None)
            kwargs.pop('content_type', None)
        
        return messages
    
    @classmethod
    def create_conversation(cls, 
                           count: int,
                           participant_count: Optional[int] = None) -> List[Message]:
        """
        Create messages that form a realistic conversation flow.
        
        Args:
            count: Number of messages in conversation
            participant_count: Number of participants (auto-calculated if not provided)
            
        Returns:
            List of messages in chronological order with realistic flow
        """
        if participant_count is None:
            participant_count = RealisticDataGenerator.realistic_participant_count()
        
        # Generate participants
        participants = [
            RealisticDataGenerator.realistic_username() 
            for _ in range(participant_count)
        ]
        
        messages = []
        current_time = datetime.now(timezone.utc) - timedelta(hours=2)
        
        for i in range(count):
            # Choose author with some bias towards recent speakers
            if i == 0:
                author = random.choice(participants)
            else:
                # 60% chance to pick a recent speaker, 40% random
                if random.random() < 0.6 and messages:
                    recent_authors = [msg.author for msg in messages[-3:]]
                    author = random.choice(recent_authors)
                else:
                    author = random.choice(participants)
            
            # Generate content based on position in conversation
            if i == 0:
                content_type = random.choice(["question", "general"])
            elif random.random() < 0.3:  # 30% chance of questions
                content_type = "question"
            else:
                content_type = "general"
            
            # Add realistic time gap
            if i > 0:
                gap = RealisticDataGenerator.conversation_gap()
                current_time += gap
            
            # Sometimes create replies
            reply_to_id = None
            if i > 0 and random.random() < 0.2:  # 20% chance of reply
                # Reply to one of the last 5 messages
                recent_messages = messages[max(0, i-5):]
                reply_to_id = random.choice(recent_messages).id
            
            message = cls.create(
                author=author,
                timestamp=current_time,
                content_type=content_type,
                reply_to_id=reply_to_id
            )
            messages.append(message)
        
        return messages
    
    @classmethod
    def create_thread_messages(cls,
                              thread_id: str,
                              count: int,
                              topic: Optional[str] = None) -> List[Message]:
        """
        Create messages for a specific thread with topical coherence.
        
        Args:
            thread_id: ID of the thread
            count: Number of messages to create
            topic: Optional topic for content generation
            
        Returns:
            List of messages belonging to the thread
        """
        messages = []
        participants = [
            RealisticDataGenerator.realistic_username()
            for _ in range(random.randint(2, 5))
        ]
        
        # Use technical content if no topic specified
        content_type = "technical" if topic else "general"
        
        current_time = datetime.now(timezone.utc) - timedelta(hours=1)
        
        for i in range(count):
            author = random.choice(participants)
            
            # Add realistic gaps
            if i > 0:
                gap = RealisticDataGenerator.conversation_gap()
                current_time += gap
            
            message = cls.create(
                author=author,
                timestamp=current_time,
                thread_id=thread_id,
                content_type=content_type
            )
            messages.append(message)
        
        return messages
    
    @classmethod
    def create_with_realistic_timing(cls,
                                   count: int,
                                   pattern: str = "business_hours") -> List[Message]:
        """
        Create messages with realistic timing patterns.
        
        Args:
            count: Number of messages to create
            pattern: Timing pattern ('business_hours', 'random', 'evening')
            
        Returns:
            List of messages with realistic timing
        """
        messages = []
        base_date = datetime.now(timezone.utc) - timedelta(days=1)
        
        for _ in range(count):
            if pattern == "business_hours":
                timestamp = RealisticDataGenerator.business_hours_timestamp(base_date)
            else:
                timestamp = cls._random_timestamp()
            
            message = cls.create(timestamp=timestamp)
            messages.append(message)
        
        # Sort by timestamp
        messages.sort(key=lambda m: m.timestamp)
        return messages
    
    @classmethod
    def create_conversation_with_flow(cls,
                                    participant_count: int,
                                    message_count: int,
                                    conversation_type: str = "general") -> List[Message]:
        """
        Create a conversation with realistic participant engagement flow.
        
        Args:
            participant_count: Number of participants
            message_count: Total number of messages
            conversation_type: Type of conversation (affects content)
            
        Returns:
            List of messages with realistic participant flow
        """
        participants = [
            RealisticDataGenerator.realistic_username()
            for _ in range(participant_count)
        ]
        
        # Assign engagement levels to participants
        engagement_levels = {}
        total_weight = 0
        for participant in participants:
            # Random engagement level (some more active than others)
            level = random.uniform(0.1, 1.0)
            engagement_levels[participant] = level
            total_weight += level
        
        # Normalize engagement levels
        for participant in participants:
            engagement_levels[participant] /= total_weight
        
        messages = []
        current_time = datetime.now(timezone.utc) - timedelta(hours=3)
        
        for i in range(message_count):
            # Choose participant based on engagement level
            weights = [engagement_levels[p] for p in participants]
            author = cls._random_choice(participants, weights)
            
            # Generate content based on conversation type
            if conversation_type == "technical_discussion":
                content_type = random.choice(["technical", "question", "general"])
            else:
                content_type = "general"
            
            # Add realistic timing
            gap = RealisticDataGenerator.conversation_gap()
            current_time += gap
            
            message = cls.create(
                author=author,
                timestamp=current_time,
                content_type=content_type
            )
            messages.append(message)
        
        return messages
    
    @classmethod
    def create_coherent_thread(cls,
                              topic: str,
                              participant_count: int,
                              message_count: int) -> List[Message]:
        """
        Create a thread of messages with coherent topic-related content.
        
        Args:
            topic: Topic for the thread
            participant_count: Number of participants
            message_count: Number of messages
            
        Returns:
            List of messages with topic-coherent content
        """
        thread_id = cls._generate_id("thread")
        participants = [
            RealisticDataGenerator.realistic_username()
            for _ in range(participant_count)
        ]
        
        messages = []
        current_time = datetime.now(timezone.utc) - timedelta(hours=2)
        
        # Content patterns based on topic
        content_patterns = cls._get_topic_content_patterns(topic)
        
        for i in range(message_count):
            author = random.choice(participants)
            
            # Select content pattern
            content_pattern = random.choice(content_patterns)
            content = content_pattern.format(topic=topic)
            
            gap = RealisticDataGenerator.conversation_gap()
            current_time += gap
            
            message = cls.create(
                author=author,
                content=content,
                timestamp=current_time,
                thread_id=thread_id
            )
            messages.append(message)
        
        return messages
    
    @classmethod
    @contextmanager
    def chronological_sequence(cls):
        """Context manager for generating chronologically ordered messages."""
        cls._chronological_mode = True
        cls._current_timestamp = datetime.now(timezone.utc) - timedelta(hours=1)
        try:
            yield
        finally:
            cls._chronological_mode = False
            cls._current_timestamp = None
    
    @classmethod
    def _get_topic_content_patterns(cls, topic: str) -> List[str]:
        """Get content patterns for a specific topic."""
        topic_lower = topic.lower()
        
        if "python" in topic_lower:
            return [
                "I'm working on a {topic} project and need help with modules",
                "Does anyone know good {topic} libraries for data analysis?",
                "Having trouble with {topic} virtual environments",
                "Best practices for {topic} code organization?",
                "Just discovered this cool {topic} feature",
                "Anyone experienced {topic} performance issues?",
                "Debugging {topic} code is tricky sometimes",
                "Great {topic} tutorial I found"
            ]
        else:
            return [
                "What do you think about {topic}?",
                "I've been working with {topic} lately",
                "Any recommendations for {topic}?",
                "Has anyone tried {topic}?",
                "Interesting perspective on {topic}",
                "I found this resource about {topic}",
                "Let's discuss {topic}",
                "My experience with {topic}"
            ]
    
    @classmethod
    def _content_generator(cls, topic: str) -> str:
        """Generate content related to a topic (for mocking in tests)."""
        return f"{topic} related content"