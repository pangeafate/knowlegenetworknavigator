"""
Pipeline integration tests - modular components for testing real data pipeline.

This package contains focused test modules for each component of the data pipeline,
split from the original mega-file for better maintainability and architectural compliance.

Each module focuses on a single responsibility:
- html_fixtures: Test data fixtures and HTML content generation
- parsing_tests: HTML parsing to domain entities validation
- storage_tests: Neo4j graph database storage operations
- embedding_tests: Vector embedding generation and Qdrant storage
- integration_tests: Complete end-to-end pipeline testing
- recovery_tests: Error handling and fault tolerance
- semantic_utils: Helper utilities for semantic analysis

GL-RDD Compliance: All modules kept under 200 lines per architectural guidelines.
"""

# Barrel pattern exports for backward compatibility
from .parsing_tests import TestRealDataParsing
from .storage_tests import TestRealDataStorage
from .embedding_tests import TestRealDataEmbedding
from .integration_tests import TestRealDataIntegration
from .recovery_tests import TestRealDataRecovery

__all__ = [
    'TestRealDataParsing',
    'TestRealDataStorage', 
    'TestRealDataEmbedding',
    'TestRealDataIntegration',
    'TestRealDataRecovery'
]