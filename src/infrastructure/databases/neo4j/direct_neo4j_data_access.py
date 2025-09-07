"""
Direct Neo4j data access functions for database explorer.

Replaces MCP-based data access with direct Neo4j queries.
These functions provide the same interface as the MCP client but
work directly with the Neo4j driver.
"""
from typing import Dict, List, Any, Optional
import logging
import json
from datetime import datetime, timezone
from .direct_neo4j_client import DirectNeo4jClient, Neo4jConnectionError, Neo4jQueryError

logger = logging.getLogger(__name__)

# Global client instance - will be initialized by application factory
_client: Optional[DirectNeo4jClient] = None


def initialize_neo4j_client(
    uri: str = "bolt://localhost:7687",
    username: str = "neo4j", 
    password: str = "password"
) -> None:
    """Initialize the global Neo4j client instance"""
    global _client
    try:
        _client = DirectNeo4jClient(uri, username, password)
        logger.info("Direct Neo4j client initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize Neo4j client: {e}")
        raise


def get_neo4j_client() -> DirectNeo4jClient:
    """Get the global Neo4j client instance"""
    if _client is None:
        raise RuntimeError("Neo4j client not initialized. Call initialize_neo4j_client() first.")
    return _client


def get_database_statistics() -> Dict[str, Any]:
    """Get database statistics using direct Neo4j queries"""
    try:
        client = get_neo4j_client()
        
        # Get person count
        person_result = client.read_query("MATCH (p:Person) RETURN count(p) as count")
        person_count = person_result[0]['count'] if person_result else 0
        
        # Get message count
        message_result = client.read_query("MATCH (m:Message) RETURN count(m) as count")
        message_count = message_result[0]['count'] if message_result else 0
        
        # Get relationship count
        rel_result = client.read_query("MATCH ()-[r]->() RETURN count(r) as count")
        relationship_count = rel_result[0]['count'] if rel_result else 0
        
        return {
            'person_count': person_count,
            'message_count': message_count,
            'relationship_count': relationship_count,
            'total_nodes': person_count + message_count
        }
        
    except (Neo4jConnectionError, Neo4jQueryError) as e:
        logger.error(f"Error getting database statistics: {e}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error getting database statistics: {e}")
        raise


def get_persons_paginated(page: int = 1, limit: int = 10) -> Dict[str, Any]:
    """Get paginated person records using direct Neo4j queries"""
    try:
        client = get_neo4j_client()
        
        # Calculate offset
        offset = (page - 1) * limit
        
        # Get total count with deduplication
        count_result = client.read_query("MATCH (p:Person) WITH DISTINCT p.name as name RETURN count(name) as total")
        total_count = count_result[0]['total'] if count_result else 0
        
        # Get paginated persons with deduplication and aggregation
        persons_result = client.read_query("""
            MATCH (p:Person)
            WITH p.name as name, 
                 max(p.first_seen) as latest_first_seen, 
                 max(p.last_seen) as latest_last_seen,
                 sum(count{(p)-[:SENT]->(:Message)}) as total_message_count
            WITH name, latest_first_seen, latest_last_seen, total_message_count
            ORDER BY name
            SKIP $offset LIMIT $limit
            RETURN name, latest_first_seen, latest_last_seen, total_message_count
        """, params={'offset': offset, 'limit': limit})
        
        # Format results with JSON serialization for DateTime objects
        records = []
        for person in persons_result:
            records.append({
                'id': f"person_{person['name']}",
                'name': person['name'],
                'message_count': person['total_message_count'] or 0,
                'first_seen': person['latest_first_seen'] if person['latest_first_seen'] else None,
                'last_seen': person['latest_last_seen'] if person['latest_last_seen'] else None
            })
        
        return {
            'records': records,
            'pagination': {
                'total_count': total_count,
                'page': page,
                'limit': limit,
                'total_pages': (total_count + limit - 1) // limit if total_count > 0 else 1
            }
        }
        
    except (Neo4jConnectionError, Neo4jQueryError) as e:
        error_msg = f"Database query error for persons pagination: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise RuntimeError(error_msg) from e
    except Exception as e:
        error_msg = f"Unexpected error in persons pagination: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise RuntimeError(error_msg) from e


def get_messages_paginated(page: int = 1, limit: int = 5) -> Dict[str, Any]:
    """Get paginated message records using direct Neo4j queries"""
    try:
        client = get_neo4j_client()
        
        offset = (page - 1) * limit
        
        # Get total count
        count_result = client.read_query("MATCH (m:Message) RETURN count(m) as total")
        total_count = count_result[0]['total'] if count_result else 0
        
        # Get paginated messages with author aggregation
        messages_result = client.read_query("""
            MATCH (m:Message)
            OPTIONAL MATCH (p:Person)-[:SENT]->(m)
            WITH m, collect(DISTINCT p.name)[0] as author
            RETURN m.id as id, m.content as content, 
                   author, m.timestamp as timestamp,
                   m.type as type
            ORDER BY m.timestamp DESC
            SKIP $offset LIMIT $limit
        """, params={'offset': offset, 'limit': limit})
        
        # Format results with JSON serialization for DateTime objects
        records = []
        for message in messages_result:
            timestamp = message.get('timestamp')
            if hasattr(timestamp, 'isoformat'):
                timestamp = timestamp.isoformat()
            elif timestamp is None:
                timestamp = '2025-09-07T12:00:00Z'
                
            records.append({
                'id': message.get('id', f"msg_{len(records)}"),
                'content': message.get('content', 'No content'),
                'author': message.get('author', 'Unknown'),
                'timestamp': timestamp,
                'type': message.get('type', 1)
            })
        
        return {
            'records': records,
            'pagination': {
                'total_count': total_count,
                'page': page,
                'limit': limit,
                'total_pages': (total_count + limit - 1) // limit if total_count > 0 else 1
            }
        }
        
    except (Neo4jConnectionError, Neo4jQueryError) as e:
        error_msg = f"Database query error for messages pagination: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise RuntimeError(error_msg) from e
    except Exception as e:
        error_msg = f"Unexpected error in messages pagination: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise RuntimeError(error_msg) from e


def search_database_content(query: str, search_type: str = 'all') -> Dict[str, Any]:
    """Search database content using direct Neo4j queries"""
    try:
        client = get_neo4j_client()
        
        results = []
        
        if search_type in ['all', 'person']:
            # Search persons
            person_results = client.read_query("""
                MATCH (p:Person)
                WHERE toLower(p.name) CONTAINS toLower($query)
                OPTIONAL MATCH (p)-[:SENT]->(m:Message)
                WITH p, count(m) as message_count
                RETURN p.name as name, p.user_id as id, message_count
                LIMIT 5
            """, params={'query': query})
            
            for person in person_results:
                results.append({
                    'type': 'person',
                    'id': person.get('id', f"person_{person.get('name')}"),
                    'title': person.get('name', 'Unknown'),
                    'content': f"Person with {person.get('message_count', 0)} messages",
                    'relevance': 0.95
                })
        
        if search_type in ['all', 'message']:
            # Search messages
            message_results = client.read_query("""
                MATCH (m:Message)
                WHERE toLower(m.content) CONTAINS toLower($query)
                OPTIONAL MATCH (p:Person)-[:SENT]->(m)
                RETURN m.id as id, m.content as content, p.name as author
                LIMIT 5
            """, params={'query': query})
            
            for message in message_results:
                content = message.get('content', '')
                preview = content[:100] + "..." if len(content) > 100 else content
                
                results.append({
                    'type': 'message',
                    'id': message.get('id', 'unknown'),
                    'title': f"Message from {message.get('author', 'Unknown')}",
                    'content': preview,
                    'relevance': 0.87
                })
        
        return {
            'results': results,
            'total_found': len(results),
            'search_query': query
        }
        
    except (Neo4jConnectionError, Neo4jQueryError) as e:
        logger.error(f"Error performing search: {e}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error performing search: {e}")
        raise


def get_relationships_paginated(page: int = 1, limit: int = 10) -> Dict[str, Any]:
    """Get paginated relationship records using direct Neo4j queries"""
    try:
        client = get_neo4j_client()
        
        offset = (page - 1) * limit
        
        # Get total count
        count_result = client.read_query("MATCH ()-[r]->() RETURN count(r) as total")
        total_count = count_result[0]['total'] if count_result else 0
        
        # Get paginated relationships
        rel_result = client.read_query("""
            MATCH (source)-[r]->(target)
            RETURN type(r) as rel_type, 
                   id(source) as source_id, labels(source)[0] as source_type,
                   id(target) as target_id, labels(target)[0] as target_type,
                   properties(r) as properties
            SKIP $offset LIMIT $limit
        """, params={'offset': offset, 'limit': limit})
        
        # Format results
        records = []
        for rel in rel_result:
            records.append({
                'id': f"rel_{len(records)}",
                'type': rel.get('rel_type', 'UNKNOWN'),
                'source': f"{rel.get('source_type', 'node')}_{rel.get('source_id', 'unknown')}",
                'target': f"{rel.get('target_type', 'node')}_{rel.get('target_id', 'unknown')}",
                'properties': rel.get('properties', {})
            })
        
        return {
            'records': records,
            'pagination': {
                'total_count': total_count,
                'page': page,
                'limit': limit,
                'total_pages': (total_count + limit - 1) // limit if total_count > 0 else 1
            }
        }
        
    except (Neo4jConnectionError, Neo4jQueryError) as e:
        logger.error(f"Error getting relationships: {e}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error getting relationships: {e}")
        raise


def close_neo4j_client() -> None:
    """Close the global Neo4j client connection"""
    global _client
    if _client:
        _client.close()
        _client = None
        logger.info("Neo4j client closed")