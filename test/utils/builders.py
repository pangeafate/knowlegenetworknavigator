"""Test data builders for creating consistent test objects."""

import random
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass, field


@dataclass
class MessageBuilder:
    """Builder for creating test message objects."""
    
    id: str = field(default_factory=lambda: f"msg_{random.randint(1000, 9999)}")
    content: str = "Test message content"
    author: str = "Test User"
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat() + "Z")
    chat_id: str = "chat_123"
    message_type: str = "text"
    reply_to: Optional[str] = None
    forwarded_from: Optional[str] = None
    reactions: Dict[str, int] = field(default_factory=dict)
    attachments: List[Dict[str, Any]] = field(default_factory=list)
    
    def with_id(self, message_id: str) -> 'MessageBuilder':
        """Set message ID."""
        self.id = message_id
        return self
        
    def with_content(self, content: str) -> 'MessageBuilder':
        """Set message content."""
        self.content = content
        return self
        
    def with_author(self, author: str) -> 'MessageBuilder':
        """Set message author."""
        self.author = author
        return self
        
    def with_chat_id(self, chat_id: str) -> 'MessageBuilder':
        """Set chat ID."""
        self.chat_id = chat_id
        return self
        
    def with_timestamp(self, timestamp: Union[str, datetime]) -> 'MessageBuilder':
        """Set message timestamp."""
        if isinstance(timestamp, datetime):
            self.timestamp = timestamp.isoformat() + "Z"
        else:
            self.timestamp = timestamp
        return self
        
    def with_reply_to(self, reply_to: str) -> 'MessageBuilder':
        """Set reply-to message ID."""
        self.reply_to = reply_to
        return self
        
    def with_reactions(self, reactions: Dict[str, int]) -> 'MessageBuilder':
        """Set message reactions."""
        self.reactions = reactions
        return self
        
    def as_forwarded(self, from_user: str) -> 'MessageBuilder':
        """Mark message as forwarded."""
        self.forwarded_from = from_user
        return self
        
    def with_attachment(self, attachment_type: str, url: str) -> 'MessageBuilder':
        """Add attachment to message."""
        self.attachments.append({
            "type": attachment_type,
            "url": url,
            "size": random.randint(1000, 50000)
        })
        return self
        
    def build(self) -> Dict[str, Any]:
        """Build the message dictionary."""
        message = {
            "id": self.id,
            "content": self.content,
            "author": self.author,
            "timestamp": self.timestamp,
            "chat_id": self.chat_id,
            "message_type": self.message_type,
            "reactions": self.reactions,
            "attachments": self.attachments
        }
        
        if self.reply_to:
            message["reply_to"] = self.reply_to
            
        if self.forwarded_from:
            message["forwarded_from"] = self.forwarded_from
            
        return message


@dataclass
class PersonBuilder:
    """Builder for creating test person objects."""
    
    id: str = field(default_factory=lambda: f"person_{random.randint(1000, 9999)}")
    name: str = "Test Person"
    username: Optional[str] = None
    first_name: str = "Test"
    last_name: str = "Person"
    bio: Optional[str] = None
    profile_photo: Optional[str] = None
    is_bot: bool = False
    is_verified: bool = False
    language_code: str = "en"
    
    def with_id(self, person_id: str) -> 'PersonBuilder':
        """Set person ID."""
        self.id = person_id
        return self
        
    def with_name(self, first_name: str, last_name: str = "") -> 'PersonBuilder':
        """Set person name."""
        self.first_name = first_name
        self.last_name = last_name
        self.name = f"{first_name} {last_name}".strip()
        return self
        
    def with_username(self, username: str) -> 'PersonBuilder':
        """Set username."""
        self.username = username if username.startswith("@") else f"@{username}"
        return self
        
    def with_bio(self, bio: str) -> 'PersonBuilder':
        """Set bio."""
        self.bio = bio
        return self
        
    def as_bot(self) -> 'PersonBuilder':
        """Mark as bot."""
        self.is_bot = True
        return self
        
    def as_verified(self) -> 'PersonBuilder':
        """Mark as verified."""
        self.is_verified = True
        return self
        
    def with_language(self, language_code: str) -> 'PersonBuilder':
        """Set language code."""
        self.language_code = language_code
        return self
        
    def build(self) -> Dict[str, Any]:
        """Build the person dictionary."""
        person = {
            "id": self.id,
            "name": self.name,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "is_bot": self.is_bot,
            "is_verified": self.is_verified,
            "language_code": self.language_code
        }
        
        if self.username:
            person["username"] = self.username
            
        if self.bio:
            person["bio"] = self.bio
            
        if self.profile_photo:
            person["profile_photo"] = self.profile_photo
            
        return person


@dataclass
class ChatBuilder:
    """Builder for creating test chat objects."""
    
    id: str = field(default_factory=lambda: f"chat_{random.randint(1000, 9999)}")
    title: str = "Test Chat"
    chat_type: str = "group"
    member_count: int = 10
    description: Optional[str] = None
    is_public: bool = False
    invite_link: Optional[str] = None
    pinned_message_id: Optional[str] = None
    permissions: Dict[str, bool] = field(default_factory=lambda: {
        "can_send_messages": True,
        "can_send_media": True,
        "can_add_members": False
    })
    
    def with_id(self, chat_id: str) -> 'ChatBuilder':
        """Set chat ID."""
        self.id = chat_id
        return self
        
    def with_title(self, title: str) -> 'ChatBuilder':
        """Set chat title."""
        self.title = title
        return self
        
    def as_private(self) -> 'ChatBuilder':
        """Set as private chat."""
        self.chat_type = "private"
        self.member_count = 2
        return self
        
    def as_supergroup(self) -> 'ChatBuilder':
        """Set as supergroup."""
        self.chat_type = "supergroup"
        return self
        
    def as_channel(self) -> 'ChatBuilder':
        """Set as channel."""
        self.chat_type = "channel"
        return self
        
    def with_members(self, count: int) -> 'ChatBuilder':
        """Set member count."""
        self.member_count = count
        return self
        
    def with_description(self, description: str) -> 'ChatBuilder':
        """Set chat description."""
        self.description = description
        return self
        
    def as_public(self, invite_link: str = None) -> 'ChatBuilder':
        """Mark as public chat."""
        self.is_public = True
        if invite_link:
            self.invite_link = invite_link
        return self
        
    def with_pinned_message(self, message_id: str) -> 'ChatBuilder':
        """Set pinned message."""
        self.pinned_message_id = message_id
        return self
        
    def build(self) -> Dict[str, Any]:
        """Build the chat dictionary."""
        chat = {
            "id": self.id,
            "title": self.title,
            "type": self.chat_type,
            "member_count": self.member_count,
            "is_public": self.is_public,
            "permissions": self.permissions
        }
        
        if self.description:
            chat["description"] = self.description
            
        if self.invite_link:
            chat["invite_link"] = self.invite_link
            
        if self.pinned_message_id:
            chat["pinned_message_id"] = self.pinned_message_id
            
        return chat


@dataclass
class VectorBuilder:
    """Builder for creating test vector objects."""
    
    id: str = field(default_factory=lambda: f"vec_{random.randint(1000, 9999)}")
    vector: List[float] = field(default_factory=lambda: [0.0] * 384)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def with_id(self, vector_id: str) -> 'VectorBuilder':
        """Set vector ID."""
        self.id = vector_id
        return self
        
    def with_dimensions(self, dimensions: int) -> 'VectorBuilder':
        """Set vector dimensions."""
        self.vector = [random.uniform(-1.0, 1.0) for _ in range(dimensions)]
        return self
        
    def with_random_vector(self, dimensions: int = 384) -> 'VectorBuilder':
        """Create random normalized vector."""
        # Generate random vector
        vector = [random.gauss(0, 1) for _ in range(dimensions)]
        
        # Normalize
        magnitude = sum(x * x for x in vector) ** 0.5
        if magnitude > 0:
            vector = [x / magnitude for x in vector]
            
        self.vector = vector
        return self
        
    def with_similar_vector(self, reference_vector: List[float], noise_level: float = 0.1) -> 'VectorBuilder':
        """Create vector similar to reference with added noise."""
        if len(reference_vector) != len(self.vector):
            self.vector = [0.0] * len(reference_vector)
            
        # Add controlled noise to reference vector
        noisy_vector = []
        for val in reference_vector:
            noise = random.gauss(0, noise_level)
            noisy_vector.append(val + noise)
            
        # Normalize
        magnitude = sum(x * x for x in noisy_vector) ** 0.5
        if magnitude > 0:
            noisy_vector = [x / magnitude for x in noisy_vector]
            
        self.vector = noisy_vector
        return self
        
    def with_metadata(self, key: str, value: Any) -> 'VectorBuilder':
        """Add metadata field."""
        self.metadata[key] = value
        return self
        
    def with_message_metadata(self, message_id: str, content: str, timestamp: str = None) -> 'VectorBuilder':
        """Add standard message metadata."""
        if timestamp is None:
            timestamp = datetime.now().isoformat() + "Z"
            
        self.metadata.update({
            "message_id": message_id,
            "content": content,
            "timestamp": timestamp,
            "type": "message"
        })
        return self
        
    def with_person_metadata(self, person_id: str, name: str) -> 'VectorBuilder':
        """Add standard person metadata."""
        self.metadata.update({
            "person_id": person_id,
            "name": name,
            "type": "person"
        })
        return self
        
    def build(self) -> Dict[str, Any]:
        """Build the vector dictionary."""
        return {
            "id": self.id,
            "vector": self.vector,
            "payload": self.metadata
        }


@dataclass 
class ThreadBuilder:
    """Builder for creating test thread objects."""
    
    id: str = field(default_factory=lambda: f"thread_{random.randint(1000, 9999)}")
    chat_id: str = "chat_123"
    title: str = "Test Thread"
    message_count: int = 10
    participants: List[str] = field(default_factory=lambda: ["user_1", "user_2"])
    created_at: str = field(default_factory=lambda: datetime.now().isoformat() + "Z")
    last_activity: str = field(default_factory=lambda: datetime.now().isoformat() + "Z")
    is_active: bool = True
    tags: List[str] = field(default_factory=list)
    
    def with_id(self, thread_id: str) -> 'ThreadBuilder':
        """Set thread ID."""
        self.id = thread_id
        return self
        
    def with_chat_id(self, chat_id: str) -> 'ThreadBuilder':
        """Set chat ID."""
        self.chat_id = chat_id
        return self
        
    def with_title(self, title: str) -> 'ThreadBuilder':
        """Set thread title."""
        self.title = title
        return self
        
    def with_messages(self, count: int) -> 'ThreadBuilder':
        """Set message count."""
        self.message_count = count
        return self
        
    def with_participants(self, participants: List[str]) -> 'ThreadBuilder':
        """Set thread participants."""
        self.participants = participants
        return self
        
    def with_activity_window(self, days_ago: int) -> 'ThreadBuilder':
        """Set thread activity within specified time window."""
        end_time = datetime.now()
        start_time = end_time - timedelta(days=days_ago)
        
        self.created_at = start_time.isoformat() + "Z"
        self.last_activity = end_time.isoformat() + "Z"
        return self
        
    def as_inactive(self) -> 'ThreadBuilder':
        """Mark thread as inactive."""
        self.is_active = False
        # Set last activity to over a week ago
        old_time = datetime.now() - timedelta(days=8)
        self.last_activity = old_time.isoformat() + "Z"
        return self
        
    def with_tags(self, tags: List[str]) -> 'ThreadBuilder':
        """Add tags to thread."""
        self.tags = tags
        return self
        
    def build(self) -> Dict[str, Any]:
        """Build the thread dictionary."""
        return {
            "id": self.id,
            "chat_id": self.chat_id,
            "title": self.title,
            "message_count": self.message_count,
            "participants": self.participants,
            "created_at": self.created_at,
            "last_activity": self.last_activity,
            "is_active": self.is_active,
            "tags": self.tags
        }


# Factory functions for convenience
def create_message(**kwargs) -> Dict[str, Any]:
    """Create a message with optional overrides."""
    builder = MessageBuilder()
    for key, value in kwargs.items():
        if hasattr(builder, key):
            setattr(builder, key, value)
    return builder.build()


def create_person(**kwargs) -> Dict[str, Any]:
    """Create a person with optional overrides."""
    builder = PersonBuilder()
    for key, value in kwargs.items():
        if hasattr(builder, key):
            setattr(builder, key, value)
    return builder.build()


def create_chat(**kwargs) -> Dict[str, Any]:
    """Create a chat with optional overrides."""
    builder = ChatBuilder()
    for key, value in kwargs.items():
        if hasattr(builder, key):
            setattr(builder, key, value)
    return builder.build()


def create_vector(**kwargs) -> Dict[str, Any]:
    """Create a vector with optional overrides."""
    builder = VectorBuilder()
    for key, value in kwargs.items():
        if hasattr(builder, key):
            setattr(builder, key, value)
    return builder.build()


def create_thread(**kwargs) -> Dict[str, Any]:
    """Create a thread with optional overrides."""
    builder = ThreadBuilder()
    for key, value in kwargs.items():
        if hasattr(builder, key):
            setattr(builder, key, value)
    return builder.build()


def create_batch_messages(count: int = 5, base_chat_id: str = "chat_123") -> List[Dict[str, Any]]:
    """Create a batch of related messages."""
    messages = []
    base_time = datetime.now()
    
    for i in range(count):
        timestamp = base_time + timedelta(minutes=i)
        message = (MessageBuilder()
                  .with_id(f"msg_{i+1}")
                  .with_content(f"Test message {i+1}")
                  .with_author(f"User {i % 3 + 1}")
                  .with_chat_id(base_chat_id)
                  .with_timestamp(timestamp)
                  .build())
        messages.append(message)
        
    return messages


def create_conversation_thread(participant_count: int = 3, message_count: int = 10) -> Dict[str, Any]:
    """Create a conversation thread with messages and participants."""
    participants = [f"user_{i+1}" for i in range(participant_count)]
    
    thread = (ThreadBuilder()
             .with_participants(participants)
             .with_messages(message_count)
             .build())
             
    messages = []
    base_time = datetime.now() - timedelta(hours=2)
    
    for i in range(message_count):
        author = participants[i % len(participants)]
        timestamp = base_time + timedelta(minutes=i * 5)
        
        message = (MessageBuilder()
                  .with_id(f"msg_{i+1}")
                  .with_content(f"Message {i+1} in conversation")
                  .with_author(author)
                  .with_chat_id(thread["chat_id"])
                  .with_timestamp(timestamp)
                  .build())
        messages.append(message)
        
    return {
        "thread": thread,
        "messages": messages
    }