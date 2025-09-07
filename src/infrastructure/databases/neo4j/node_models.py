"""
Neo4j Node Data Models for Knowledge Network Navigator.

This module contains the data structures for Neo4j nodes
according to the SP_002 schema specification.
"""
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class PersonNode:
    """Person node data structure."""
    id: str
    name: str
    first_seen: datetime
    last_seen: datetime
    message_count: int


@dataclass(frozen=True)
class MessageNode:
    """Message node data structure."""
    id: str
    content: str
    timestamp: datetime
    type: str
    language: str


@dataclass(frozen=True)
class ThreadNode:
    """Thread node data structure."""
    id: str
    started_at: datetime
    last_activity: datetime
    participant_count: int
    message_count: int