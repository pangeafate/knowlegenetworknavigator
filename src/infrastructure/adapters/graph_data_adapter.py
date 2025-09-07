"""
Graph Data Adapter

Transforms Neo4j query results into 3d-force-graph compatible format.
Handles person nodes, topic nodes, and relationships for visualization.
"""
import logging
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


@dataclass 
class GraphData:
    """Container for 3D force graph data."""
    nodes: List[Dict[str, Any]]
    links: List[Dict[str, Any]]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary format."""
        return asdict(self)


class GraphDataAdapter:
    """Transforms Neo4j data to 3d-force-graph format."""
    
    def __init__(self):
        """Initialize the adapter."""
        self.logger = logging.getLogger(__name__)
    
    def transform_persons_to_nodes(self, persons: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Transform person data from Neo4j to graph nodes.
        
        Args:
            persons: List of person records from Neo4j
            
        Returns:
            List of node objects for 3d-force-graph
            
        Raises:
            ValueError: If required fields are missing
        """
        if not persons:
            return []
            
        nodes = []
        required_fields = {'id', 'name', 'message_count'}
        
        for person in persons:
            # Validate required fields
            missing_fields = required_fields - set(person.keys())
            if missing_fields:
                raise ValueError(f"Missing required field: {missing_fields}")
            
            node = {
                'id': person['id'],
                'type': 'person',
                'name': person['name'],
                'messageCount': person['message_count']
            }
            
            # Add optional timestamp fields
            if 'first_seen' in person:
                node['firstSeen'] = person['first_seen']
            if 'last_seen' in person:
                node['lastSeen'] = person['last_seen']
                
            nodes.append(node)
            
        self.logger.info(f"Transformed {len(nodes)} person nodes")
        return nodes
    
    def transform_topics_to_nodes(self, topics: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Transform topic data from Neo4j to graph nodes.
        
        Args:
            topics: List of topic records from Neo4j
            
        Returns:
            List of topic node objects for 3d-force-graph
        """
        if not topics:
            return []
            
        nodes = []
        
        for topic in topics:
            node = {
                'id': topic['id'],
                'type': 'topic',
                'label': topic['name'],
                'messageCount': topic.get('message_count', 0),
                'activityLevel': topic.get('activity_level', 0.0)
            }
            
            # Add optional fields
            if 'keyParticipants' in topic:
                node['keyParticipants'] = topic['keyParticipants']
                
            nodes.append(node)
            
        self.logger.info(f"Transformed {len(nodes)} topic nodes")
        return nodes
    
    def transform_relationships_to_links(self, relationships: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Transform relationship data from Neo4j to graph links.
        
        Args:
            relationships: List of relationship records from Neo4j
            
        Returns:
            List of link objects for 3d-force-graph
        """
        if not relationships:
            return []
            
        links = []
        
        for rel in relationships:
            link = {
                'source': rel['source'],
                'target': rel['target'],
                'relationship': rel['type'],
                'strength': rel.get('strength', 1.0)
            }
            
            # Add optional fields
            if 'interaction_count' in rel:
                link['interactionCount'] = rel['interaction_count']
                
            links.append(link)
            
        self.logger.info(f"Transformed {len(links)} relationship links")
        return links
    
    def combine_graph_data(self, nodes: List[Dict[str, Any]], links: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Combine nodes and links into final graph structure.
        
        Args:
            nodes: List of graph nodes
            links: List of graph links
            
        Returns:
            Combined graph data structure
        """
        return {
            'nodes': nodes,
            'links': links
        }
    
    def transform_neo4j_to_graph(
        self,
        persons: Optional[List[Dict[str, Any]]] = None,
        topics: Optional[List[Dict[str, Any]]] = None,
        relationships: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Complete transformation pipeline from Neo4j to 3D graph format.
        
        Args:
            persons: Person records from Neo4j
            topics: Topic records from Neo4j  
            relationships: Relationship records from Neo4j
            
        Returns:
            Complete graph data structure for 3d-force-graph
        """
        all_nodes = []
        
        # Transform person nodes
        if persons:
            person_nodes = self.transform_persons_to_nodes(persons)
            all_nodes.extend(person_nodes)
        
        # Transform topic nodes
        if topics:
            topic_nodes = self.transform_topics_to_nodes(topics)
            all_nodes.extend(topic_nodes)
        
        # Transform relationships
        all_links = []
        if relationships:
            all_links = self.transform_relationships_to_links(relationships)
        
        # Combine everything
        graph_data = self.combine_graph_data(all_nodes, all_links)
        
        self.logger.info(f"Complete graph transformation: {len(all_nodes)} nodes, {len(all_links)} links")
        return graph_data


class Neo4jGraphDataService:
    """Service for fetching and transforming Neo4j data for visualization."""
    
    def __init__(self, adapter: GraphDataAdapter):
        """Initialize with graph data adapter."""
        self.adapter = adapter
        self.logger = logging.getLogger(__name__)
    
    def get_persons_data(self, limit: Optional[int] = None, 
                        min_message_count: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Fetch person data from Neo4j via MCP.
        
        Args:
            limit: Maximum number of persons to fetch
            min_message_count: Minimum message count filter
            
        Returns:
            List of person records
        """
        # This will be implemented to use MCP Neo4j tools
        # For now return empty list - will be filled in next task
        return []
    
    def get_topics_data(self, limit: Optional[int] = None,
                       min_activity_level: Optional[float] = None) -> List[Dict[str, Any]]:
        """
        Fetch topic data from Neo4j via MCP.
        
        Args:
            limit: Maximum number of topics to fetch
            min_activity_level: Minimum activity level filter
            
        Returns:
            List of topic records
        """
        # This will be implemented to use MCP Neo4j tools
        return []
    
    def get_relationships_data(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Fetch relationship data from Neo4j via MCP.
        
        Args:
            limit: Maximum number of relationships to fetch
            
        Returns:
            List of relationship records
        """
        # This will be implemented to use MCP Neo4j tools
        return []
    
    def get_complete_graph_data(
        self,
        person_limit: Optional[int] = None,
        topic_limit: Optional[int] = None, 
        relationship_limit: Optional[int] = None,
        min_message_count: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Get complete graph data for visualization.
        
        Args:
            person_limit: Max persons to include
            topic_limit: Max topics to include
            relationship_limit: Max relationships to include
            min_message_count: Filter persons by minimum messages
            
        Returns:
            Complete graph data ready for 3d-force-graph
        """
        # Fetch all data
        persons = self.get_persons_data(person_limit, min_message_count)
        topics = self.get_topics_data(topic_limit)
        relationships = self.get_relationships_data(relationship_limit)
        
        # Transform via adapter
        return self.adapter.transform_neo4j_to_graph(
            persons=persons,
            topics=topics,
            relationships=relationships
        )