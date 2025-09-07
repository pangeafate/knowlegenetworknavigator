"""
Core Neo4j Repository for Knowledge Network Navigator.

This module provides essential CRUD operations for Person, Message, and Thread nodes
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


class CoreRepository:
    """
    Core repository for Neo4j node operations.
    
    Provides essential CRUD methods for Person, Message, and Thread nodes.
    """
    
    def __init__(self, client: Neo4jClient):
        """Initialize repository with Neo4j client."""
        self.client = client
        logger.info("CoreRepository initialized")
    
    def create_person(self, person: PersonNode) -> Optional[PersonNode]:
        """Create Person node in Neo4j."""
        try:
            query = """CREATE (p:Person {
                id: $id, name: $name, first_seen: $first_seen,
                last_seen: $last_seen, message_count: $message_count
            }) RETURN p"""
            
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
            query = """CREATE (m:Message {
                id: $id, content: $content, timestamp: $timestamp,
                type: $type, language: $language
            }) RETURN m"""
            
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
            query = """CREATE (t:Thread {
                id: $id, started_at: $started_at, last_activity: $last_activity,
                participant_count: $participant_count, message_count: $message_count
            }) RETURN t"""
            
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
        query = "MATCH (p:Person {id: $id}) RETURN p"
        result = self.client.read_query(query, {"id": person_id})
        return self._map_person(result[0]["p"]) if result else None
    
    def get_message_by_id(self, message_id: str) -> Optional[MessageNode]:
        """Get Message node by ID."""
        query = "MATCH (m:Message {id: $id}) RETURN m"
        result = self.client.read_query(query, {"id": message_id})
        return self._map_message(result[0]["m"]) if result else None
    
    def get_thread_by_id(self, thread_id: str) -> Optional[ThreadNode]:
        """Get Thread node by ID."""
        query = "MATCH (t:Thread {id: $id}) RETURN t"
        result = self.client.read_query(query, {"id": thread_id})
        return self._map_thread(result[0]["t"]) if result else None
    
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
        self.client.write_query("MATCH (p:Person {id: $id}) DELETE p", {"id": person_id})
        return True
    
    def delete_message(self, message_id: str) -> bool:
        """Delete Message node."""
        self.client.write_query("MATCH (m:Message {id: $id}) DELETE m", {"id": message_id})
        return True
    
    def create_relationship(
        self, 
        from_label: str, 
        from_id: str, 
        relationship_type: str, 
        to_label: str, 
        to_id: str
    ) -> bool:
        """Create relationship between two nodes."""
        try:
            query = f"""
            MATCH (from:{from_label} {{id: $from_id}})
            MATCH (to:{to_label} {{id: $to_id}})
            CREATE (from)-[:{relationship_type}]->(to)
            """
            
            params = {"from_id": from_id, "to_id": to_id}
            self.client.write_query(query, params)
            return True
            
        except Exception as e:
            logger.error(f"Failed to create relationship {from_id}-[{relationship_type}]->{to_id}: {e}")
            raise RepositoryError(f"Failed to create relationship: {e}")
    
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