# Test Architecture Documentation

## Overview

This document describes the comprehensive test architecture for the Knowledge Network Navigator project. The architecture follows industry best practices for maintainable, scalable, and reliable test suites.

## Architecture Principles

### 1. Test Pyramid Structure
- **Unit Tests (70%)**: Fast, isolated tests for individual components
- **Integration Tests (20%)**: Tests for component interactions and data flow
- **End-to-End Tests (10%)**: Full system workflow validation

### 2. Test Organization
- Tests are organized by functionality and layer
- Consistent naming conventions across all test files
- Clear separation between unit, integration, and E2E tests

### 3. Shared Infrastructure
- Comprehensive fixture library for test data and mocks
- Reusable test utilities and patterns
- Optimized performance and resource management

## Directory Structure

```
test/
├── docs/                           # Test documentation
│   ├── TEST_ARCHITECTURE.md       # This document
│   ├── CONTRIBUTING.md             # Test contribution guidelines
│   └── PATTERNS_GUIDE.md           # Test patterns and conventions
│
├── utils/                          # Shared test utilities
│   ├── __init__.py
│   ├── assertions.py               # Custom assertion utilities
│   ├── builders.py                 # Test data builders
│   ├── containers.py               # Container management for integration tests
│   ├── mocks.py                    # Database and service mocking utilities
│   ├── optimization.py             # Performance optimization utilities
│   ├── patterns.py                 # Standardized test patterns
│   └── performance.py              # Performance monitoring tools
│
├── unit/                           # Unit tests
│   ├── embeddings/                 # Embeddings component tests
│   ├── application/                # Application service tests
│   └── infrastructure/             # Infrastructure layer tests
│
├── integration/                    # Integration tests
│   ├── database/                   # Database integration tests
│   ├── services/                   # Service integration tests
│   └── workflows/                  # End-to-end workflow tests
│
├── fixtures/                       # Test data fixtures
│   ├── sample_data.json           # Sample JSON data
│   ├── test_vectors.npy           # Sample vector data
│   └── mock_responses.yaml        # Mock API responses
│
├── conftest.py                     # Shared pytest configuration
└── pytest.ini                     # Pytest configuration file
```

## Core Components

### 1. Shared Fixtures (`conftest.py`)

The `conftest.py` file provides a comprehensive set of shared fixtures:

#### Database Fixtures
- `container_manager`: Session-scoped container management
- `neo4j_client`: Neo4j client for integration tests
- `qdrant_client`: Qdrant client for integration tests
- `database_factory`: Factory for creating test database objects

#### Mock Fixtures
- `mock_neo4j_driver`: Mock Neo4j driver for unit tests
- `mock_qdrant_client`: Mock Qdrant client for unit tests
- `database_mocks`: Combined database mocks
- `database_mocks_with_data`: Mocks pre-populated with test data

#### Test Data Fixtures
- `sample_message_data`: Individual message data
- `sample_message_list`: Batch of messages for testing
- `sample_person_data`: Person profile data
- `sample_chat_data`: Chat/group information
- `sample_vector_data`: Vector embeddings data
- `sample_thread_data`: Conversation thread data

#### Utility Fixtures
- `test_timer`: Performance timing utility
- `test_config`: Test configuration settings
- `network_error_simulator`: Network failure simulation
- `async_context`: Async test execution context

### 2. Test Utilities

#### Builders (`test/utils/builders.py`)
Provides fluent builder patterns for creating test data:

```python
# Create test message with builder pattern
message = (MessageBuilder()
    .with_content("Test message")
    .with_author("Test User")
    .with_timestamp(datetime.now())
    .build())

# Create similar vectors for similarity testing
vector = (VectorBuilder()
    .with_random_vector(384)
    .with_message_metadata("msg_123", "Test content")
    .build())
```

#### Assertions (`test/utils/assertions.py`)
Custom assertions for domain-specific validation:

```python
# Assert vector similarity
assert_vector_similarity(vector1, vector2, min_similarity=0.8)

# Assert message structure
assert_message_structure(message, required_fields=["id", "content"])

# Assert embedding quality
assert_embedding_quality(embedding, expected_dimensions=384)

# Assert search result quality
assert_search_results_quality(results, min_score=0.7)
```

#### Performance Monitoring (`test/utils/performance.py`)
Tools for monitoring and optimizing test performance:

```python
# Monitor test performance
with performance_monitor() as profiler:
    result = expensive_operation()
metrics = profiler.metrics

# Async performance tracking
@async_performance_tracker()
async def test_async_operation():
    await some_async_operation()
```

#### Patterns (`test/utils/patterns.py`)
Standardized patterns for consistent test structure:

```python
@standard_unit_test_structure
def test_example_operation(self, mock_dependency):
    """Test description following AAA pattern."""
    # Arrange
    # Act  
    # Assert
```

## Test Naming Conventions

### Test Files
- Unit tests: `test_{component_name}_{functionality}.py`
- Integration tests: `test_{system_name}_integration.py` 
- End-to-end tests: `test_{workflow_name}_e2e.py`

### Test Methods
- Unit tests: `test_{method_name}_{scenario}`
- Integration tests: `test_{operation}_{scenario}_integration`
- Error tests: `test_{operation}_raises_{exception}_when_{condition}`

### Fixtures
- Data fixtures: `{data_type}_data` or `{data_type}_{variant}_data`
- Mock fixtures: `mock_{service_name}` or `{service_name}_mock`
- Utility fixtures: `{utility_name}_{purpose}`

## Test Patterns

### 1. Arrange-Act-Assert (AAA) Pattern
All tests follow the AAA pattern with clear sections:

```python
def test_store_message_embeddings_with_valid_data(self, vector_manager, sample_messages):
    """Test storing message embeddings with valid input data."""
    # Arrange
    embeddings = [create_test_embedding() for _ in sample_messages]
    expected_count = len(embeddings)
    
    # Act
    result = vector_manager.store_message_embeddings(embeddings)
    
    # Assert
    assert result.success is True
    assert result.stored_count == expected_count
```

### 2. Test Data Builders
Use builder patterns for creating consistent test data:

```python
def test_person_profile_creation():
    # Create test person with builder
    person = (PersonBuilder()
        .with_name("John", "Doe")
        .with_username("@johndoe")
        .with_bio("Test user profile")
        .build())
    
    # Test person profile creation
    profile = PersonProfile.from_dict(person)
    assert profile.full_name == "John Doe"
```

### 3. Mock Configuration
Standardized mock object creation and configuration:

```python
@pytest.fixture
def configured_database_mocks():
    """Create pre-configured database mocks."""
    return DatabaseMockFactory.create_neo4j_mocks(with_data=True)
```

### 4. Error Testing
Consistent error scenario testing:

```python
def test_invalid_input_raises_validation_error(self):
    """Test that invalid input raises ValidationError."""
    ErrorTestPatterns.test_exception_handling(
        function_under_test,
        ValidationError,
        "Invalid input data",
        invalid_input_data
    )
```

## Integration Testing

### Container Management
Integration tests use Docker containers for real database testing:

```python
@pytest.mark.integration
def test_end_to_end_message_processing(container_manager):
    """Test complete message processing workflow."""
    # Use real Neo4j and Qdrant instances
    neo4j = container_manager.get_neo4j_client()
    qdrant = container_manager.get_qdrant_client()
    
    # Execute integration test
    processor = MessageProcessor(neo4j, qdrant)
    result = processor.process_messages(test_messages)
    
    assert result.success is True
```

### Test Isolation
Each integration test runs in isolation:

```python
def test_database_operations(neo4j_client, qdrant_client):
    """Test database operations with automatic cleanup."""
    # Database is automatically reset after each test
    # via container_manager.reset_databases()
```

## Performance Optimization

### Test Execution Speed
- Use appropriate fixture scopes (function, class, module, session)
- Cache expensive setup operations
- Minimize test data size
- Use lightweight mocks for heavy objects

### Memory Management
- Force garbage collection before/after heavy tests
- Use in-memory databases when possible
- Implement proper cleanup in fixtures

### Parallel Execution
- Mark tests as parallel-safe when applicable
- Use shared fixtures for common setup
- Optimize database connection pooling

## Error Handling and Reliability

### Network Resilience
Tests include network error simulation:

```python
def test_network_error_handling(network_error_simulator):
    """Test service resilience to network failures."""
    network_error_simulator.set_failure_rate(0.3)
    
    # Service should handle intermittent failures
    result = service.perform_operation_with_retry()
    assert result.success is True
```

### Async Testing
Comprehensive async test support:

```python
@pytest.mark.asyncio
async def test_async_operation_with_timeout():
    """Test async operation completes within timeout."""
    async with async_performance_monitor() as profiler:
        result = await async_operation()
    
    assert result is not None
    assert profiler.metrics.execution_time < 5.0
```

## Quality Metrics and Reporting

### Coverage Requirements
- Unit tests: Minimum 90% line coverage
- Integration tests: Cover all critical paths
- E2E tests: Cover main user workflows

### Performance Benchmarks
- Unit tests: < 100ms per test
- Integration tests: < 5s per test
- E2E tests: < 30s per test

### Reliability Standards
- Zero flaky tests in CI/CD pipeline
- All tests must be deterministic
- Proper cleanup and resource management

## Configuration

### Pytest Configuration (`pytest.ini`)
```ini
[tool:pytest]
testpaths = test
python_files = test_*.py
python_classes = Test*
python_functions = test_*
markers =
    unit: Unit tests
    integration: Integration tests
    slow: Slow-running tests
    database: Tests requiring database
    async: Async tests
addopts = 
    --strict-markers
    --strict-config
    --cov=src
    --cov-report=html
    --cov-report=term-missing
    --cov-fail-under=80
```

### Environment Configuration
Tests use environment variables for configuration:
- `USE_TEST_CONTAINERS`: Force container usage
- `TEST_DATABASE_URL`: Override database connection
- `TEST_LOG_LEVEL`: Set logging level for tests
- `PARALLEL_TESTS`: Enable/disable parallel execution

## Contributing Guidelines

### Adding New Tests
1. Follow naming conventions
2. Use appropriate test patterns
3. Include proper documentation
4. Add performance benchmarks if applicable
5. Ensure tests are deterministic

### Modifying Existing Tests
1. Maintain backward compatibility
2. Update related documentation
3. Check impact on test performance
4. Verify test isolation is maintained

### Test Review Checklist
- [ ] Follows AAA pattern
- [ ] Uses standard naming conventions  
- [ ] Includes appropriate assertions
- [ ] Has proper cleanup/isolation
- [ ] Runs within performance bounds
- [ ] Is properly documented
- [ ] Uses shared utilities when appropriate

## Best Practices

### Do's
- Use descriptive test names that explain the scenario
- Follow the AAA pattern consistently
- Use builders for creating test data
- Mock external dependencies
- Test both happy and error paths
- Use appropriate fixture scopes
- Include performance assertions for critical operations

### Don'ts
- Don't create overly complex test setups
- Don't test implementation details
- Don't use sleep() for timing - use proper async patterns
- Don't leave tests that pass accidentally
- Don't duplicate test logic across files
- Don't ignore test performance degradation

## Troubleshooting

### Common Issues
1. **Flaky tests**: Usually due to timing issues, improper cleanup, or external dependencies
2. **Slow tests**: Check fixture scopes, mock usage, and test data size
3. **Memory issues**: Implement proper cleanup and use memory optimization utilities
4. **Container startup failures**: Verify Docker setup and resource availability

### Debugging Tools
- Use `test_timer` fixture for performance profiling
- Enable verbose logging with `TEST_LOG_LEVEL=DEBUG`
- Use `network_error_simulator` for testing error handling
- Run tests with `--pdb` for interactive debugging

## Future Enhancements

### Planned Improvements
- Visual regression testing for UI components
- Property-based testing with Hypothesis
- Contract testing for API endpoints
- Performance regression detection
- Automated test generation from specifications

### Monitoring and Analytics
- Test execution time trending
- Coverage trend analysis
- Flaky test detection and reporting
- Resource usage optimization recommendations