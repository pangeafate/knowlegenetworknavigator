#!/usr/bin/env python3
"""
Simple Neo4j query script for the web service.
Uses MCP tools to fetch real data from Neo4j for the Flask API.
"""
import sys
import json


def query_persons():
    """Query Neo4j for person data and return as JSON."""
    try:
        # This runs in the same context where MCP tools are available
        from main import mcp__neo4j_database__read_neo4j_cypher
        
        query = """
        MATCH (p:Person)
        RETURN p.id as id, p.name as name, p.message_count as message_count,
               p.first_seen as first_seen, p.last_seen as last_seen
        ORDER BY p.message_count DESC
        LIMIT 20
        """
        
        result = mcp__neo4j_database__read_neo4j_cypher(query)
        return json.dumps(result)
        
    except Exception as e:
        return json.dumps({"error": str(e)})


def query_topics():
    """Query Neo4j for topic data and return as JSON."""
    try:
        from main import mcp__neo4j_database__read_neo4j_cypher
        
        query = """
        MATCH (t:Topic)
        RETURN t.id as id, t.name as name, t.activity_level as activity_level,
               t.message_count as message_count
        ORDER BY t.activity_level DESC
        """
        
        result = mcp__neo4j_database__read_neo4j_cypher(query)
        return json.dumps(result)
        
    except Exception as e:
        return json.dumps({"error": str(e)})


def query_relationships():
    """Query Neo4j for relationship data and return as JSON."""
    try:
        from main import mcp__neo4j_database__read_neo4j_cypher
        
        query = """
        MATCH (source)-[r]->(target)
        RETURN source.id as source, target.id as target, type(r) as type,
               coalesce(r.strength, 1.0) as strength
        LIMIT 50
        """
        
        result = mcp__neo4j_database__read_neo4j_cypher(query)
        return json.dumps(result)
        
    except Exception as e:
        return json.dumps({"error": str(e)})


def query_statistics():
    """Query Neo4j for graph statistics and return as JSON."""
    try:
        from main import mcp__neo4j_database__read_neo4j_cypher
        
        # Get node counts by type
        query1 = """
        MATCH (n)
        RETURN labels(n)[0] as nodeType, count(*) as count
        """
        
        node_result = mcp__neo4j_database__read_neo4j_cypher(query1)
        
        # Get relationship count
        query2 = "MATCH ()-[r]->() RETURN count(r) as totalLinks"
        rel_result = mcp__neo4j_database__read_neo4j_cypher(query2)
        
        stats = {
            'totalNodes': 0,
            'totalLinks': rel_result[0]['totalLinks'] if rel_result else 0,
            'personNodes': 0,
            'topicNodes': 0,
            'messageNodes': 0
        }
        
        for record in node_result:
            node_type = record.get('nodeType', 'Unknown')
            count = record.get('count', 0)
            stats['totalNodes'] += count
            
            if node_type == 'Person':
                stats['personNodes'] = count
            elif node_type == 'Topic':
                stats['topicNodes'] = count
            elif node_type == 'Message':
                stats['messageNodes'] = count
        
        # Calculate additional stats
        if stats['personNodes'] > 0:
            stats['avgConnections'] = stats['totalLinks'] / stats['personNodes']
        else:
            stats['avgConnections'] = 0
        
        return json.dumps(stats)
        
    except Exception as e:
        return json.dumps({"error": str(e)})


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(json.dumps({"error": "Usage: query_neo4j_for_web.py <query_type>"}))
        sys.exit(1)
    
    query_type = sys.argv[1]
    
    if query_type == "persons":
        result = query_persons()
    elif query_type == "topics":
        result = query_topics()
    elif query_type == "relationships":
        result = query_relationships()
    elif query_type == "statistics":
        result = query_statistics()
    else:
        result = json.dumps({"error": f"Unknown query type: {query_type}"})
    
    print(result)