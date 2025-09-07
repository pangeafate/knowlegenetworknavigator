"""Shared test fixtures and configuration for pytest."""

import asyncio
import os
import pytest
from typing import Any, AsyncGenerator, Dict, Generator, List
from unittest.mock import MagicMock

# Container management removed - using direct database connections
from test.utils.builders import (
    MessageBuilder,
    PersonBuilder,
    ChatBuilder,
    VectorBuilder,
    ThreadBuilder,
)
from test.utils.assertions import (
    assert_vector_similarity,
    assert_message_structure,
    assert_embedding_quality,
    assert_async_operation_success,
)
from test.utils.performance import (
    PerformanceProfiler,
    memory_usage_tracker,
    async_performance_tracker,
)
from test.utils.mocks import (
    create_mock_neo4j_driver,
    create_mock_qdrant_client,
    create_async_mock_neo4j_driver,
    create_async_mock_qdrant_client,
    DatabaseMockFactory,
)


# Data builders - scoped to function for isolation
@pytest.fixture
def message_builder():
    """Provide message builder for test data."""
    return MessageBuilder()


@pytest.fixture
def person_builder():
    """Provide person builder for test data."""
    return PersonBuilder()


@pytest.fixture
def chat_builder():
    """Provide chat builder for test data."""
    return ChatBuilder()


@pytest.fixture
def vector_builder():
    """Provide vector builder for test data."""
    return VectorBuilder()


@pytest.fixture
def thread_builder():
    """Provide thread builder for test data."""
    return ThreadBuilder()


# Mock database clients
@pytest.fixture
def mock_neo4j_driver():
    """Provide mock Neo4j driver for unit tests."""
    return create_mock_neo4j_driver()


@pytest.fixture
def mock_qdrant_client():
    """Provide mock Qdrant client for unit tests."""
    return create_mock_qdrant_client()


@pytest.fixture
async def async_mock_neo4j_driver():
    """Provide async mock Neo4j driver for unit tests."""
    return create_async_mock_neo4j_driver()


@pytest.fixture
async def async_mock_qdrant_client():
    """Provide async mock Qdrant client for unit tests."""
    return create_async_mock_qdrant_client()


@pytest.fixture
def database_mock_factory():
    """Provide database mock factory for creating various mock configurations."""
    return DatabaseMockFactory()


# Performance monitoring fixtures
@pytest.fixture
def performance_profiler():
    """Provide performance profiler for monitoring test performance."""
    return PerformanceProfiler()


@pytest.fixture
def memory_tracker():
    """Provide memory usage tracker for monitoring memory consumption."""
    return memory_usage_tracker


@pytest.fixture
def async_performance_tracker():
    """Provide async performance tracker for monitoring async operations."""
    return async_performance_tracker


# Test configuration hooks
def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers", "integration: mark test as integration test requiring containers"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )
    config.addinivalue_line(
        "markers", "performance: mark test as performance test"
    )
    config.addinivalue_line(
        "markers", "unit: mark test as unit test"
    )


def pytest_collection_modifyitems(config, items):
    """Modify test items based on markers and options."""
    # Skip integration tests if no containers available
    skip_integration = pytest.mark.skip(reason="Integration tests disabled - no containers")
    
    for item in items:
        if "integration" in item.keywords and not os.environ.get("USE_INTEGRATION_TESTS"):
            item.add_marker(skip_integration)


# Event loop configuration for async tests
@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# Vector Manager fixtures
@pytest.fixture
def vector_manager(mock_qdrant_client):
    """Provide VectorManager instance with mock Qdrant client."""
    from src.infrastructure.embeddings.storage.vector_manager import VectorManager
    
    # Ensure the mock client is in a connected state
    mock_qdrant_client.is_connected = True
    
    # Create VectorManager instance
    manager = VectorManager(mock_qdrant_client)
    
    yield manager
    
    # Cleanup after test
    if hasattr(manager, 'cleanup'):
        manager.cleanup()


@pytest.fixture
def test_timer():
    """Provide a simple test timer for performance testing."""
    import time
    
    class Timer:
        def __init__(self):
            self.elapsed = 0
            self.start_time = None
            
        def __enter__(self):
            self.start_time = time.perf_counter()
            return self
            
        def __exit__(self, exc_type, exc_val, exc_tb):
            self.elapsed = time.perf_counter() - self.start_time
    
    return Timer()


# Additional service mock fixtures
@pytest.fixture
def mock_embedding_service():
    """Provide mock embedding service for testing."""
    mock_service = MagicMock()
    mock_service.create_embeddings.return_value = [[0.1, 0.2, 0.3] for _ in range(10)]
    mock_service.is_ready = True
    return mock_service


@pytest.fixture
def mock_message_processor():
    """Provide mock message processor for testing."""
    mock_processor = MagicMock()
    mock_processor.process_message.return_value = {"processed": True}
    mock_processor.batch_process.return_value = [{"processed": True}] * 10
    return mock_processor


# Database connection fixtures
@pytest.fixture(scope="session")
def database_config():
    """Provide database configuration for tests."""
    return {
        'neo4j': {
            'uri': 'bolt://localhost:7687',
            'user': 'test_user',
            'password': 'test_password'
        },
        'qdrant': {
            'host': 'localhost',
            'port': 6333,
            'prefer_grpc': False
        }
    }


@pytest.fixture
def mock_neo4j_session():
    """Provide mock Neo4j session for database operations."""
    mock_session = MagicMock()
    mock_session.run.return_value = MagicMock()
    mock_session.close.return_value = None
    return mock_session


@pytest.fixture 
def mock_database_transaction():
    """Provide mock database transaction for testing."""
    mock_transaction = MagicMock()
    mock_transaction.run.return_value = MagicMock()
    mock_transaction.commit.return_value = None
    mock_transaction.rollback.return_value = None
    return mock_transaction


# Factory fixtures for test data
@pytest.fixture
def vector_data_factory():
    """Factory for creating test vector data."""
    def create_vectors(count: int = 10, dimension: int = 768):
        """Create test vectors with specified count and dimension."""
        import numpy as np
        return np.random.random((count, dimension)).tolist()
    
    return create_vectors


@pytest.fixture
def message_data_factory():
    """Factory for creating test message data."""
    def create_messages(count: int = 10):
        """Create test messages."""
        return [
            {
                'id': f'msg_{i}',
                'content': f'Test message {i}',
                'timestamp': f'2024-01-{i:02d}T10:00:00Z',
                'sender': f'user_{i % 3}'
            }
            for i in range(1, count + 1)
        ]
    
    return create_messages


# Batch data fixtures for vector operations
@pytest.fixture
def sample_message_batch():
    """Provide sample message batch for testing vector operations."""
    from src.infrastructure.databases.qdrant.vector_models import MessageVector
    from datetime import datetime
    import numpy as np
    
    batch = []
    for i in range(5):
        # Create realistic message vectors
        vector = MessageVector(
            message_id=f"msg_{i}",
            author=f"user_{i % 3}",
            content=f"Test message content {i}",
            timestamp=datetime.fromisoformat(f"2024-01-{i+1:02d}T10:00:00"),
            thread_id=f"thread_{i // 2}",
            vector_embedding=np.random.random(768).tolist()  # 768-dimensional embeddings
        )
        batch.append(vector)
    
    return batch


@pytest.fixture
def sample_person_batch():
    """Provide sample person batch for testing vector operations.""" 
    from src.infrastructure.databases.qdrant.vector_models import PersonVector
    import numpy as np
    
    batch = []
    for i in range(3):
        # Create realistic person vectors
        vector = PersonVector(
            person_id=f"person_{i}",
            name=f"Test User {i}",
            message_count=10 + i * 5,
            expertise_areas=[f"topic_{i}", f"area_{i}"],
            vector_embedding=np.random.random(768).tolist()  # 768-dimensional embeddings
        )
        batch.append(vector)
    
    return batch


@pytest.fixture
def sample_thread_batch():
    """Provide sample thread batch for testing vector operations."""
    from src.infrastructure.databases.qdrant.vector_models import ThreadVector
    import numpy as np
    
    batch = []
    for i in range(3):
        # Create realistic thread vectors  
        vector = ThreadVector(
            thread_id=f"thread_{i}",
            participants=[f"user_{i}", f"user_{i+1}"],
            message_count=5 + i * 2,
            topic_summary=f"Discussion topic {i}",
            vector_embedding=np.random.random(768).tolist()  # 768-dimensional embeddings
        )
        batch.append(vector)
    
    return batch


@pytest.fixture  
def sample_vectors():
    """Provide sample embedding vectors for testing."""
    import numpy as np
    return {
        'query_vector': np.random.random(768).tolist(),
        'message_vectors': [np.random.random(768).tolist() for _ in range(5)],
        'person_vectors': [np.random.random(768).tolist() for _ in range(3)]
    }


@pytest.fixture
def sample_message_vector():
    """Provide single message vector for testing."""
    from src.infrastructure.databases.qdrant.vector_models import MessageVector
    from datetime import datetime
    import numpy as np
    
    return MessageVector(
        message_id="test_msg_001",
        author="test_user",
        content="Test message content for single vector testing",
        timestamp=datetime.fromisoformat("2024-01-01T10:00:00"),
        thread_id="test_thread_01",
        vector_embedding=np.random.random(768).tolist()
    )


@pytest.fixture
def sample_message_vector_batch():
    """Provide batch of message vectors for testing (alias for sample_message_batch)."""
    # Reuse the existing sample_message_batch fixture
    from src.infrastructure.databases.qdrant.vector_models import MessageVector
    from datetime import datetime
    import numpy as np
    
    batch = []
    for i in range(10):  # Provide more vectors for batch testing
        vector = MessageVector(
            message_id=f"batch_msg_{i}",
            author=f"batch_user_{i % 4}",
            content=f"Batch message content {i}",
            timestamp=datetime.fromisoformat(f"2024-01-{(i % 28) + 1:02d}T{10 + i % 14}:00:00"),
            thread_id=f"batch_thread_{i // 3}",
            vector_embedding=np.random.random(768).tolist()
        )
        batch.append(vector)
    
    return batch


@pytest.fixture
def sample_person_vector():
    """Provide single person vector for testing."""
    from src.infrastructure.databases.qdrant.vector_models import PersonVector
    import numpy as np
    
    return PersonVector(
        person_id="test_person_001",
        name="Test User",
        message_count=25,
        expertise_areas=["Python", "Machine Learning", "Testing"],
        vector_embedding=np.random.random(768).tolist()
    )


@pytest.fixture
def sample_thread_vector():
    """Provide single thread vector for testing."""
    from src.infrastructure.databases.qdrant.vector_models import ThreadVector
    import numpy as np
    
    return ThreadVector(
        thread_id="test_thread_001",
        participants=["user1", "user2", "user3"],
        message_count=15,
        topic_summary="Discussion about testing methodologies",
        vector_embedding=np.random.random(768).tolist()
    )


@pytest.fixture
def mock_search_results():
    """Provide mock search results for testing search operations."""
    from unittest.mock import Mock
    
    results = []
    for i in range(3):
        result = Mock()
        result.id = f"result_{i}"
        result.score = 0.8 - (i * 0.1)  # Descending scores
        result.metadata = {
            "type": "test_result",
            "index": i,
            "relevance": "high" if i == 0 else "medium" if i == 1 else "low"
        }
        results.append(result)
    
    return results


# Cleanup fixtures
@pytest.fixture(autouse=True)
def cleanup_after_test():
    """Automatic cleanup after each test."""
    yield
    # Perform any necessary cleanup
    pass