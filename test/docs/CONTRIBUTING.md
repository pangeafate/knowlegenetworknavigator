# Test Contributing Guidelines

## Overview

This document provides guidelines for contributing to the test suite of the Knowledge Network Navigator project. Following these guidelines ensures consistency, maintainability, and reliability across all tests.

## Quick Start

### Setting Up Your Test Environment

1. **Install Dependencies**
   ```bash
   pip install -r requirements-test.txt
   ```

2. **Set Up Test Containers (for integration tests)**
   ```bash
   docker-compose -f docker-compose.test.yml up -d
   ```

3. **Run Tests**
   ```bash
   # Run all tests
   pytest

   # Run only unit tests
   pytest -m unit

   # Run with coverage
   pytest --cov=src --cov-report=html
   ```

## Writing Tests

### Test File Organization

#### Create New Test Files
```python
"""
Brief description of what this test module covers.

Tests for [Component/Feature] [specific functionality].
Follows the established patterns for [unit/integration/e2e] tests.
"""

import pytest
from unittest.mock import Mock, patch

from src.path.to.module import ClassUnderTest
from test.utils.builders import MessageBuilder, PersonBuilder
from test.utils.assertions import assert_vector_similarity
from test.utils.patterns import standard_unit_test_structure

class TestClassUnderTest:
    """Test suite for ClassUnderTest."""
    
    @standard_unit_test_structure
    def test_method_name_with_valid_input(self, required_fixtures):
        """Test method behavior with valid input data.
        
        Follows AAA pattern:
        - Arrange: Set up valid input data and mocks
        - Act: Execute the method under test
        - Assert: Verify expected outcomes
        """
        # Arrange
        input_data = MessageBuilder().with_content("test").build()
        expected_result = "expected_value"
        
        # Act
        result = ClassUnderTest().method_name(input_data)
        
        # Assert
        assert result == expected_result
```

### Test Naming Conventions

#### Test Files
- **Unit tests**: `test_{component}_{functionality}.py`
  - Example: `test_vector_manager_initialization.py`
- **Integration tests**: `test_{system}_{operation}_integration.py`
  - Example: `test_database_operations_integration.py`
- **End-to-end tests**: `test_{workflow}_e2e.py`
  - Example: `test_message_processing_workflow_e2e.py`

#### Test Methods
Follow the pattern: `test_{method}_{scenario}_{expected_outcome}`

**Good Examples:**
```python
def test_store_embeddings_with_valid_data_returns_success(self):
def test_search_vectors_with_empty_collection_returns_empty_list(self):
def test_init_with_none_client_raises_value_error(self):
```

**Bad Examples:**
```python
def test_store_embeddings(self):  # Too generic
def test_error_case(self):        # Not descriptive
def test_1(self):                 # No meaning
```

### Test Structure - AAA Pattern

Every test must follow the Arrange-Act-Assert pattern:

```python
def test_example_operation(self, fixture_dependency):
    """Test description explaining the scenario and expected outcome."""
    # Arrange
    input_data = create_test_input()
    expected_output = "expected_result"
    mock_dependency.configure_return_value(expected_output)
    
    # Act
    actual_result = system_under_test.operation(input_data)
    
    # Assert
    assert actual_result == expected_output
    mock_dependency.assert_called_once_with(input_data)
```

### Using Test Utilities

#### Test Data Builders
Use builders for creating consistent test data:

```python
def test_message_processing(self):
    # Create test message with builder
    message = (MessageBuilder()
        .with_content("Test message")
        .with_author("Test User")
        .with_timestamp(datetime.now())
        .build())
    
    # Create batch of related messages
    messages = create_batch_messages(count=5, base_chat_id="chat_123")
```

#### Custom Assertions
Use domain-specific assertions when available:

```python
def test_vector_similarity(self):
    vector1 = create_test_vector()
    vector2 = create_similar_vector(vector1)
    
    # Use custom assertion instead of manual calculation
    assert_vector_similarity(vector1, vector2, min_similarity=0.8)
```

#### Performance Monitoring
Monitor performance for critical operations:

```python
def test_expensive_operation(self, test_timer):
    with test_timer:
        result = expensive_operation()
    
    assert_performance_within_bounds(
        test_timer.elapsed, 
        max_time=2.0, 
        operation_name="expensive_operation"
    )
```

## Test Types and Markers

### Unit Tests
Test individual components in isolation:

```python
import pytest

@pytest.mark.unit
class TestVectorManager:
    """Unit tests for VectorManager class."""
    
    def test_initialization_with_valid_client(self, mock_qdrant_client):
        """Test VectorManager initializes correctly with valid client."""
        manager = VectorManager(mock_qdrant_client)
        assert manager.client == mock_qdrant_client
```

### Integration Tests
Test component interactions:

```python
@pytest.mark.integration
class TestDatabaseIntegration:
    """Integration tests for database operations."""
    
    def test_store_and_retrieve_messages(self, container_manager):
        """Test storing and retrieving messages through full stack."""
        # Uses real database containers
        neo4j = container_manager.get_neo4j_client()
        qdrant = container_manager.get_qdrant_client()
        
        processor = MessageProcessor(neo4j, qdrant)
        result = processor.process_messages(test_messages)
        
        assert result.success is True
```

### Async Tests
For testing asynchronous operations:

```python
@pytest.mark.asyncio
async def test_async_operation(self):
    """Test asynchronous operation completes successfully."""
    result = await async_operation()
    assert result is not None
```

### Slow Tests
Mark tests that take longer to run:

```python
@pytest.mark.slow
def test_large_dataset_processing(self):
    """Test processing of large dataset (marked as slow)."""
    large_dataset = create_large_test_dataset()
    result = process_dataset(large_dataset)
    assert len(result) == len(large_dataset)
```

## Fixtures and Test Data

### Creating Fixtures

#### Simple Fixtures
```python
@pytest.fixture
def sample_message():
    """Provide a sample message for testing."""
    return {
        "id": "msg_123",
        "content": "Test message",
        "author": "Test User",
        "timestamp": "2023-01-01T12:00:00Z"
    }
```

#### Parametrized Fixtures
```python
@pytest.fixture(params=["small", "medium", "large"])
def dataset_size(request):
    """Provide different dataset sizes for testing."""
    sizes = {
        "small": 10,
        "medium": 100, 
        "large": 1000
    }
    return sizes[request.param]
```

#### Scoped Fixtures
Use appropriate scopes for performance:

```python
@pytest.fixture(scope="session")
def expensive_setup():
    """Session-scoped fixture for expensive setup."""
    setup_data = perform_expensive_setup()
    yield setup_data
    cleanup_expensive_resources(setup_data)

@pytest.fixture(scope="module")
def shared_database():
    """Module-scoped database for related tests."""
    db = create_test_database()
    yield db
    db.cleanup()
```

### Test Data Management

#### Use Builders for Complex Data
```python
def create_conversation_thread():
    """Create a complete conversation thread with messages."""
    thread = (ThreadBuilder()
        .with_participants(["user1", "user2", "user3"])
        .with_messages(10)
        .build())
    
    messages = create_batch_messages(
        count=10, 
        base_chat_id=thread["chat_id"]
    )
    
    return {"thread": thread, "messages": messages}
```

#### External Test Data Files
For large or complex test data:

```python
@pytest.fixture
def sample_chat_data():
    """Load sample chat data from file."""
    import json
    with open("test/fixtures/sample_chat.json") as f:
        return json.load(f)
```

## Mocking Guidelines

### Database Mocks
Use the provided mock factories:

```python
def test_database_operation(self):
    # Create comprehensive database mocks
    mocks = DatabaseMockFactory.create_neo4j_mocks(with_data=True)
    neo4j_driver = mocks["driver"]
    
    # Configure mock behavior
    neo4j_driver.session().run.return_value.single.return_value = {
        "result": "test_data"
    }
```

### Service Mocks
Mock external services consistently:

```python
@pytest.fixture
def mock_embedding_service():
    """Mock embedding service with realistic behavior."""
    mock = Mock(spec=EmbeddingService)
    mock.generate_embedding.return_value = [0.1] * 384
    mock.batch_generate_embeddings.return_value = [[0.1] * 384] * 10
    return mock
```

### Async Mocks
For asynchronous code:

```python
@pytest.fixture
def mock_async_database():
    """Mock async database operations."""
    mock = AsyncMock()
    mock.execute_query.return_value = {"result": "success"}
    return mock
```

## Error Testing

### Exception Testing
Test error conditions thoroughly:

```python
def test_invalid_input_raises_validation_error(self):
    """Test that invalid input raises ValidationError with specific message."""
    invalid_data = {"invalid": "data"}
    
    with pytest.raises(ValidationError, match="Invalid message format"):
        MessageProcessor().process_message(invalid_data)
```

### Network Error Simulation
Test resilience to network failures:

```python
def test_network_error_resilience(self, network_error_simulator):
    """Test service handles network errors gracefully."""
    network_error_simulator.set_failure_rate(0.5)
    
    # Service should retry and eventually succeed
    result = service_with_retry.perform_operation()
    assert result.success is True
```

## Performance Testing

### Timing Critical Operations
```python
def test_search_performance(self, test_timer):
    """Test that search completes within acceptable time."""
    large_collection = create_large_vector_collection()
    query_vector = create_test_vector()
    
    with test_timer:
        results = vector_search.search(large_collection, query_vector)
    
    assert len(results) > 0
    assert_performance_within_bounds(
        test_timer.elapsed, 
        max_time=1.0,
        operation_name="vector_search"
    )
```

### Memory Usage Testing
```python
@MemoryOptimizer.minimize_memory_footprint
def test_large_batch_processing(self):
    """Test processing large batches without memory issues."""
    large_batch = create_large_message_batch(size=10000)
    
    with MemoryOptimizer.memory_limit(limit_mb=500):
        result = processor.process_batch(large_batch)
    
    assert result.success is True
```

## Integration Test Guidelines

### Container-Based Testing
For integration tests requiring real databases:

```python
@pytest.mark.integration
def test_end_to_end_workflow(container_manager):
    """Test complete workflow using real database containers."""
    # Get real database clients
    neo4j = container_manager.get_neo4j_client()
    qdrant = container_manager.get_qdrant_client()
    
    # Execute real operations
    workflow = MessageProcessingWorkflow(neo4j, qdrant)
    result = workflow.execute(test_messages)
    
    # Verify database state
    assert_database_state_consistency(
        before_state={},
        after_state=get_database_state(neo4j, qdrant),
        expected_changes={"message_count": len(test_messages)}
    )
```

### Test Isolation
Ensure tests don't interfere with each other:

```python
def test_isolated_operation(neo4j_client):
    """Test operation with automatic database cleanup."""
    # Database is automatically reset after each test
    # via container_manager.reset_databases()
    
    # Perform operations that modify database state
    create_test_data_in_database(neo4j_client)
    
    # Test passes/fails based on this test's operations only
    assert verify_expected_state(neo4j_client)
```

## Code Quality Standards

### Test Coverage
- Maintain minimum 80% line coverage
- Focus on critical path coverage over percentage
- Use coverage reports to identify gaps:
  ```bash
  pytest --cov=src --cov-report=html
  ```

### Code Style
Follow the same style guidelines as production code:
- Use type hints where appropriate
- Follow PEP 8 naming conventions
- Include docstrings for test classes and complex test methods
- Use meaningful variable names

### Documentation
Document complex test scenarios:

```python
def test_complex_scenario(self):
    """Test complex interaction between multiple components.
    
    This test verifies that when processing a batch of messages:
    1. Messages are properly validated
    2. Embeddings are generated for valid messages
    3. Invalid messages are logged but don't stop processing
    4. Results are stored in both Neo4j and Qdrant
    5. Metrics are updated correctly
    
    The test uses real database containers to ensure end-to-end
    functionality works as expected in production.
    """
```

## Common Patterns and Anti-Patterns

### ✅ Good Practices

#### Clear Test Intent
```python
def test_store_embeddings_with_duplicate_ids_overwrites_existing(self):
    """Clear test name explains exactly what's being tested."""
    # Test implementation
```

#### Proper Setup and Cleanup
```python
@pytest.fixture
def clean_database(container_manager):
    """Ensure clean database state."""
    container_manager.reset_databases()
    yield container_manager
    container_manager.reset_databases()
```

#### Comprehensive Error Testing
```python
@pytest.mark.parametrize("invalid_input", [
    None,
    "",
    {"missing": "required_fields"},
    {"invalid": "data_types"}
])
def test_validation_handles_invalid_inputs(self, invalid_input):
    """Test validation handles various invalid input types."""
    with pytest.raises(ValidationError):
        validate_input(invalid_input)
```

### ❌ Anti-Patterns to Avoid

#### Testing Implementation Details
```python
# Bad - tests internal implementation
def test_uses_correct_algorithm(self):
    assert processor._algorithm == "specific_algorithm"

# Good - tests behavior
def test_produces_correct_results(self):
    result = processor.process(input_data)
    assert result.meets_requirements()
```

#### Overly Complex Test Setup
```python
# Bad - complex setup obscures test intent
def test_with_complex_setup(self):
    # 50 lines of setup code
    setup_database_with_complex_state()
    configure_multiple_services()
    create_intricate_test_data()
    # Actual test is buried

# Good - simple, focused setup
def test_with_clear_setup(self, prepared_test_data):
    result = service.operation(prepared_test_data)
    assert result.is_valid()
```

#### Non-Deterministic Tests
```python
# Bad - relies on current time
def test_timestamp_creation(self):
    timestamp = create_timestamp()
    assert timestamp == datetime.now().isoformat()

# Good - controls time
def test_timestamp_creation(self, fixed_time):
    with patch('datetime.now', return_value=fixed_time):
        timestamp = create_timestamp()
        assert timestamp == fixed_time.isoformat()
```

## Troubleshooting Common Issues

### Flaky Tests
1. **Identify the cause**: timing, external dependencies, or state leakage
2. **Fix timing issues**: use proper async patterns, not `sleep()`
3. **Mock external dependencies**: don't rely on external services
4. **Ensure test isolation**: clean up state between tests

### Slow Tests
1. **Check fixture scopes**: use broader scopes for expensive setup
2. **Optimize test data**: use minimal data that still tests the scenario
3. **Profile test execution**: use performance monitoring utilities
4. **Consider mocking**: replace slow operations with mocks when appropriate

### Memory Issues
1. **Use memory optimization utilities**: `MemoryOptimizer.minimize_memory_footprint`
2. **Implement proper cleanup**: ensure fixtures clean up resources
3. **Monitor memory usage**: use memory tracking utilities
4. **Avoid memory leaks**: be careful with global state and circular references

## Review Checklist

Before submitting test code, ensure:

### Code Quality
- [ ] Tests follow AAA pattern
- [ ] Test names are descriptive and explain the scenario
- [ ] Tests are focused and test one thing
- [ ] Appropriate fixtures and utilities are used
- [ ] Error cases are tested
- [ ] Performance considerations are addressed

### Maintainability
- [ ] Tests are easy to understand and modify
- [ ] Shared utilities are used to avoid duplication
- [ ] Test data is managed consistently
- [ ] Documentation is clear and helpful
- [ ] Tests will be stable over time

### Integration
- [ ] Tests work with existing test suite
- [ ] Proper markers are applied
- [ ] CI/CD pipeline considerations are addressed
- [ ] No conflicts with existing tests
- [ ] Performance impact on test suite is minimal

## Getting Help

### Resources
- **Test Architecture**: See `test/docs/TEST_ARCHITECTURE.md`
- **Patterns Guide**: See `test/docs/PATTERNS_GUIDE.md`
- **Examples**: Look at existing tests for patterns and examples
- **Utilities**: Explore `test/utils/` for available helpers

### Common Questions
1. **"Which type of test should I write?"**
   - Unit tests for isolated component behavior
   - Integration tests for component interactions
   - E2E tests for complete workflows

2. **"How do I test async code?"**
   - Use `@pytest.mark.asyncio` and `async def test_*` functions
   - Use `AsyncMock` for mocking async dependencies
   - Consider timeout and performance implications

3. **"How do I test database operations?"**
   - Unit tests: Use database mocks
   - Integration tests: Use test containers with real databases
   - Always ensure proper cleanup and isolation

4. **"How do I handle flaky tests?"**
   - Identify root cause (timing, dependencies, state)
   - Use proper mocking and test isolation
   - Consider retry mechanisms for genuine intermittent issues

### Support
- Review existing test patterns for similar scenarios
- Ask questions in team discussions
- Reference this documentation for guidance
- Consult the test utilities for available helpers