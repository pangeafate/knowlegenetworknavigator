# Application Layer

The application layer orchestrates domain objects to fulfill specific use cases. It coordinates business logic without containing it, acting as a thin layer between the domain and infrastructure.

## Purpose

Implement application-specific workflows and use cases while maintaining clean separation from infrastructure concerns and external dependencies.

## Structure

```
application/
├── use_cases/              # High-level application workflows
│   ├── parse_telegram_file.py  # Main file parsing orchestration
│   └── extract_messages.py     # Message extraction coordination
└── services/               # Application-specific services
    ├── message_service.py      # Message processing coordination
    └── validation_service.py   # Data validation orchestration
```

## Use Cases

### Parse Telegram File (`use_cases/parse_telegram_file.py`)
- **Purpose**: Orchestrate complete file parsing workflow
- **Input**: File path and parsing configuration
- **Output**: Parsed message collection with metadata
- **Responsibilities**: 
  - Coordinate HTML parsing with message extraction
  - Manage error handling and validation
  - Ensure data consistency across parsing steps

### Extract Messages (`use_cases/extract_messages.py`)
- **Purpose**: Coordinate message extraction from parsed HTML
- **Input**: Parsed HTML structure
- **Output**: Domain message entities
- **Responsibilities**:
  - Orchestrate multiple extraction strategies
  - Handle message type variations
  - Maintain referential integrity for replies

## Application Services

### Message Service (`services/message_service.py`)
- **Purpose**: Coordinate message-related operations
- **Responsibilities**:
  - Message deduplication logic
  - Content normalization coordination
  - Metadata enrichment orchestration
  - Reply chain reconstruction coordination

### Validation Service (`services/validation_service.py`)
- **Purpose**: Orchestrate data quality validation
- **Responsibilities**:
  - Coordinate domain validation rules
  - Aggregate validation results
  - Provide comprehensive error reporting
  - Ensure data integrity across operations

## Application Patterns

### Command Pattern
```python
class ParseTelegramFileCommand:
    def __init__(self, file_path: str, options: ParseOptions):
        self.file_path = file_path
        self.options = options
    
    def execute(self) -> ParseResult:
        # Orchestrate parsing workflow
        pass
```

### Repository Pattern Interface
```python
class MessageRepository(ABC):
    @abstractmethod
    def save(self, message: Message) -> None:
        pass
    
    @abstractmethod
    def find_by_thread(self, thread_id: str) -> List[Message]:
        pass
```

### Unit of Work Pattern
```python
class ParseUnitOfWork:
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is None:
            self.commit()
        else:
            self.rollback()
```

## Design Principles

1. **Orchestration Not Implementation**: Coordinates domain objects, doesn't implement business logic
2. **Dependency Inversion**: Depends on abstractions, not concrete implementations
3. **Single Responsibility**: Each use case handles one specific workflow
4. **Error Handling**: Comprehensive error handling and recovery strategies
5. **Transaction Management**: Ensures data consistency across operations

## Error Handling Strategy

```python
class ParseResult:
    def __init__(self):
        self.messages: List[Message] = []
        self.errors: List[ParseError] = []
        self.warnings: List[ParseWarning] = []
    
    def is_success(self) -> bool:
        return len(self.errors) == 0
    
    def has_warnings(self) -> bool:
        return len(self.warnings) > 0
```

## Usage Examples

```python
from src.application.use_cases import ParseTelegramFile
from src.application.services import ValidationService

# Use case execution
parse_use_case = ParseTelegramFile(
    html_parser=html_parser,
    message_service=message_service,
    validation_service=validation_service
)

result = parse_use_case.execute(file_path="telegram_export.html")
if result.is_success():
    messages = result.messages
else:
    handle_errors(result.errors)
```

## Testing Strategy

- **Integration Tests**: Test complete use case workflows
- **Mock Dependencies**: Mock infrastructure dependencies for isolation
- **Error Scenarios**: Test error handling and recovery paths
- **Performance Tests**: Validate use case performance under load
- **Behavior Tests**: Ensure use cases fulfill business requirements

## Dependencies

- **Inbound**: Called by presentation layer (CLI, API)
- **Outbound**: Calls domain entities and infrastructure services
- **Abstractions**: Depends on interfaces, not implementations
- **Configuration**: Receives configuration from presentation layer