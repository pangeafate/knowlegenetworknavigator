"""
Integration tests for Neo4j storage pipeline.

Tests the Neo4j database storage component of the data pipeline, focusing on:
- Domain entities to Neo4j graph storage
- Node and relationship creation and validation  
- Cross-database consistency and referential integrity
- Neo4j-specific query operations and performance

This module tests the Neo4j storage stage in isolation.
"""
import time
from typing import Any, Dict
from unittest.mock import patch

import pytest

from src.application.services.telegram_parsing_service import TelegramParsingService
from src.infrastructure.databases.neo4j.neo4j_client import Neo4jClient
from test.fixtures.pipeline_fixtures import sample_telegram_html, pipeline_test_data, container_manager
from test.utils.pipeline_helpers import PipelineTestHelpers


@pytest.mark.integration
class TestNeo4jStoragePipeline:
    """Test Neo4j database storage stage of the data pipeline."""
    
    def test_real_entities_to_neo4j_storage(self, container_manager, sample_telegram_html):
        """Test storing parsed entities in real Neo4j database."""
        # Arrange
        neo4j_driver = container_manager.get_neo4j_client()
        parsing_service = TelegramParsingService()
        helpers = PipelineTestHelpers()
        
        # Parse HTML first
        parsing_result = parsing_service.parse_html_file(sample_telegram_html)
        
        # Mock Neo4j client to use real container
        def mock_write_neo4j_cypher(query: str, params: Dict[str, Any] = None):
            with neo4j_driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
                
        def mock_read_neo4j_cypher(query: str, params: Dict[str, Any] = None):
            with neo4j_driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
        
        # Act - Store entities in Neo4j
        with patch('mcp__neo4j_database.write_neo4j_cypher', side_effect=mock_write_neo4j_cypher), \
             patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=mock_read_neo4j_cypher):
            
            neo4j_client = Neo4jClient("bolt://localhost:7687", "neo4j", "password")
            
            # Store persons
            for person in parsing_result.persons:
                neo4j_client.write_query(
                    "CREATE (p:Person {id: $id, name: $name, username: $username}) RETURN p",
                    {
                        "id": person.id,
                        "name": person.name,
                        "username": person.username or person.name.replace(" ", "_").lower()
                    }
                )
            
            # Store messages
            for message in parsing_result.messages:
                neo4j_client.write_query(
                    """
                    CREATE (m:Message {
                        id: $id, 
                        content: $content, 
                        author: $author,
                        timestamp: $timestamp,
                        date_str: $date_str
                    }) RETURN m
                    """,
                    {
                        "id": message.id,
                        "content": message.content,
                        "author": message.author,
                        "timestamp": int(message.timestamp.timestamp()),
                        "date_str": message.date_str
                    }
                )
            
            # Create relationships
            for message in parsing_result.messages:
                neo4j_client.write_query(
                    """
                    MATCH (p:Person {name: $author}), (m:Message {id: $message_id})
                    CREATE (p)-[:SENT]->(m)
                    """,
                    {
                        "author": message.author,
                        "message_id": message.id
                    }
                )
        
        # Wait for write completion
        time.sleep(0.5)
        
        # Assert - Verify data was stored correctly
        with patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=mock_read_neo4j_cypher):
            # Count stored persons
            person_count_result = neo4j_client.read_query("MATCH (p:Person) RETURN count(p) as count")
            assert person_count_result[0]["count"] == 3
            
            # Count stored messages
            message_count_result = neo4j_client.read_query("MATCH (m:Message) RETURN count(m) as count")
            assert message_count_result[0]["count"] == 6
            
            # Verify relationships
            relationship_result = neo4j_client.read_query(
                "MATCH (p:Person)-[r:SENT]->(m:Message) RETURN count(r) as count"
            )
            assert relationship_result[0]["count"] == 6
            
            # Verify specific content
            ml_messages = neo4j_client.read_query(
                "MATCH (m:Message) WHERE m.content CONTAINS 'machine learning' RETURN m.author as author"
            )
            assert len(ml_messages) >= 1
            assert ml_messages[0]["author"] == "Alice Johnson"
            
            # Verify expertise can be inferred from content
            expert_messages = neo4j_client.read_query(
                """
                MATCH (p:Person)-[:SENT]->(m:Message) 
                WHERE m.content CONTAINS 'RandomForestClassifier' 
                   OR m.content CONTAINS 'XGBoost'
                   OR m.content CONTAINS 'scikit-learn'
                RETURN p.name as expert, count(m) as expertise_messages
                ORDER BY expertise_messages DESC
                """
            )
            assert len(expert_messages) >= 1
            expert_names = [result["expert"] for result in expert_messages]
            assert "Bob Smith" in expert_names or "Carol Davis" in expert_names
        
        # Clean up
        sample_telegram_html.unlink()
    
    def test_neo4j_node_creation_with_properties(self, container_manager, sample_telegram_html):
        """Test detailed Neo4j node creation with rich properties."""
        # Arrange
        neo4j_driver = container_manager.get_neo4j_client()
        parsing_service = TelegramParsingService()
        helpers = PipelineTestHelpers()
        
        parsing_result = parsing_service.parse_html_file(sample_telegram_html)
        
        def mock_neo4j_operations(query: str, params: Dict[str, Any] = None):
            with neo4j_driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
        
        # Act - Create nodes with enriched properties
        with patch('mcp__neo4j_database.write_neo4j_cypher', side_effect=mock_neo4j_operations), \
             patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=mock_neo4j_operations):
            
            neo4j_client = Neo4jClient("bolt://localhost:7687", "neo4j", "password")
            
            # Create person nodes with expertise analysis
            for person in parsing_result.persons:
                expertise_areas = helpers.extract_expertise_areas(parsing_result.messages, person.name)
                message_count = len([m for m in parsing_result.messages if m.author == person.name])
                
                neo4j_client.write_query(
                    """
                    CREATE (p:Person {
                        id: $id,
                        name: $name,
                        username: $username,
                        message_count: $message_count,
                        expertise_areas: $expertise_areas,
                        created_at: datetime()
                    }) RETURN p
                    """,
                    {
                        "id": person.id,
                        "name": person.name, 
                        "username": person.username or person.name.replace(" ", "_").lower(),
                        "message_count": message_count,
                        "expertise_areas": expertise_areas
                    }
                )
            
            # Create message nodes with technical scoring
            for message in parsing_result.messages:
                technical_score = helpers.calculate_technical_score(message.content)
                has_tech_terms = helpers.has_technical_terms(message.content)
                
                neo4j_client.write_query(
                    """
                    CREATE (m:Message {
                        id: $id,
                        content: $content,
                        author: $author,
                        timestamp: $timestamp,
                        technical_score: $technical_score,
                        has_technical_terms: $has_tech_terms,
                        word_count: $word_count,
                        created_at: datetime()
                    }) RETURN m
                    """,
                    {
                        "id": message.id,
                        "content": message.content,
                        "author": message.author,
                        "timestamp": int(message.timestamp.timestamp()),
                        "technical_score": technical_score,
                        "has_tech_terms": has_tech_terms,
                        "word_count": len(message.content.split())
                    }
                )
        
        # Assert - Verify enriched properties
        with patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=mock_neo4j_operations):
            # Verify person properties
            bob_query = neo4j_client.read_query(
                "MATCH (p:Person {name: 'Bob Smith'}) RETURN p.expertise_areas as expertise, p.message_count as count"
            )
            assert len(bob_query) == 1
            bob_data = bob_query[0]
            assert bob_data["count"] == 2
            assert "Machine Learning" in bob_data["expertise"] or "Python" in bob_data["expertise"]
            
            # Verify message technical scoring
            technical_messages = neo4j_client.read_query(
                "MATCH (m:Message) WHERE m.technical_score > 0.3 RETURN count(m) as count"
            )
            assert technical_messages[0]["count"] >= 3  # Several messages should have technical content
            
            # Verify high-scoring technical messages
            high_tech_messages = neo4j_client.read_query(
                """
                MATCH (m:Message) 
                WHERE m.technical_score > 0.5 
                RETURN m.author as author, m.technical_score as score
                ORDER BY m.technical_score DESC
                """
            )
            assert len(high_tech_messages) >= 1
            # Technical experts should have higher scores
            tech_authors = [msg["author"] for msg in high_tech_messages]
            assert "Bob Smith" in tech_authors or "Carol Davis" in tech_authors
        
        # Clean up
        sample_telegram_html.unlink()