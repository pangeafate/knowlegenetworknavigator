"""
Data builders package for complex test scenarios.

Provides comprehensive builders that combine multiple factories to create
realistic complex test scenarios with proper relationships and constraints.

This package maintains backward compatibility with the original data_builders.py
through barrel pattern exports while providing focused, single-responsibility modules.
"""

# Conversation builders
from .conversation_builder import ConversationBuilder, ConversationResult

# Knowledge graph builders
from .knowledge_graph_builder import (
    KnowledgeGraphBuilder, 
    KnowledgeGraphResult
)

# User journey builders
from .user_journey_builder import UserJourneyBuilder, UserJourneyResult

# Embedding space builders
from .embedding_space_builder import (
    EmbeddingSpaceBuilder, 
    EmbeddingSpaceResult
)

# Test scenario builders
from .test_scenario_builder import TestScenarioBuilder, TestScenarioResult

# Shared data classes and utilities
from .shared_dataclasses import (
    KnowledgeEdge,
    PrerequisiteEdge,
    SemanticCluster,
    generate_topic_content,
    localize_content,
    apply_emotional_context
)

__all__ = [
    # Builders
    'ConversationBuilder',
    'KnowledgeGraphBuilder', 
    'UserJourneyBuilder',
    'EmbeddingSpaceBuilder',
    'TestScenarioBuilder',
    
    # Result classes
    'ConversationResult',
    'KnowledgeGraphResult',
    'UserJourneyResult', 
    'EmbeddingSpaceResult',
    'TestScenarioResult',
    
    # Data classes
    'KnowledgeEdge',
    'PrerequisiteEdge',
    'SemanticCluster',
    
    # Utility functions
    'generate_topic_content',
    'localize_content',
    'apply_emotional_context'
]