"""
Unit tests for Neo4j Node Repository entity models.

This module tests the data models (PersonNode, MessageNode, ThreadNode) used
by the Knowledge Network Navigator for representing graph nodes.

Test Coverage:
- Entity creation and validation
- Entity field access and modification
- Entity comparison and equality
- Entity edge cases and boundary conditions
"""
import pytest
from datetime import datetime, timezone

from src.infrastructure.databases.neo4j.node_repository import (
    PersonNode,
    MessageNode,
    ThreadNode
)


class TestPersonNode:
    """Test cases for PersonNode data class."""

    def test_person_node_creation(self):
        """Test PersonNode creation with all required fields."""
        now = datetime.now(timezone.utc)
        person = PersonNode(
            id="user_1",
            name="John Doe", 
            first_seen=now,
            last_seen=now,
            message_count=5
        )
        
        assert person.id == "user_1"
        assert person.name == "John Doe"
        assert person.message_count == 5
        assert person.first_seen == now
        assert person.last_seen == now

    def test_person_node_edge_cases(self):
        """Test PersonNode with edge cases."""
        now = datetime.now(timezone.utc)
        
        # Test zero messages and large count
        person_new = PersonNode(id="user_new", name="New User", first_seen=now,
                              last_seen=now, message_count=0)
        assert person_new.message_count == 0
        
        power_user = PersonNode(id="power_user", name="Power User", first_seen=now,
                              last_seen=now, message_count=10000)
        assert power_user.message_count == 10000

    def test_person_node_equality(self):
        """Test PersonNode equality and inequality."""
        now = datetime.now(timezone.utc)
        person1 = PersonNode(id="user_1", name="John", first_seen=now,
                           last_seen=now, message_count=5)
        person2 = PersonNode(id="user_1", name="John", first_seen=now,
                           last_seen=now, message_count=5)
        person3 = PersonNode(id="user_2", name="Jane", first_seen=now,
                           last_seen=now, message_count=3)
        
        assert person1 == person2
        assert person1 != person3


class TestMessageNode:
    """Test cases for MessageNode data class."""

    def test_message_node_creation(self):
        """Test MessageNode creation with all required fields."""
        now = datetime.now(timezone.utc)
        message = MessageNode(
            id="msg_1",
            content="Hello world",
            timestamp=now,
            type="regular",
            language="en"
        )
        
        assert message.id == "msg_1"
        assert message.content == "Hello world"
        assert message.type == "regular"
        assert message.language == "en"
        assert message.timestamp == now

    def test_message_node_variations(self):
        """Test MessageNode with content and type variations."""
        now = datetime.now(timezone.utc)
        
        # Test empty content and different types
        empty_msg = MessageNode(id="msg_empty", content="", timestamp=now,
                              type="regular", language="en")
        assert empty_msg.content == ""
        
        edited_msg = MessageNode(id="msg_edited", content="Edited", timestamp=now,
                               type="edited", language="es")
        assert edited_msg.type == "edited"


    def test_message_node_equality(self):
        """Test MessageNode equality comparison."""
        now = datetime.now(timezone.utc)
        message1 = MessageNode(id="msg_1", content="Hello", timestamp=now,
                             type="regular", language="en")
        message2 = MessageNode(id="msg_1", content="Hello", timestamp=now,
                             type="regular", language="en")
        
        assert message1 == message2


class TestThreadNode:
    """Test cases for ThreadNode data class."""

    def test_thread_node_creation(self):
        """Test ThreadNode creation with all required fields."""
        start_time = datetime.now(timezone.utc)
        last_activity = start_time
        
        thread = ThreadNode(
            id="thread_1",
            started_at=start_time,
            last_activity=last_activity,
            participant_count=3,
            message_count=10
        )
        
        assert thread.id == "thread_1"
        assert thread.participant_count == 3
        assert thread.message_count == 10
        assert thread.started_at == start_time
        assert thread.last_activity == last_activity

    def test_thread_node_equality(self):
        """Test ThreadNode equality comparison."""
        now = datetime.now(timezone.utc)
        thread1 = ThreadNode(id="thread_1", started_at=now, last_activity=now,
                           participant_count=3, message_count=10)
        thread2 = ThreadNode(id="thread_1", started_at=now, last_activity=now,
                           participant_count=3, message_count=10)
        
        assert thread1 == thread2