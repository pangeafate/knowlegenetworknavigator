# Test Patterns Guide

## Overview

This guide provides detailed examples and best practices for common testing patterns used in the Knowledge Network Navigator project. Each pattern is accompanied by real-world examples and usage guidelines.

## Table of Contents

1. [Unit Test Patterns](#unit-test-patterns)
2. [Integration Test Patterns](#integration-test-patterns)
3. [Mock Object Patterns](#mock-object-patterns)
4. [Async Testing Patterns](#async-testing-patterns)
5. [Error Testing Patterns](#error-testing-patterns)
6. [Performance Testing Patterns](#performance-testing-patterns)
7. [Data-Driven Testing Patterns](#data-driven-testing-patterns)
8. [Test Organization Patterns](#test-organization-patterns)

## Unit Test Patterns

### Basic AAA Pattern

The fundamental structure for all unit tests:

```python
class TestVectorManager:
    """Unit tests for VectorManager class."""
    
    @standard_unit_test_structure
    def test_store_embeddings_with_valid_data_returns_success(self, mock_qdrant_client):
        """Test storing embeddings with valid data returns success result."""
        # Arrange
        embeddings = [
            {"id": "emb_1", "vector": [0.1] * 384, "metadata": {"type": "message"}},
            {"id": "emb_2", "vector": [0.2] * 384, "metadata": {"type": "message"}}
        ]
        vector_manager = VectorManager(mock_qdrant_client)
        expected_result = StorageResult(success=True, stored_count=2)
        mock_qdrant_client.upsert.return_value = {"status": "completed"}
        
        # Act
        result = vector_manager.store_embeddings(embeddings)
        
        # Assert
        assert result.success is True
        assert result.stored_count == len(embeddings)
        mock_qdrant_client.upsert.assert_called_once_with(
            collection_name="messages",
            points=embeddings
        )
```

### Builder Pattern for Test Data

Use builders to create consistent, customizable test data:

```python
def test_message_processing_with_various_message_types(self):
    """Test processing different types of messages."""
    # Text message
    text_message = (MessageBuilder()
        .with_content("Hello world")
        .with_message_type("text")
        .build())
    
    # Image message  
    image_message = (MessageBuilder()
        .with_content("Check out this image!")
        .with_attachment("image", "https://example.com/image.jpg")
        .build())
    
    # Reply message
    reply_message = (MessageBuilder()
        .with_content("Great point!")
        .with_reply_to("original_msg_123")
        .build())
    
    messages = [text_message, image_message, reply_message]
    processor = MessageProcessor()
    
    results = processor.process_batch(messages)
    
    assert len(results) == 3
    assert all(result.success for result in results)
```

### State Verification Pattern

Verify object state changes correctly:

```python
def test_manager_initialization_sets_correct_state(self, mock_qdrant_client):
    """Test that manager initialization sets up correct internal state."""
    # Arrange
    mock_qdrant_client.is_connected = True
    
    # Act
    manager = VectorManager(mock_qdrant_client)
    
    # Assert - Verify internal state
    assert manager.client == mock_qdrant_client
    assert manager.is_ready is True
    assert manager._batch_size == 100  # Default batch size
    assert manager._message_collection == "messages"
    assert manager._person_collection == "persons"
    assert manager._thread_collection == "threads"
```

### Parameterized Testing Pattern

Test multiple scenarios with different inputs:

```python
@pytest.mark.parametrize("input_data,expected_result", [
    # Valid cases
    ({"id": "valid_1", "content": "Hello"}, True),
    ({"id": "valid_2", "content": "World", "author": "User"}, True),
    
    # Invalid cases - missing required fields
    ({"content": "Missing ID"}, False),
    ({"id": "no_content"}, False),
    ({}, False),
    
    # Invalid cases - wrong types
    ({"id": 123, "content": "Non-string ID"}, False),
    ({"id": "valid", "content": None}, False),
])
def test_message_validation_with_various_inputs(self, input_data, expected_result):
    """Test message validation with various input scenarios."""
    validator = MessageValidator()
    
    result = validator.is_valid(input_data)
    
    assert result == expected_result
```

## Integration Test Patterns

### Container-Based Integration Pattern

Test with real database instances:

```python
@pytest.mark.integration
class TestMessageProcessingIntegration:
    """Integration tests for complete message processing workflow."""
    
    def test_end_to_end_message_storage_and_retrieval(self, container_manager):
        """Test storing messages and retrieving them through complete stack."""
        # Arrange
        neo4j_client = container_manager.get_neo4j_client()
        qdrant_client = container_manager.get_qdrant_client()
        
        processor = MessageProcessor(neo4j_client, qdrant_client)
        test_messages = create_batch_messages(count=5)
        
        # Act - Store messages
        storage_result = processor.store_messages(test_messages)
        
        # Act - Retrieve messages
        retrieval_result = processor.get_messages_by_chat_id(test_messages[0]["chat_id"])
        
        # Assert
        assert storage_result.success is True
        assert storage_result.stored_count == 5
        assert len(retrieval_result) == 5
        
        # Verify message integrity
        for original, retrieved in zip(test_messages, retrieval_result):
            assert retrieved["id"] == original["id"]
            assert retrieved["content"] == original["content"]
```

### Multi-Component Integration Pattern

Test interactions between multiple components:

```python
@pytest.mark.integration
def test_embedding_pipeline_integration(self, container_manager):
    """Test complete embedding generation and storage pipeline."""
    # Arrange - Set up all components
    neo4j_client = container_manager.get_neo4j_client()
    qdrant_client = container_manager.get_qdrant_client()
    
    message_embedder = MessageEmbedder()
    vector_manager = VectorManager(qdrant_client)
    profile_builder = ProfileBuilder(neo4j_client)
    
    test_messages = create_conversation_thread(
        participant_count=3,
        message_count=10
    )["messages"]
    
    # Act - Execute complete pipeline
    # 1. Generate embeddings
    embeddings = message_embedder.generate_batch_embeddings(test_messages)
    
    # 2. Store vectors
    storage_result = vector_manager.store_message_embeddings(embeddings)
    
    # 3. Build profiles
    profile_result = profile_builder.update_profiles_from_messages(test_messages)
    
    # Assert - Verify end-to-end results
    assert len(embeddings) == len(test_messages)
    assert storage_result.success is True
    assert profile_result.profiles_updated > 0
    
    # Verify data consistency across systems
    for message, embedding in zip(test_messages, embeddings):
        # Check vector storage
        stored_vectors = vector_manager.search_similar_messages(
            embedding["vector"], limit=1
        )
        assert len(stored_vectors) >= 1
        assert stored_vectors[0]["id"] == embedding["id"]
        
        # Check profile updates
        author_profile = profile_builder.get_person_profile(message["author"])
        assert author_profile.message_count > 0
```

## Mock Object Patterns

### Database Mock Pattern

Create realistic database mocks:

```python
@pytest.fixture
def configured_neo4j_mock():
    """Create fully configured Neo4j mock with realistic behavior."""
    mock_driver = Mock(spec=neo4j.GraphDatabase.driver)
    mock_session = Mock()
    mock_result = Mock()
    
    # Configure mock chain
    mock_driver.session.return_value.__enter__.return_value = mock_session
    mock_session.run.return_value = mock_result
    
    # Configure realistic return values
    mock_result.single.return_value = {"n": {"id": "test_node", "name": "Test"}}
    mock_result.data.return_value = [
        {"person": {"id": "p1", "name": "User 1"}},
        {"person": {"id": "p2", "name": "User 2"}}
    ]
    
    # Add verification helpers
    mock_driver.executed_queries = []
    
    def track_query(query, **parameters):
        mock_driver.executed_queries.append({"query": query, "parameters": parameters})
        return mock_result
    
    mock_session.run.side_effect = track_query
    
    return mock_driver

def test_person_creation_with_database_mock(configured_neo4j_mock):
    """Test person creation using configured database mock."""
    person_service = PersonService(configured_neo4j_mock)
    person_data = create_person(name="Test User", username="@testuser")
    
    result = person_service.create_person(person_data)
    
    assert result.success is True
    # Verify query was executed
    assert len(configured_neo4j_mock.executed_queries) == 1
    executed_query = configured_neo4j_mock.executed_queries[0]
    assert "CREATE" in executed_query["query"]
    assert executed_query["parameters"]["name"] == "Test User"
```

### Service Mock Pattern

Mock external services with configurable behavior:

```python
class MockEmbeddingService:
    """Configurable mock for embedding service."""
    
    def __init__(self):
        self.call_count = 0
        self.embedding_dimension = 384
        self.failure_rate = 0.0
        self.response_delay = 0.0
        
    def generate_embedding(self, text: str) -> List[float]:
        """Generate mock embedding with configurable behavior."""
        import random
        import time
        
        self.call_count += 1
        
        # Simulate delay if configured
        if self.response_delay > 0:
            time.sleep(self.response_delay)
        
        # Simulate failures if configured
        if random.random() < self.failure_rate:
            raise ConnectionError("Mock embedding service failure")
        
        # Generate deterministic but varied embeddings based on text
        seed = hash(text) % 1000
        random.seed(seed)
        embedding = [random.uniform(-1, 1) for _ in range(self.embedding_dimension)]
        
        # Normalize to unit vector
        magnitude = sum(x * x for x in embedding) ** 0.5
        return [x / magnitude for x in embedding]

@pytest.fixture
def mock_embedding_service():
    """Provide configured embedding service mock."""
    return MockEmbeddingService()

def test_batch_processing_with_service_failures(mock_embedding_service):
    """Test batch processing handles service failures gracefully."""
    # Configure mock to fail 30% of the time
    mock_embedding_service.failure_rate = 0.3
    
    processor = EmbeddingProcessor(mock_embedding_service)
    messages = create_batch_messages(count=10)
    
    result = processor.process_batch_with_retry(messages)
    
    # Should succeed despite some failures due to retry logic
    assert result.success is True
    assert result.processed_count >= 7  # At least 70% should succeed
    assert mock_embedding_service.call_count >= 10  # Should retry failures
```

## Async Testing Patterns

### Basic Async Test Pattern

Test asynchronous operations:

```python
@pytest.mark.asyncio
class TestAsyncMessageProcessor:
    """Async tests for message processor."""
    
    async def test_async_message_processing(self, async_mock_qdrant_client):
        """Test asynchronous message processing."""
        # Arrange
        processor = AsyncMessageProcessor(async_mock_qdrant_client)
        messages = create_batch_messages(count=5)
        
        # Configure async mock
        async_mock_qdrant_client.upsert.return_value = {"status": "completed"}
        
        # Act
        result = await processor.process_messages_async(messages)
        
        # Assert
        assert result.success is True
        assert result.processed_count == 5
        async_mock_qdrant_client.upsert.assert_called_once()
```

### Concurrent Operation Testing Pattern

Test operations under concurrent load:

```python
@pytest.mark.asyncio
async def test_concurrent_message_processing(self, async_mock_database):
    """Test message processing under concurrent load."""
    processor = AsyncMessageProcessor(async_mock_database)
    
    # Create concurrent operations
    async def process_batch(batch_id):
        messages = create_batch_messages(count=5, base_chat_id=f"chat_{batch_id}")
        return await processor.process_messages_async(messages)
    
    # Act - Run 10 concurrent batches
    tasks = [process_batch(i) for i in range(10)]
    results = await asyncio.gather(*tasks)
    
    # Assert
    assert len(results) == 10
    assert all(result.success for result in results)
    total_processed = sum(result.processed_count for result in results)
    assert total_processed == 50  # 10 batches * 5 messages each
```

### Timeout Testing Pattern

Test async operations respect timeouts:

```python
@pytest.mark.asyncio
async def test_async_operation_respects_timeout():
    """Test that async operation fails appropriately on timeout."""
    slow_processor = SlowAsyncProcessor(delay_seconds=10)
    
    with pytest.raises(asyncio.TimeoutError):
        await asyncio.wait_for(
            slow_processor.slow_operation(),
            timeout=1.0
        )
```

## Error Testing Patterns

### Exception Testing Pattern

Test that appropriate exceptions are raised:

```python
class TestErrorHandling:
    """Test error handling scenarios."""
    
    @pytest.mark.parametrize("invalid_input,expected_exception,error_message", [
        (None, ValueError, "Input cannot be None"),
        ("", ValidationError, "Empty input not allowed"),
        ({"invalid": "format"}, ValidationError, "Required field missing"),
        (123, TypeError, "Expected dict, got int")
    ])
    def test_validation_errors_with_invalid_inputs(
        self, 
        invalid_input, 
        expected_exception, 
        error_message
    ):
        """Test validation raises appropriate errors for invalid inputs."""
        validator = MessageValidator()
        
        with pytest.raises(expected_exception, match=error_message):
            validator.validate(invalid_input)
```

### Error Recovery Pattern

Test that systems recover gracefully from errors:

```python
def test_database_connection_recovery(self, mock_database_with_failures):
    """Test service recovers from database connection failures."""
    # Configure mock to fail first 2 attempts, then succeed
    mock_database_with_failures.connect.side_effect = [
        ConnectionError("Connection failed"),
        ConnectionError("Connection failed"),
        Mock()  # Success on third attempt
    ]
    
    service = DatabaseService(mock_database_with_failures)
    service.max_retries = 3
    service.retry_delay = 0.1  # Fast retries for testing
    
    # Should succeed despite initial failures
    result = service.execute_with_retry("SELECT 1")
    
    assert result is not None
    assert mock_database_with_failures.connect.call_count == 3
```

### Network Error Simulation Pattern

Simulate and test network error scenarios:

```python
def test_network_error_resilience(self, network_error_simulator):
    """Test service handles various network errors correctly."""
    api_client = ExternalAPIClient(base_url="http://test-api.com")
    
    # Configure different failure scenarios
    test_scenarios = [
        (0.2, "Low failure rate should succeed with retries"),
        (0.8, "High failure rate should eventually fail"),
    ]
    
    for failure_rate, description in test_scenarios:
        network_error_simulator.set_failure_rate(failure_rate)
        network_error_simulator.decorate_mock(api_client, "make_request")
        
        if failure_rate < 0.5:
            # Should succeed with low failure rate
            result = api_client.get_data_with_retry()
            assert result is not None, description
        else:
            # Should fail with high failure rate
            with pytest.raises((ConnectionError, TimeoutError)), description:
                api_client.get_data_with_retry()
```

## Performance Testing Patterns

### Execution Time Testing Pattern

Test that operations complete within expected time bounds:

```python
def test_vector_search_performance(self, test_timer, large_vector_collection):
    """Test that vector search completes within performance bounds."""
    search_service = VectorSearchService(large_vector_collection)
    query_vector = create_test_vector()
    
    with test_timer:
        results = search_service.search_similar(query_vector, limit=10)
    
    # Assert results and performance
    assert len(results) == 10
    assert_performance_within_bounds(
        test_timer.elapsed,
        max_time=2.0,
        operation_name="vector_search_with_10k_vectors"
    )
```

### Memory Usage Testing Pattern

Test memory consumption during operations:

```python
@MemoryOptimizer.minimize_memory_footprint
def test_large_batch_processing_memory_usage(self):
    """Test that large batch processing doesn't exceed memory limits."""
    processor = BatchProcessor()
    large_dataset = create_large_message_batch(size=50000)
    
    with MemoryOptimizer.memory_limit(limit_mb=1000):
        result = processor.process_batch(large_dataset)
    
    assert result.success is True
    assert result.processed_count == 50000
```

### Throughput Testing Pattern

Test system throughput under load:

```python
@pytest.mark.asyncio
async def test_message_processing_throughput():
    """Test message processing throughput meets requirements."""
    processor = AsyncMessageProcessor()
    
    # Create load test
    load_tester = LoadTestProfiler(duration_seconds=30)
    
    async def process_single_message():
        message = create_message()
        return await processor.process_message(message)
    
    results = await load_tester.run_load_test(
        operation=process_single_message,
        operations_per_second=100
    )
    
    # Assert throughput requirements
    assert results["operations_per_second"] >= 95  # Allow 5% tolerance
    assert results["error_rate"] < 0.01  # Less than 1% errors
    assert results["average_response_time"] < 0.1  # Less than 100ms average
```

## Data-Driven Testing Patterns

### CSV/JSON Data-Driven Testing

Test with external data sources:

```python
@pytest.fixture
def message_test_data():
    """Load message test data from JSON file."""
    import json
    with open("test/fixtures/message_test_cases.json") as f:
        return json.load(f)

@pytest.mark.parametrize("test_case", message_test_data(), indirect=True)
def test_message_processing_with_data_file(test_case):
    """Test message processing with cases from data file."""
    processor = MessageProcessor()
    
    # Test case structure: {"input": {...}, "expected": {...}, "description": "..."}
    result = processor.process_message(test_case["input"])
    
    assert result == test_case["expected"], test_case["description"]
```

### Property-Based Testing Pattern

Test with generated data that follows certain properties:

```python
from hypothesis import given, strategies as st

class TestMessageProperties:
    """Property-based tests for message processing."""
    
    @given(
        content=st.text(min_size=1, max_size=1000),
        author=st.text(min_size=1, max_size=100),
        chat_id=st.uuids()
    )
    def test_message_processing_properties(self, content, author, chat_id):
        """Test message processing properties hold for generated data."""
        message = {
            "id": str(uuid.uuid4()),
            "content": content,
            "author": author,
            "chat_id": str(chat_id),
            "timestamp": datetime.now().isoformat()
        }
        
        processor = MessageProcessor()
        result = processor.process_message(message)
        
        # Properties that should always hold
        assert result.input_message_id == message["id"]
        assert len(result.generated_embedding) == 384
        assert result.processing_time > 0
        assert result.success is True
```

## Test Organization Patterns

### Test Class Hierarchy Pattern

Organize tests with clear inheritance and shared setup:

```python
class BaseVectorManagerTest:
    """Base class for VectorManager tests with shared setup."""
    
    @pytest.fixture(autouse=True)
    def setup_vector_manager(self, mock_qdrant_client):
        """Set up VectorManager for all tests in this class."""
        self.vector_manager = VectorManager(mock_qdrant_client)
        self.mock_client = mock_qdrant_client
        
    def assert_storage_success(self, result, expected_count):
        """Common assertion for storage operations."""
        assert result.success is True
        assert result.stored_count == expected_count

class TestVectorManagerInitialization(BaseVectorManagerTest):
    """Test VectorManager initialization."""
    
    def test_init_with_valid_client(self):
        """Test initialization with valid client."""
        assert self.vector_manager.client == self.mock_client
        assert self.vector_manager.is_ready

class TestVectorManagerStorage(BaseVectorManagerTest):
    """Test VectorManager storage operations."""
    
    def test_store_single_embedding(self):
        """Test storing a single embedding."""
        embedding = create_test_embedding()
        
        result = self.vector_manager.store_embeddings([embedding])
        
        self.assert_storage_success(result, expected_count=1)
```

### Feature-Based Test Organization

Organize tests by feature rather than by class:

```python
# test/features/test_message_embedding_feature.py
class TestMessageEmbeddingFeature:
    """Tests for the complete message embedding feature."""
    
    @pytest.fixture
    def embedding_pipeline(self, mock_embedding_service, mock_vector_store):
        """Set up complete embedding pipeline."""
        return EmbeddingPipeline(mock_embedding_service, mock_vector_store)
    
    def test_single_message_embedding_workflow(self, embedding_pipeline):
        """Test embedding workflow for single message."""
        # Test covers: validation -> embedding generation -> storage -> indexing
        
    def test_batch_message_embedding_workflow(self, embedding_pipeline):
        """Test embedding workflow for message batch."""
        # Test covers: batch processing -> error handling -> progress reporting
    
    def test_embedding_feature_error_scenarios(self, embedding_pipeline):
        """Test embedding feature handles errors correctly."""
        # Test covers: service failures -> data corruption -> recovery
```

### Marker-Based Test Organization

Use pytest markers to organize and run specific test categories:

```python
@pytest.mark.unit
@pytest.mark.fast
class TestVectorOperations:
    """Fast unit tests for vector operations."""
    
    @pytest.mark.smoke
    def test_basic_vector_creation(self):
        """Smoke test for basic vector creation."""
        vector = create_test_vector()
        assert len(vector) == 384
        
    @pytest.mark.regression
    def test_vector_normalization_regression(self):
        """Regression test for vector normalization bug."""
        # Test for previously fixed bug
        
@pytest.mark.integration
@pytest.mark.slow  
@pytest.mark.database
class TestDatabaseIntegration:
    """Slow integration tests requiring database."""
    
    def test_full_database_workflow(self, container_manager):
        """Test complete database workflow."""
        # Full integration test
```

Run specific test categories:
```bash
# Run only fast tests
pytest -m "fast"

# Run smoke tests
pytest -m "smoke"

# Run everything except slow tests
pytest -m "not slow"

# Run integration tests with database
pytest -m "integration and database"
```

## Advanced Patterns

### Context Manager Testing Pattern

Test context managers and resource management:

```python
def test_database_connection_context_manager():
    """Test database connection context manager handles resources correctly."""
    mock_connection = Mock()
    connection_manager = DatabaseConnectionManager(mock_connection)
    
    # Test successful context
    with connection_manager.get_connection() as conn:
        assert conn == mock_connection
        assert conn.begin_transaction.called
        
        # Perform operations
        conn.execute("SELECT 1")
    
    # Verify cleanup
    assert mock_connection.commit.called
    assert mock_connection.close.called
    
    # Test exception handling
    with pytest.raises(DatabaseError):
        with connection_manager.get_connection() as conn:
            conn.execute("INVALID SQL")
            raise DatabaseError("SQL Error")
    
    # Verify rollback on exception
    assert mock_connection.rollback.called
```

### Generator/Iterator Testing Pattern

Test generators and iterators:

```python
def test_message_batch_generator():
    """Test message batch generator yields correct batches."""
    messages = create_batch_messages(count=25)
    generator = MessageBatchGenerator(messages, batch_size=10)
    
    batches = list(generator)
    
    # Verify batch structure
    assert len(batches) == 3  # 25 messages in batches of 10 = 3 batches
    assert len(batches[0]) == 10
    assert len(batches[1]) == 10
    assert len(batches[2]) == 5  # Remainder
    
    # Verify all messages are included
    all_yielded_messages = []
    for batch in batches:
        all_yielded_messages.extend(batch)
    
    assert len(all_yielded_messages) == 25
    assert set(msg["id"] for msg in all_yielded_messages) == set(msg["id"] for msg in messages)
```

### State Machine Testing Pattern

Test complex state machines:

```python
def test_message_processing_state_machine():
    """Test message processing state machine transitions."""
    processor = MessageProcessor()
    message = create_message()
    
    # Initial state
    assert processor.get_state() == ProcessingState.IDLE
    
    # Start processing
    processor.start_processing(message)
    assert processor.get_state() == ProcessingState.VALIDATING
    
    # Validation complete
    processor.validation_complete(success=True)
    assert processor.get_state() == ProcessingState.GENERATING_EMBEDDING
    
    # Embedding complete
    embedding = create_test_embedding()
    processor.embedding_complete(embedding)
    assert processor.get_state() == ProcessingState.STORING
    
    # Storage complete
    processor.storage_complete(success=True)
    assert processor.get_state() == ProcessingState.COMPLETE
    
    # Test error transitions
    processor.reset()
    processor.start_processing(message)
    processor.validation_complete(success=False)
    assert processor.get_state() == ProcessingState.ERROR
```

## Pattern Selection Guide

### When to Use Each Pattern

**Unit Test Patterns**
- Use AAA pattern for all unit tests
- Use Builder pattern for complex test data
- Use Parameterized testing for multiple input scenarios

**Integration Test Patterns**
- Use Container-based pattern for database integration
- Use Multi-component pattern for service interactions
- Use Feature-based organization for end-to-end workflows

**Mock Patterns**
- Use Database mock pattern for data layer testing
- Use Service mock pattern for external API testing
- Use Configurable mocks for complex behavior simulation

**Performance Patterns**
- Use Execution time pattern for critical operations
- Use Memory usage pattern for large data processing
- Use Throughput pattern for load testing

**Error Patterns**
- Use Exception testing for input validation
- Use Error recovery pattern for resilience testing
- Use Network simulation for failure scenarios

## Best Practices Summary

1. **Always follow AAA pattern** - Clear test structure
2. **Use descriptive test names** - Explain scenario and expected outcome
3. **One assertion concept per test** - Keep tests focused
4. **Use builders for test data** - Consistent and maintainable
5. **Mock external dependencies** - Reliable and fast tests
6. **Test error scenarios** - Build robust systems
7. **Monitor performance** - Prevent regressions
8. **Organize tests logically** - Easy to find and maintain
9. **Use appropriate markers** - Enable selective test execution
10. **Document complex patterns** - Help future maintainers

This patterns guide should be your reference for implementing consistent, maintainable, and effective tests throughout the project.