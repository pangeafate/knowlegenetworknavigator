"""
MCP Neo4j Client for Database Explorer
Provides direct access to Neo4j via MCP functions
"""

from typing import Dict, List, Any, Optional
import logging

logger = logging.getLogger(__name__)


def get_mcp_database_stats() -> Dict[str, Any]:
    """Get database statistics using MCP Neo4j tools"""
    try:
        # Import MCP function directly - this will only work in Claude's context
        from __main__ import mcp__neo4j_database__read_neo4j_cypher
        
        # Get person count
        person_result = mcp__neo4j_database__read_neo4j_cypher(
            query="MATCH (p:Person) RETURN count(p) as count"
        )
        person_count = person_result[0]['count'] if person_result else 0
        
        # Get message count
        message_result = mcp__neo4j_database__read_neo4j_cypher(
            query="MATCH (m:Message) RETURN count(m) as count"
        )
        message_count = message_result[0]['count'] if message_result else 0
        
        # Get relationship count
        rel_result = mcp__neo4j_database__read_neo4j_cypher(
            query="MATCH ()-[r]->() RETURN count(r) as count"
        )
        relationship_count = rel_result[0]['count'] if rel_result else 0
        
        return {
            'person_count': person_count,
            'message_count': message_count,
            'relationship_count': relationship_count,
            'total_nodes': person_count + message_count
        }
        
    except (ImportError, NameError):
        # MCP functions not available
        logger.warning("MCP functions not available in this context")
        raise ImportError("MCP functions not available")
    except Exception as e:
        logger.error(f"Error getting MCP database stats: {e}")
        raise


def get_mcp_persons_paginated(page: int = 1, limit: int = 10) -> Dict[str, Any]:
    """Get paginated person records using MCP Neo4j tools"""
    try:
        from __main__ import mcp__neo4j_database__read_neo4j_cypher
        
        # Calculate offset
        offset = (page - 1) * limit
        
        # Get total count
        count_result = mcp__neo4j_database__read_neo4j_cypher(
            query="MATCH (p:Person) RETURN count(p) as total"
        )
        total_count = count_result[0]['total'] if count_result else 0
        
        # Get paginated persons
        persons_result = mcp__neo4j_database__read_neo4j_cypher(
            query=f"""
            MATCH (p:Person)
            OPTIONAL MATCH (p)-[:SENT]->(m:Message)
            WITH p, count(m) as message_count
            RETURN p.name as name, p.user_id as id, 
                   p.first_seen as first_seen, p.last_seen as last_seen,
                   message_count
            ORDER BY p.name
            SKIP {offset} LIMIT {limit}
            """
        )
        
        # Format results
        records = []
        for person in persons_result:
            records.append({
                'id': person.get('id', f"person_{person.get('name', '')}"),
                'name': person.get('name', 'Unknown'),
                'message_count': person.get('message_count', 0),
                'first_seen': person.get('first_seen', '2025-01-01T00:00:00Z'),
                'last_seen': person.get('last_seen', '2025-09-07T12:00:00Z')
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
        
    except (ImportError, NameError):
        logger.warning("MCP functions not available in this context")
        raise ImportError("MCP functions not available")
    except Exception as e:
        logger.error(f"Error getting MCP persons: {e}")
        raise


def get_mcp_messages_paginated(page: int = 1, limit: int = 5) -> Dict[str, Any]:
    """Get paginated message records using MCP Neo4j tools"""
    try:
        from __main__ import mcp__neo4j_database__read_neo4j_cypher
        
        offset = (page - 1) * limit
        
        # Get total count
        count_result = mcp__neo4j_database__read_neo4j_cypher(
            query="MATCH (m:Message) RETURN count(m) as total"
        )
        total_count = count_result[0]['total'] if count_result else 0
        
        # Get paginated messages
        messages_result = mcp__neo4j_database__read_neo4j_cypher(
            query=f"""
            MATCH (m:Message)
            OPTIONAL MATCH (p:Person)-[:SENT]->(m)
            RETURN m.id as id, m.content as content, 
                   p.name as author, m.timestamp as timestamp,
                   m.type as type
            ORDER BY m.timestamp DESC
            SKIP {offset} LIMIT {limit}
            """
        )
        
        # Format results
        records = []
        for message in messages_result:
            records.append({
                'id': message.get('id', f"msg_{len(records)}"),
                'content': message.get('content', 'No content'),
                'author': message.get('author', 'Unknown'),
                'timestamp': message.get('timestamp', '2025-09-07T12:00:00Z'),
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
        
    except (ImportError, NameError):
        logger.warning("MCP functions not available in this context")
        raise ImportError("MCP functions not available")
    except Exception as e:
        logger.error(f"Error getting MCP messages: {e}")
        raise


def search_mcp_database(query: str, search_type: str = 'all') -> Dict[str, Any]:
    """Search database content using MCP Neo4j tools"""
    try:
        from __main__ import mcp__neo4j_database__read_neo4j_cypher
        
        results = []
        
        if search_type in ['all', 'person']:
            # Search persons
            person_results = mcp__neo4j_database__read_neo4j_cypher(
                query=f"""
                MATCH (p:Person)
                WHERE toLower(p.name) CONTAINS toLower('{query}')
                OPTIONAL MATCH (p)-[:SENT]->(m:Message)
                WITH p, count(m) as message_count
                RETURN p.name as name, p.user_id as id, message_count
                LIMIT 5
                """
            )
            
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
            message_results = mcp__neo4j_database__read_neo4j_cypher(
                query=f"""
                MATCH (m:Message)
                WHERE toLower(m.content) CONTAINS toLower('{query}')
                OPTIONAL MATCH (p:Person)-[:SENT]->(m)
                RETURN m.id as id, m.content as content, p.name as author
                LIMIT 5
                """
            )
            
            for message in message_results:
                results.append({
                    'type': 'message',
                    'id': message.get('id', 'unknown'),
                    'title': f"Message from {message.get('author', 'Unknown')}",
                    'content': message.get('content', '')[:100] + "...",
                    'relevance': 0.87
                })
        
        return {
            'results': results,
            'total_found': len(results),
            'search_query': query
        }
        
    except (ImportError, NameError):
        logger.warning("MCP functions not available in this context")
        raise ImportError("MCP functions not available")
    except Exception as e:
        logger.error(f"Error performing MCP search: {e}")
        raise


def get_mcp_relationships_paginated(page: int = 1, limit: int = 10) -> Dict[str, Any]:
    """Get paginated relationship records using MCP Neo4j tools"""
    try:
        from __main__ import mcp__neo4j_database__read_neo4j_cypher
        
        offset = (page - 1) * limit
        
        # Get total count
        count_result = mcp__neo4j_database__read_neo4j_cypher(
            query="MATCH ()-[r]->() RETURN count(r) as total"
        )
        total_count = count_result[0]['total'] if count_result else 0
        
        # Get paginated relationships
        rel_result = mcp__neo4j_database__read_neo4j_cypher(
            query=f"""
            MATCH (source)-[r]->(target)
            RETURN type(r) as rel_type, 
                   id(source) as source_id, labels(source)[0] as source_type,
                   id(target) as target_id, labels(target)[0] as target_type,
                   properties(r) as properties
            SKIP {offset} LIMIT {limit}
            """
        )
        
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
        
    except (ImportError, NameError):
        logger.warning("MCP functions not available in this context")
        raise ImportError("MCP functions not available")
    except Exception as e:
        logger.error(f"Error getting MCP relationships: {e}")
        raise