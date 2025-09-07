# Embedding Pipeline Integration Tests

## Overview

The embedding pipeline integration tests have been split from a single monolithic file (667 lines) into focused, maintainable modules to comply with the GL-RDD 150-line limit established in Sprint SP_TDD_002.

## Test Modules

### Core Test Files

1. **`test_embedding_pipeline_fixtures.py`** (144 lines)
   - Shared fixtures and setup code
   - Session-scoped fixtures for components
   - Common test data and schemas

2. **`test_embedding_pipeline_components.py`** (166 lines)
   - Component initialization tests
   - Basic functionality validation
   - Error handling for edge cases

3. **`test_embedding_pipeline_processing.py`** (153 lines)
   - Message embedding generation
   - Person profile building
   - Batch processing efficiency

4. **`test_embedding_pipeline_storage.py`** (136 lines)
   - Vector storage and retrieval
   - Batch operations testing
   - Basic search functionality

5. **`test_embedding_pipeline_semantic_search.py`** (112 lines)
   - Semantic search quality validation
   - Similar/dissimilar content testing
   - Search result relevance

6. **`test_embedding_pipeline_e2e.py`** (168 lines)
   - Complete end-to-end pipeline testing
   - Full integration validation
   - Performance benchmarking

7. **`test_embedding_pipeline_performance.py`** (166 lines)
   - Memory usage analysis
   - Performance scaling tests
   - Concurrent processing safety

## Test Organization

Each module focuses on a specific aspect of the embedding pipeline:

- **Fixtures**: Shared setup and teardown
- **Components**: Individual component testing
- **Processing**: Data transformation logic
- **Storage**: Vector database operations
- **Semantic Search**: Search quality validation
- **E2E**: Full pipeline integration
- **Performance**: Resource usage and scaling

## Running Tests

### Individual Modules
```bash
# Run specific test module
pytest test/integration/embeddings/test_embedding_pipeline_components.py -v

# Run with specific markers or patterns
pytest test/integration/embeddings/ -k "test_message_embedding" -v
```

### All Pipeline Tests
```bash
# Run all embedding pipeline tests
pytest test/integration/embeddings/ -v

# Run with coverage
pytest test/integration/embeddings/ --cov=src.infrastructure.embeddings --cov-report=html
```

## Benefits of Split Architecture

1. **Maintainability**: Each file focuses on specific functionality
2. **Parallel Execution**: Tests can run in parallel more effectively
3. **Debugging**: Easier to isolate and debug specific test failures
4. **Code Review**: Smaller, focused files are easier to review
5. **GL-RDD Compliance**: All files under 150-line limit

## Test Dependencies

All test modules share fixtures from `test_embedding_pipeline_fixtures.py`. The dependency chain:

```
test_embedding_pipeline_fixtures.py (base fixtures)
├── test_embedding_pipeline_components.py
├── test_embedding_pipeline_processing.py
├── test_embedding_pipeline_storage.py
├── test_embedding_pipeline_semantic_search.py
├── test_embedding_pipeline_e2e.py
└── test_embedding_pipeline_performance.py
```

This ensures consistent test setup while maintaining modularity and independence.