"""
Neo4j Node Repository for Knowledge Network Navigator.

This module provides core CRUD operations for Person, Message, and Thread nodes
following the SP_002 schema specification.
"""
from datetime import datetime
from typing import Optional, Dict, Any
import logging

from .neo4j_client import Neo4jClient
from .node_models import PersonNode, MessageNode, ThreadNode

logger = logging.getLogger(__name__)


class RepositoryError(Exception):
    """Exception raised when repository operations fail."""
    pass


class NodeRepository:
    """
    Core repository for Neo4j node CRUD operations.
    
    Provides essential methods for creating, reading, updating, and deleting
    Person, Message, and Thread nodes.
    """
    
    def __init__(self, client: Neo4jClient):
        """Initialize repository with Neo4j client."""
        self.client = client
        logger.info("NodeRepository initialized")
    
    def create_person(self, person: PersonNode) -> Optional[PersonNode]:
        """Create Person node in Neo4j."""
        try:
            query = """
            CREATE (p:Person {
                id: $id, name: $name, first_seen: $first_seen,
                last_seen: $last_seen, message_count: $message_count
            }) RETURN p
            """
            params = {
                "id": person.id, "name": person.name,
                "first_seen": person.first_seen.isoformat(),
                "last_seen": person.last_seen.isoformat(),
                "message_count": person.message_count
            }
            result = self.client.write_query(query, params)
            return self._map_person(result[0]["p"]) if result else None
        except Exception as e:
            logger.error(f"Failed to create person {person.id}: {e}")
            raise RepositoryError(f"Failed to create person: {e}")
    
    def create_message(self, message: MessageNode) -> Optional[MessageNode]:
        """Create Message node in Neo4j."""
        try:
            query = """
            CREATE (m:Message {
                id: $id, content: $content, timestamp: $timestamp,
                type: $type, language: $language
            }) RETURN m
            """
            params = {
                "id": message.id, "content": message.content,
                "timestamp": message.timestamp.isoformat(),
                "type": message.type, "language": message.language
            }
            result = self.client.write_query(query, params)
            return self._map_message(result[0]["m"]) if result else None
        except Exception as e:
            logger.error(f"Failed to create message {message.id}: {e}")
            raise RepositoryError(f"Failed to create message: {e}")
    
    def create_thread(self, thread: ThreadNode) -> Optional[ThreadNode]:
        """Create Thread node in Neo4j."""
        try:
            query = """
            CREATE (t:Thread {
                id: $id, started_at: $started_at, last_activity: $last_activity,
                participant_count: $participant_count, message_count: $message_count
            }) RETURN t
            """
            params = {
                "id": thread.id,
                "started_at": thread.started_at.isoformat(),
                "last_activity": thread.last_activity.isoformat(),
                "participant_count": thread.participant_count,
                "message_count": thread.message_count
            }
            result = self.client.write_query(query, params)
            return self._map_thread(result[0]["t"]) if result else None
        except Exception as e:
            logger.error(f"Failed to create thread {thread.id}: {e}")
            raise RepositoryError(f"Failed to create thread: {e}")
    
    def get_person_by_id(self, person_id: str) -> Optional[PersonNode]:
        """Get Person node by ID."""
        try:
            query = "MATCH (p:Person {id: $id}) RETURN p"
            result = self.client.read_query(query, {"id": person_id})
            return self._map_person(result[0]["p"]) if result else None
        except Exception as e:
            raise RepositoryError(f"Failed to get person: {e}")
    
    def get_message_by_id(self, message_id: str) -> Optional[MessageNode]:
        """Get Message node by ID."""
        try:
            query = "MATCH (m:Message {id: $id}) RETURN m"
            result = self.client.read_query(query, {"id": message_id})
            return self._map_message(result[0]["m"]) if result else None
        except Exception as e:
            raise RepositoryError(f"Failed to get message: {e}")
    
    def get_thread_by_id(self, thread_id: str) -> Optional[ThreadNode]:
        """Get Thread node by ID."""
        try:
            query = "MATCH (t:Thread {id: $id}) RETURN t"
            result = self.client.read_query(query, {"id": thread_id})
            return self._map_thread(result[0]["t"]) if result else None
        except Exception as e:
            raise RepositoryError(f"Failed to get thread: {e}")
    
    def update_person(self, person_id: str, updates: Dict[str, Any]) -> Optional[PersonNode]:
        """Update Person node."""
        try:
            set_clauses = [f"p.{key} = ${key}" for key in updates.keys()]
            query = f"MATCH (p:Person {{id: $id}}) SET {', '.join(set_clauses)} RETURN p"
            params = {"id": person_id, **updates}
            result = self.client.write_query(query, params)
            return self._map_person(result[0]["p"]) if result else None
        except Exception as e:
            raise RepositoryError(f"Failed to update person: {e}")
    
    def update_message(self, message_id: str, updates: Dict[str, Any]) -> Optional[MessageNode]:
        """Update Message node."""
        try:
            set_clauses = [f"m.{key} = ${key}" for key in updates.keys()]
            query = f"MATCH (m:Message {{id: $id}}) SET {', '.join(set_clauses)} RETURN m"
            params = {"id": message_id, **updates}
            result = self.client.write_query(query, params)
            return self._map_message(result[0]["m"]) if result else None
        except Exception as e:
            raise RepositoryError(f"Failed to update message: {e}")
    
    def delete_person(self, person_id: str) -> bool:
        """Delete Person node."""
        try:
            self.client.write_query("MATCH (p:Person {id: $id}) DELETE p", {"id": person_id})
            return True
        except Exception as e:
            raise RepositoryError(f"Failed to delete person: {e}")
    
    def delete_message(self, message_id: str) -> bool:
        """Delete Message node."""
        try:
            self.client.write_query("MATCH (m:Message {id: $id}) DELETE m", {"id": message_id})
            return True
        except Exception as e:
            raise RepositoryError(f"Failed to delete message: {e}")
    
    def find_persons_by_name(self, name_pattern: str):
        """Find persons by name pattern."""
        try:
            query = "MATCH (p:Person) WHERE p.name CONTAINS $pattern RETURN p"
            result = self.client.read_query(query, {"pattern": name_pattern})
            return [self._map_person(row["p"]) for row in result]
        except Exception as e:
            raise RepositoryError(f"Failed to find persons: {e}")
    
    def find_messages_by_content(self, content_pattern: str):
        """Find messages by content pattern."""
        try:
            query = "MATCH (m:Message) WHERE m.content CONTAINS $pattern RETURN m"
            result = self.client.read_query(query, {"pattern": content_pattern})
            return [self._map_message(row["m"]) for row in result]
        except Exception as e:
            raise RepositoryError(f"Failed to find messages: {e}")
    
    def get_messages_by_person(self, person_id: str):
        """Get all messages by person."""
        query = "MATCH (p:Person {id: $id})-[:SENT]->(m:Message) RETURN m"
        result = self.client.read_query(query, {"id": person_id})
        return [self._map_message(row["m"]) for row in result]
    
    def get_messages_in_thread(self, thread_id: str):
        """Get all messages in thread."""
        query = "MATCH (t:Thread {id: $id})<-[:BELONGS_TO]-(m:Message) RETURN m ORDER BY m.timestamp"
        result = self.client.read_query(query, {"id": thread_id})
        return [self._map_message(row["m"]) for row in result]
    
    def batch_create_persons(self, persons) -> bool:
        """Batch create Person nodes."""
        try:
            query = """
            UNWIND $persons AS person
            CREATE (p:Person {
                id: person.id, name: person.name, first_seen: person.first_seen,
                last_seen: person.last_seen, message_count: person.message_count
            })
            """
            params = {"persons": [
                {"id": p.id, "name": p.name, "first_seen": p.first_seen.isoformat(),
                 "last_seen": p.last_seen.isoformat(), "message_count": p.message_count}
                for p in persons
            ]}
            self.client.write_query(query, params)
            return True
        except Exception as e:
            raise RepositoryError(f"Failed to batch create persons: {e}")
    
    def batch_create_messages(self, messages) -> bool:
        """Batch create Message nodes."""
        try:
            query = """
            UNWIND $messages AS message
            CREATE (m:Message {
                id: message.id, content: message.content, timestamp: message.timestamp,
                type: message.type, language: message.language
            })
            """
            params = {"messages": [
                {"id": m.id, "content": m.content, "timestamp": m.timestamp.isoformat(),
                 "type": m.type, "language": m.language}
                for m in messages
            ]}
            self.client.write_query(query, params)
            return True
        except Exception as e:
            raise RepositoryError(f"Failed to batch create messages: {e}")
    
    def _map_person(self, data: Dict[str, Any]) -> PersonNode:
        """Map Neo4j data to PersonNode."""
        return PersonNode(
            id=data["id"], name=data["name"],
            first_seen=datetime.fromisoformat(data["first_seen"]),
            last_seen=datetime.fromisoformat(data["last_seen"]),
            message_count=data["message_count"]
        )
    
    def _map_message(self, data: Dict[str, Any]) -> MessageNode:
        """Map Neo4j data to MessageNode."""
        return MessageNode(
            id=data["id"], content=data["content"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            type=data["type"], language=data["language"]
        )
    
    def _map_thread(self, data: Dict[str, Any]) -> ThreadNode:
        """Map Neo4j data to ThreadNode."""
        return ThreadNode(
            id=data["id"],
            started_at=datetime.fromisoformat(data["started_at"]),
            last_activity=datetime.fromisoformat(data["last_activity"]),
            participant_count=data["participant_count"],
            message_count=data["message_count"]
        )