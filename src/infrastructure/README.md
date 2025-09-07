# Infrastructure Layer

The infrastructure layer handles external concerns and technical implementation details. It provides concrete implementations of the interfaces defined by the application layer.

## Purpose

Implement technical concerns for data parsing, file I/O, and external integrations while isolating the domain and application layers from implementation details.

## Structure

```
infrastructure/
├── parsers/                    # HTML parsing and data extraction
│   ├── html_parser.py          # BeautifulSoup HTML parsing wrapper
│   ├── message_extractor.py    # Message content and metadata extraction
│   ├── reply_extractor.py      # Reply chain reconstruction logic
│   └── reaction_extractor.py   # Reaction and emoji processing
└── adapters/                   # External data source adapters
    ├── file_adapter.py         # File system I/O operations
    └── data_adapter.py         # Data format transformation
```

## Parser Components

### HTML Parser (`parsers/html_parser.py`)
- **Purpose**: Wrap BeautifulSoup4 for consistent HTML parsing
- **Responsibilities**:
  - HTML document loading and validation
  - Encoding detection and normalization
  - Parser configuration management
  - Error handling for malformed HTML

### Message Extractor (`parsers/message_extractor.py`)
- **Purpose**: Extract message content and metadata from HTML elements
- **Responsibilities**:
  - Message content parsing from various HTML structures
  - Metadata extraction (timestamps, authors, types)
  - Multi-language content handling (Russian/English)
  - Message type detection (regular, system, forwarded)

### Reply Extractor (`parsers/reply_extractor.py`)
- **Purpose**: Reconstruct conversation threads and reply chains
- **Responsibilities**:
  - Identify reply relationships from HTML structure
  - Build conversation thread hierarchies
  - Handle complex nested reply patterns
  - Maintain thread continuity and ordering

### Reaction Extractor (`parsers/reaction_extractor.py`)
- **Purpose**: Extract emoji reactions and interaction data
- **Responsibilities**:
  - Parse emoji reactions from HTML elements
  - Count reaction instances and participants
  - Handle various reaction display formats
  - Validate emoji encoding and representation

## Adapter Components

### File Adapter (`adapters/file_adapter.py`)
- **Purpose**: Handle file system operations and I/O
- **Responsibilities**:
  - File reading with proper encoding detection
  - Directory traversal for multiple files
  - Memory-efficient streaming for large files
  - Error handling for file access issues

### Data Adapter (`adapters/data_adapter.py`)
- **Purpose**: Transform parsed data into domain objects
- **Responsibilities**:
  - Convert HTML parsing results to domain entities
  - Handle data type transformations
  - Manage object creation and validation
  - Provide data mapping and normalization

## Technical Patterns

### Parser Strategy Pattern
```python
class MessageParsingStrategy(ABC):
    @abstractmethod
    def can_parse(self, element: BeautifulSoup) -> bool:
        pass
    
    @abstractmethod
    def parse(self, element: BeautifulSoup) -> Message:
        pass

class RegularMessageParser(MessageParsingStrategy):
    def can_parse(self, element: BeautifulSoup) -> bool:
        return element.has_attr('class') and 'message' in element['class']
```

### Adapter Pattern
```python
class TelegramHtmlAdapter:
    def __init__(self, html_parser: HtmlParser):
        self.html_parser = html_parser
    
    def adapt(self, html_content: str) -> List[Message]:
        parsed_html = self.html_parser.parse(html_content)
        return self._extract_messages(parsed_html)
```

### Builder Pattern
```python
class MessageBuilder:
    def __init__(self):
        self._message = {}
    
    def with_content(self, content: str) -> 'MessageBuilder':
        self._message['content'] = content
        return self
    
    def with_timestamp(self, timestamp: str) -> 'MessageBuilder':
        self._message['timestamp'] = Timestamp.from_string(timestamp)
        return self
    
    def build(self) -> Message:
        return Message(**self._message)
```

## Error Handling

### Parsing Errors
```python
class ParseError(Exception):
    def __init__(self, message: str, element: Optional[BeautifulSoup] = None):
        super().__init__(message)
        self.element = element
        self.context = self._extract_context(element)

class MalformedHtmlError(ParseError):
    pass

class MessageExtractionError(ParseError):
    pass
```

### Resilience Patterns
- **Graceful Degradation**: Continue parsing when individual messages fail
- **Fallback Strategies**: Multiple parsing approaches for different HTML formats
- **Error Collection**: Gather all errors for comprehensive reporting
- **Retry Logic**: Retry failed operations with different strategies

## Performance Considerations

### Memory Management
- **Streaming Parsing**: Process large files without loading entirely into memory
- **Object Pooling**: Reuse parser objects to reduce allocation overhead
- **Lazy Loading**: Load data on demand to minimize memory footprint
- **Garbage Collection**: Explicit cleanup of parsed HTML structures

### Processing Optimization
- **Batch Processing**: Process multiple messages in batches
- **Parallel Parsing**: Use threading for independent parsing operations
- **Caching**: Cache parsed elements to avoid redundant processing
- **Profiling**: Monitor performance bottlenecks and optimize accordingly

## Configuration

### Parser Configuration
```python
@dataclass
class ParsingConfig:
    encoding: str = 'utf-8'
    parser_type: str = 'lxml'
    strict_mode: bool = False
    batch_size: int = 1000
    max_file_size: int = 100_000_000  # 100MB
    timeout_seconds: int = 300
```

## Testing Strategy

- **Unit Tests**: Test individual parser components in isolation
- **Integration Tests**: Test complete parsing workflows
- **Performance Tests**: Validate parsing speed and memory usage
- **Error Tests**: Verify error handling for various failure scenarios
- **Data Tests**: Test with real Telegram HTML files of various formats

## Dependencies

- **BeautifulSoup4**: HTML parsing library
- **lxml**: Fast XML/HTML parser backend
- **python-dateutil**: Flexible date/time parsing
- **chardet**: Character encoding detection