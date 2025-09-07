# Test Suite

Comprehensive test suite following GL-TDD (Test-Driven Development) principles with 100% coverage for new code and robust testing strategies across all layers.

## Purpose

Ensure code quality, reliability, and maintainability through comprehensive testing that validates business logic, integration points, and end-to-end workflows.

## Structure

```
test/
├── unit/           # Isolated component testing
├── integration/    # Multi-component interaction testing  
├── e2e/           # End-to-end workflow testing
└── fixtures/      # Test data and mock objects
```

## Testing Layers

### Unit Tests (`unit/`)
- **Purpose**: Test individual components in complete isolation
- **Scope**: Single classes/functions with all dependencies mocked
- **Coverage Target**: 100% for new code, 90% overall
- **Speed**: < 1ms per test, complete suite < 5 seconds
- **Focus**: Business logic, edge cases, error conditions

### Integration Tests (`integration/`)
- **Purpose**: Test component interactions and external dependencies
- **Scope**: Multiple components working together
- **Coverage Target**: All major integration points
- **Speed**: < 100ms per test, complete suite < 30 seconds  
- **Focus**: Data flow, interface contracts, dependency integration

### End-to-End Tests (`e2e/`)
- **Purpose**: Test complete user workflows from start to finish
- **Scope**: Full application stack with real data
- **Coverage Target**: All critical user journeys
- **Speed**: < 5 seconds per test, complete suite < 2 minutes
- **Focus**: User scenarios, performance requirements, system behavior

### Fixtures (`fixtures/`)
- **Purpose**: Provide consistent test data and mock objects
- **Contents**: Sample HTML files, expected parsing results, test configurations
- **Management**: Version controlled, documented, and maintained

## Testing Strategies

### Domain Layer Testing
```python
# test/unit/domain/test_message.py
def test_message_creation_with_valid_data():
    """Test that Message entity can be created with valid input"""
    timestamp = Timestamp.from_string("2025-09-06T15:30:00+00:00")
    person = Person(id="user123", name="John")
    
    message = Message(
        id="msg001",
        content="Hello world!",
        author=person,
        timestamp=timestamp
    )
    
    assert message.id == "msg001"
    assert message.content == "Hello world!"
    assert message.author == person
    assert message.timestamp == timestamp

def test_message_creation_fails_with_invalid_timestamp():
    """Test that Message creation fails with invalid timestamp"""
    with pytest.raises(ValueError, match="Invalid timestamp"):
        Message(
            id="msg001",
            content="Hello",
            author=Person(id="u1", name="John"),
            timestamp="invalid"
        )
```

### Application Layer Testing
```python
# test/integration/application/test_parse_telegram_file.py
def test_parse_telegram_file_success():
    """Test complete file parsing workflow"""
    # Given
    file_path = "test/fixtures/sample_telegram.html"
    html_parser = Mock()
    message_service = Mock()
    
    use_case = ParseTelegramFile(html_parser, message_service)
    
    # When  
    result = use_case.execute(file_path)
    
    # Then
    assert result.is_success()
    assert len(result.messages) > 0
    html_parser.parse.assert_called_once_with(file_path)
```

### Infrastructure Layer Testing
```python
# test/unit/infrastructure/test_message_extractor.py
def test_extract_regular_message():
    """Test extraction of regular message from HTML"""
    # Given
    html_element = BeautifulSoup(
        '<div class="message">Hello world!</div>', 
        'html.parser'
    )
    extractor = MessageExtractor()
    
    # When
    message = extractor.extract(html_element)
    
    # Then
    assert message.content == "Hello world!"
    assert message.type == MessageType.REGULAR
```

## Test Data Management

### Fixture Organization
```
fixtures/
├── html_samples/           # Sample Telegram HTML files
│   ├── basic_conversation.html
│   ├── complex_replies.html
│   ├── with_reactions.html
│   └── malformed_structure.html
├── expected_results/       # Expected parsing outputs
│   ├── basic_messages.json
│   ├── complex_threads.json
│   └── reaction_data.json
├── factories/              # Test object factories
│   ├── message_factory.py
│   ├── person_factory.py
│   └── thread_factory.py
└── mocks/                 # Mock implementations
    ├── mock_html_parser.py
    └── mock_file_adapter.py
```

### Factory Pattern for Test Data
```python
# test/fixtures/factories/message_factory.py
class MessageFactory:
    @staticmethod
    def create_regular_message(**kwargs) -> Message:
        defaults = {
            'id': fake.uuid4(),
            'content': fake.sentence(),
            'author': PersonFactory.create_person(),
            'timestamp': Timestamp.now(),
            'type': MessageType.REGULAR
        }
        return Message(**{**defaults, **kwargs})
    
    @staticmethod
    def create_reply_message(original_message: Message, **kwargs) -> Message:
        defaults = {
            'type': MessageType.REPLY,
            'reply_to': original_message
        }
        return MessageFactory.create_regular_message(**{**defaults, **kwargs})
```

## Test Configuration

### pytest Configuration
```python
# test/conftest.py
@pytest.fixture
def sample_html_file():
    """Provide path to sample HTML file for testing"""
    return "test/fixtures/html_samples/basic_conversation.html"

@pytest.fixture
def mock_html_parser():
    """Provide mock HTML parser for unit tests"""
    parser = Mock(spec=HtmlParser)
    parser.parse.return_value = BeautifulSoup("<html></html>", 'html.parser')
    return parser

@pytest.fixture(autouse=True)
def reset_singletons():
    """Reset singleton instances between tests"""
    yield
    # Cleanup code here
```

### Test Markers
```python
# Mark slow tests for optional execution
@pytest.mark.slow
def test_large_file_parsing():
    """Test parsing of large HTML file (>100MB)"""
    pass

# Mark integration tests
@pytest.mark.integration
def test_complete_parsing_workflow():
    """Test end-to-end parsing workflow"""
    pass

# Mark tests requiring external resources
@pytest.mark.external
def test_with_real_telegram_file():
    """Test with actual Telegram export file"""
    pass
```

## Performance Testing

### Memory Usage Tests
```python
@pytest.mark.performance
def test_memory_usage_within_limits():
    """Test that parsing doesn't exceed memory limits"""
    import psutil
    import os
    
    process = psutil.Process(os.getpid())
    memory_before = process.memory_info().rss
    
    # Execute parsing
    result = parse_large_file("test/fixtures/large_file.html")
    
    memory_after = process.memory_info().rss
    memory_increase = (memory_after - memory_before) / 1024 / 1024  # MB
    
    assert memory_increase < 200, f"Memory usage increased by {memory_increase}MB"
```

### Timing Tests
```python
@pytest.mark.performance
def test_parsing_performance():
    """Test that parsing meets performance requirements"""
    import time
    
    start_time = time.time()
    result = parse_file("test/fixtures/10k_messages.html")
    end_time = time.time()
    
    parsing_time = end_time - start_time
    messages_per_second = len(result.messages) / parsing_time
    
    assert messages_per_second > 1000, f"Only {messages_per_second:.2f} msgs/sec"
```

## Continuous Integration

### Test Execution Pipeline
1. **Fast Tests**: Unit tests run on every commit
2. **Integration Tests**: Run on pull requests
3. **E2E Tests**: Run on merge to main branch
4. **Performance Tests**: Run nightly
5. **Coverage Reports**: Generated and tracked over time

### Quality Gates
- Minimum 90% test coverage for new code
- All tests must pass before merge
- Performance tests must meet established benchmarks
- No critical security vulnerabilities in dependencies

## Test-Driven Development Process

1. **Red**: Write failing test that describes desired behavior
2. **Green**: Write minimal code to make test pass
3. **Refactor**: Improve code quality while keeping tests green
4. **Repeat**: Continue cycle for each new feature

### TDD Example Workflow
```python
# Step 1: Write failing test
def test_message_has_word_count():
    message = Message(content="Hello world!")
    assert message.word_count == 2  # This will fail

# Step 2: Implement feature
class Message:
    def __init__(self, content: str):
        self.content = content
    
    @property
    def word_count(self) -> int:
        return len(self.content.split())

# Step 3: Refactor and enhance
class Message:
    @property
    def word_count(self) -> int:
        """Count words, handling punctuation and whitespace properly"""
        import re
        words = re.findall(r'\b\w+\b', self.content)
        return len(words)
```

## Testing Tools and Libraries

- **pytest**: Primary testing framework
- **pytest-cov**: Coverage reporting
- **pytest-mock**: Mocking utilities
- **factory-boy**: Test data generation
- **faker**: Realistic fake data
- **memory-profiler**: Memory usage monitoring
- **pytest-benchmark**: Performance benchmarking

## Best Practices

1. **Test Names**: Descriptive names that explain the scenario
2. **Arrange-Act-Assert**: Clear test structure
3. **One Assertion**: Each test validates one specific behavior
4. **Isolated Tests**: No dependencies between test cases
5. **Fast Tests**: Keep test execution time minimal
6. **Reliable Tests**: Tests should be deterministic and stable