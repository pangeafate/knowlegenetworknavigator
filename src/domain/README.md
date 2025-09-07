# Domain Layer

The domain layer contains the core business logic and entities for the Telegram HTML parser. This layer has no dependencies on external frameworks or infrastructure concerns.

## Purpose

Define the core business concepts and rules for parsing Telegram conversations into structured data suitable for knowledge graph construction.

## Structure

```
domain/
├── entities/          # Mutable business objects with identity
│   ├── message.py     # Core message entity with content and metadata
│   ├── person.py      # Person entity representing conversation participants
│   └── thread.py      # Thread entity for conversation grouping
└── value_objects/     # Immutable domain values
    ├── timestamp.py   # Timestamp handling with timezone support
    └── reaction.py    # Reaction value object for message reactions
```

## Core Entities

### Message (`entities/message.py`)
- **Purpose**: Represents a single message from Telegram conversation
- **Key Properties**: ID, content, timestamp, author, message type, metadata
- **Behaviors**: Content validation, metadata extraction, reply chain linking
- **Invariants**: Must have valid timestamp and author

### Person (`entities/person.py`)
- **Purpose**: Represents a conversation participant with identity
- **Key Properties**: ID, name, first/last seen, message count, profile data
- **Behaviors**: Profile aggregation, activity tracking, deduplication
- **Invariants**: Must have unique identifier and display name

### Thread (`entities/thread.py`)
- **Purpose**: Groups related messages into conversation threads
- **Key Properties**: ID, participants, start/end times, message count
- **Behaviors**: Message grouping, participant management, thread statistics
- **Invariants**: Must have at least one message and valid time bounds

## Value Objects

### Timestamp (`value_objects/timestamp.py`)
- **Purpose**: Immutable timestamp with timezone handling
- **Key Properties**: DateTime value, timezone, format validation
- **Behaviors**: Parsing from various formats, timezone conversion, comparison
- **Invariants**: Must be valid datetime with explicit timezone

### Reaction (`value_objects/reaction.py`)
- **Purpose**: Immutable representation of message reactions
- **Key Properties**: Emoji, count, participants
- **Behaviors**: Emoji validation, count aggregation, participant tracking
- **Invariants**: Must have valid emoji and positive count

## Domain Rules

1. **Message Integrity**: Every message must have valid timestamp and author
2. **Thread Consistency**: Thread time bounds must encompass all contained messages
3. **Person Uniqueness**: Person entities must have unique identifiers within scope
4. **Reaction Validity**: Reactions must reference valid messages and contain valid emojis
5. **Timestamp Ordering**: Message timestamps within threads must be chronologically ordered

## Usage Examples

```python
from src.domain.entities import Message, Person, Thread
from src.domain.value_objects import Timestamp, Reaction

# Create domain objects
person = Person(id="user123", name="John Doe")
timestamp = Timestamp.from_string("2025-09-06 15:30:00+00:00")
message = Message(
    id="msg001", 
    content="Hello world!", 
    author=person, 
    timestamp=timestamp
)
thread = Thread(id="thread001", participants=[person])
thread.add_message(message)
```

## Testing Strategy

- **Unit Tests**: Focus on business logic and invariant enforcement
- **Property Tests**: Validate domain rules under various inputs
- **Behavior Tests**: Ensure entities behave correctly in business scenarios
- **Invariant Tests**: Verify domain constraints are maintained

## Design Considerations

- **Immutability**: Value objects are immutable by design
- **Encapsulation**: Business rules are enforced within entity boundaries
- **Pure Functions**: Domain logic has no side effects
- **Rich Models**: Entities contain behavior, not just data
- **Language Ubiquity**: Code reflects business terminology exactly