"""Custom assertion utilities for testing."""

import math
from typing import Any, Dict, List, Optional, Union
import asyncio
import time


def assert_vector_similarity(
    vector1: List[float], 
    vector2: List[float], 
    min_similarity: float = 0.8,
    similarity_metric: str = "cosine"
) -> None:
    """Assert that two vectors have sufficient similarity.
    
    Args:
        vector1: First vector
        vector2: Second vector  
        min_similarity: Minimum required similarity (0.0 to 1.0)
        similarity_metric: Similarity metric to use ("cosine", "euclidean", "dot")
        
    Raises:
        AssertionError: If vectors don't meet similarity threshold
    """
    if len(vector1) != len(vector2):
        raise AssertionError(
            f"Vector dimensions don't match: {len(vector1)} vs {len(vector2)}"
        )
    
    if similarity_metric == "cosine":
        similarity = _cosine_similarity(vector1, vector2)
    elif similarity_metric == "euclidean":
        similarity = _euclidean_similarity(vector1, vector2)
    elif similarity_metric == "dot":
        similarity = _dot_product_similarity(vector1, vector2)
    else:
        raise ValueError(f"Unsupported similarity metric: {similarity_metric}")
    
    if similarity < min_similarity:
        raise AssertionError(
            f"Vector similarity {similarity:.4f} is below threshold {min_similarity}"
        )


def _cosine_similarity(v1: List[float], v2: List[float]) -> float:
    """Calculate cosine similarity between two vectors."""
    dot_product = sum(a * b for a, b in zip(v1, v2))
    magnitude1 = math.sqrt(sum(a * a for a in v1))
    magnitude2 = math.sqrt(sum(b * b for b in v2))
    
    if magnitude1 == 0 or magnitude2 == 0:
        return 0.0
        
    return dot_product / (magnitude1 * magnitude2)


def _euclidean_similarity(v1: List[float], v2: List[float]) -> float:
    """Calculate normalized euclidean similarity (higher = more similar)."""
    distance = math.sqrt(sum((a - b) ** 2 for a, b in zip(v1, v2)))
    # Convert distance to similarity (0 = identical, normalize to 0-1 range)
    max_distance = math.sqrt(len(v1) * 4)  # Assume normalized vectors
    return 1.0 - (distance / max_distance)


def _dot_product_similarity(v1: List[float], v2: List[float]) -> float:
    """Calculate dot product similarity (normalized)."""
    dot_product = sum(a * b for a, b in zip(v1, v2))
    # Normalize to 0-1 range assuming unit vectors
    return (dot_product + 1) / 2


def assert_message_structure(message: Dict[str, Any], required_fields: List[str] = None) -> None:
    """Assert that message has required structure and fields.
    
    Args:
        message: Message dictionary to validate
        required_fields: List of required field names
        
    Raises:
        AssertionError: If message structure is invalid
    """
    if not isinstance(message, dict):
        raise AssertionError(f"Message must be dict, got {type(message)}")
    
    default_required = ["id", "content", "author", "timestamp", "chat_id"]
    required_fields = required_fields or default_required
    
    missing_fields = [field for field in required_fields if field not in message]
    if missing_fields:
        raise AssertionError(f"Missing required fields: {missing_fields}")
    
    # Validate field types
    if "id" in message and not isinstance(message["id"], str):
        raise AssertionError(f"Message ID must be string, got {type(message['id'])}")
        
    if "content" in message and not isinstance(message["content"], str):
        raise AssertionError(f"Message content must be string, got {type(message['content'])}")
        
    if "author" in message and not isinstance(message["author"], str):
        raise AssertionError(f"Message author must be string, got {type(message['author'])}")
        
    if "timestamp" in message and not isinstance(message["timestamp"], str):
        raise AssertionError(f"Message timestamp must be string, got {type(message['timestamp'])}")


def assert_embedding_quality(
    embedding: List[float], 
    expected_dimensions: int = 384,
    min_magnitude: float = 0.1,
    max_magnitude: float = 2.0
) -> None:
    """Assert that embedding meets quality standards.
    
    Args:
        embedding: The embedding vector to validate
        expected_dimensions: Expected number of dimensions
        min_magnitude: Minimum acceptable magnitude
        max_magnitude: Maximum acceptable magnitude
        
    Raises:
        AssertionError: If embedding doesn't meet quality standards
    """
    if not isinstance(embedding, list):
        raise AssertionError(f"Embedding must be list, got {type(embedding)}")
    
    if len(embedding) != expected_dimensions:
        raise AssertionError(
            f"Expected {expected_dimensions} dimensions, got {len(embedding)}"
        )
    
    # Check all values are numbers
    for i, val in enumerate(embedding):
        if not isinstance(val, (int, float)):
            raise AssertionError(f"Embedding value at index {i} must be number, got {type(val)}")
        if math.isnan(val) or math.isinf(val):
            raise AssertionError(f"Embedding contains invalid value at index {i}: {val}")
    
    # Calculate magnitude
    magnitude = math.sqrt(sum(x * x for x in embedding))
    
    if magnitude < min_magnitude:
        raise AssertionError(f"Embedding magnitude {magnitude:.4f} is too small (< {min_magnitude})")
        
    if magnitude > max_magnitude:
        raise AssertionError(f"Embedding magnitude {magnitude:.4f} is too large (> {max_magnitude})")


def assert_search_results_quality(
    results: List[Dict[str, Any]],
    query: str = None,
    min_score: float = 0.5,
    max_results: int = None
) -> None:
    """Assert that search results meet quality standards.
    
    Args:
        results: List of search result dictionaries
        query: Original search query for context
        min_score: Minimum acceptable similarity score
        max_results: Maximum expected number of results
        
    Raises:
        AssertionError: If search results don't meet quality standards
    """
    if not isinstance(results, list):
        raise AssertionError(f"Results must be list, got {type(results)}")
    
    if max_results is not None and len(results) > max_results:
        raise AssertionError(f"Too many results: {len(results)} > {max_results}")
    
    for i, result in enumerate(results):
        if not isinstance(result, dict):
            raise AssertionError(f"Result {i} must be dict, got {type(result)}")
        
        required_fields = ["id", "score"]
        missing_fields = [field for field in required_fields if field not in result]
        if missing_fields:
            raise AssertionError(f"Result {i} missing fields: {missing_fields}")
        
        score = result["score"]
        if not isinstance(score, (int, float)):
            raise AssertionError(f"Result {i} score must be number, got {type(score)}")
        
        if score < min_score:
            raise AssertionError(
                f"Result {i} score {score:.4f} below threshold {min_score}"
            )
    
    # Check results are sorted by score (descending)
    scores = [result["score"] for result in results]
    if scores != sorted(scores, reverse=True):
        raise AssertionError("Search results are not sorted by score (descending)")


async def assert_async_operation_success(
    operation,
    timeout: float = 5.0,
    expected_exception: type = None
) -> Any:
    """Assert that async operation completes successfully within timeout.
    
    Args:
        operation: Async operation (coroutine or awaitable)
        timeout: Maximum time to wait for completion
        expected_exception: Exception type that should be raised (if any)
        
    Returns:
        Result of the operation
        
    Raises:
        AssertionError: If operation fails or times out
        expected_exception: If operation raises unexpected exception
    """
    start_time = time.time()
    
    try:
        if expected_exception:
            with_timeout = asyncio.wait_for(operation, timeout=timeout)
            try:
                result = await with_timeout
                raise AssertionError(f"Expected {expected_exception.__name__} but operation succeeded")
            except expected_exception:
                # This is expected
                return None
        else:
            result = await asyncio.wait_for(operation, timeout=timeout)
            return result
            
    except asyncio.TimeoutError:
        elapsed = time.time() - start_time
        raise AssertionError(f"Async operation timed out after {elapsed:.2f}s (limit: {timeout}s)")
    except Exception as e:
        if expected_exception and isinstance(e, expected_exception):
            return None  # Expected exception
        raise AssertionError(f"Async operation failed: {e}")


def assert_batch_operation_consistency(
    input_data: List[Any],
    results: List[Any],
    allow_partial: bool = False
) -> None:
    """Assert that batch operation results are consistent with input.
    
    Args:
        input_data: Input data for batch operation
        results: Results from batch operation
        allow_partial: Whether partial results are acceptable
        
    Raises:
        AssertionError: If results are inconsistent with input
    """
    if not allow_partial and len(results) != len(input_data):
        raise AssertionError(
            f"Result count {len(results)} doesn't match input count {len(input_data)}"
        )
    
    if allow_partial and len(results) > len(input_data):
        raise AssertionError(
            f"More results ({len(results)}) than input items ({len(input_data)})"
        )
    
    # Check for None results (usually indicates failures)
    none_results = sum(1 for r in results if r is None)
    if not allow_partial and none_results > 0:
        raise AssertionError(f"Found {none_results} None results in batch")


def assert_database_state_consistency(
    before_state: Dict[str, Any],
    after_state: Dict[str, Any],
    expected_changes: Dict[str, Any] = None
) -> None:
    """Assert that database state changes are as expected.
    
    Args:
        before_state: Database state before operation
        after_state: Database state after operation  
        expected_changes: Expected changes in state
        
    Raises:
        AssertionError: If state changes don't match expectations
    """
    if expected_changes is None:
        expected_changes = {}
    
    # Check for unexpected changes
    for key in before_state:
        if key not in expected_changes:
            if before_state[key] != after_state.get(key):
                raise AssertionError(
                    f"Unexpected change in {key}: {before_state[key]} -> {after_state.get(key)}"
                )
    
    # Check for expected changes
    for key, expected_value in expected_changes.items():
        actual_value = after_state.get(key)
        if actual_value != expected_value:
            raise AssertionError(
                f"Expected {key}={expected_value}, got {actual_value}"
            )


def assert_performance_within_bounds(
    execution_time: float,
    max_time: float,
    min_time: float = 0.0,
    operation_name: str = "operation"
) -> None:
    """Assert that operation performance is within acceptable bounds.
    
    Args:
        execution_time: Actual execution time in seconds
        max_time: Maximum acceptable execution time
        min_time: Minimum expected execution time (to catch unrealistic results)
        operation_name: Name of operation for error messages
        
    Raises:
        AssertionError: If execution time is outside bounds
    """
    if execution_time < min_time:
        raise AssertionError(
            f"{operation_name} completed too quickly: {execution_time:.4f}s < {min_time}s"
        )
    
    if execution_time > max_time:
        raise AssertionError(
            f"{operation_name} took too long: {execution_time:.4f}s > {max_time}s"
        )


def assert_memory_usage_reasonable(
    memory_usage_mb: float,
    max_memory_mb: float,
    operation_name: str = "operation"
) -> None:
    """Assert that memory usage is within reasonable bounds.
    
    Args:
        memory_usage_mb: Actual memory usage in MB
        max_memory_mb: Maximum acceptable memory usage
        operation_name: Name of operation for error messages
        
    Raises:
        AssertionError: If memory usage exceeds bounds
    """
    if memory_usage_mb > max_memory_mb:
        raise AssertionError(
            f"{operation_name} used too much memory: {memory_usage_mb:.2f}MB > {max_memory_mb}MB"
        )


def assert_no_data_leakage(
    test_data: List[Any],
    production_data: List[Any],
    comparison_key: str = "id"
) -> None:
    """Assert that test data doesn't leak into production data.
    
    Args:
        test_data: Test data that should be isolated
        production_data: Production data that should be clean
        comparison_key: Key to use for comparison
        
    Raises:
        AssertionError: If test data is found in production data
    """
    test_ids = {item.get(comparison_key) for item in test_data if isinstance(item, dict)}
    prod_ids = {item.get(comparison_key) for item in production_data if isinstance(item, dict)}
    
    leakage = test_ids.intersection(prod_ids)
    if leakage:
        raise AssertionError(f"Test data leaked to production: {leakage}")


# Context managers for assertions
class assert_execution_time:
    """Context manager to assert execution time is within bounds."""
    
    def __init__(self, max_time: float, min_time: float = 0.0, operation_name: str = "operation"):
        self.max_time = max_time
        self.min_time = min_time
        self.operation_name = operation_name
        self.start_time = None
        
    def __enter__(self):
        self.start_time = time.time()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        execution_time = time.time() - self.start_time
        assert_performance_within_bounds(
            execution_time, self.max_time, self.min_time, self.operation_name
        )


class assert_no_exceptions:
    """Context manager to assert no exceptions are raised."""
    
    def __init__(self, allowed_exceptions: List[type] = None):
        self.allowed_exceptions = allowed_exceptions or []
        
    def __enter__(self):
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None and exc_type not in self.allowed_exceptions:
            raise AssertionError(f"Unexpected exception: {exc_type.__name__}: {exc_val}")
        return True  # Suppress the exception