"""
Neo4j storage integration tests for real data pipeline.

Tests the storage of parsed domain entities in Neo4j database,
validating graph operations, relationships, and query performance.
Focuses on the entities-to-graph transformation layer.

GL-RDD Compliance: < 200 lines, single responsibility (Neo4j storage).
"""
import time
from typing import Any, Dict
from unittest.mock import patch

import pytest

# # from test.utils.containers import ContainerManager  # Docker removed  # Docker removed
from src.application.services.telegram_parsing_service import TelegramParsingService
from src.infrastructure.databases.neo4j.neo4j_client import Neo4jClient
from .html_fixtures import TelegramHTMLFixtures


@pytest.mark.integration
class TestRealDataStorage(TelegramHTMLFixtures):
    """Test storing parsed entities in real Neo4j database."""
    
    def test_real_entities_to_neo4j_storage(self, container_manager: ContainerManager, sample_telegram_html):
        """Test storing parsed entities in real Neo4j database."""
        # Arrange
        neo4j_driver = container_manager.get_neo4j_client()
        parsing_service = TelegramParsingService()
        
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

    def test_neo4j_storage_performance(self, container_manager: ContainerManager, sample_telegram_html):
        """Test Neo4j storage performance characteristics."""
        # Arrange
        neo4j_driver = container_manager.get_neo4j_client()
        parsing_service = TelegramParsingService()
        parsing_result = parsing_service.parse_html_file(sample_telegram_html)
        
        def mock_write_neo4j_cypher(query: str, params: Dict[str, Any] = None):
            with neo4j_driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
        
        # Act - Measure storage performance
        with patch('mcp__neo4j_database.write_neo4j_cypher', side_effect=mock_write_neo4j_cypher):
            neo4j_client = Neo4jClient("bolt://localhost:7687", "neo4j", "password")
            
            # Time bulk operations
            start_time = time.time()
            
            # Batch create persons
            for person in parsing_result.persons:
                neo4j_client.write_query(
                    "CREATE (p:Person {id: $id, name: $name}) RETURN p",
                    {"id": person.id, "name": person.name}
                )
            
            # Batch create messages
            for message in parsing_result.messages:
                neo4j_client.write_query(
                    "CREATE (m:Message {id: $id, content: $content}) RETURN m",
                    {"id": message.id, "content": message.content}
                )
            
            storage_time = time.time() - start_time
        
        # Assert - Performance expectations
        assert storage_time < 5.0  # Should complete within 5 seconds
        
        # Clean up
        sample_telegram_html.unlink()

    def test_storage_data_consistency(self, container_manager: ContainerManager, sample_telegram_html):
        """Test data consistency during storage operations."""
        # Arrange
        neo4j_driver = container_manager.get_neo4j_client()
        parsing_service = TelegramParsingService()
        parsing_result = parsing_service.parse_html_file(sample_telegram_html)
        
        def mock_write_neo4j_cypher(query: str, params: Dict[str, Any] = None):
            with neo4j_driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
                
        def mock_read_neo4j_cypher(query: str, params: Dict[str, Any] = None):
            with neo4j_driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
        
        # Act & Assert - Test consistency during concurrent operations
        with patch('mcp__neo4j_database.write_neo4j_cypher', side_effect=mock_write_neo4j_cypher), \
             patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=mock_read_neo4j_cypher):
            
            neo4j_client = Neo4jClient("bolt://localhost:7687", "neo4j", "password")
            
            # Store persons first
            for person in parsing_result.persons:
                neo4j_client.write_query(
                    "CREATE (p:Person {id: $id, name: $name}) RETURN p",
                    {"id": person.id, "name": person.name}
                )
            
            # Verify all persons stored before proceeding
            person_check = neo4j_client.read_query("MATCH (p:Person) RETURN count(p) as count")
            assert person_check[0]["count"] == 3
            
            # Now store messages with relationships
            for message in parsing_result.messages:
                # Create message and relationship in same transaction
                neo4j_client.write_query(
                    """
                    CREATE (m:Message {id: $id, content: $content, author: $author})
                    WITH m
                    MATCH (p:Person {name: $author})
                    CREATE (p)-[:SENT]->(m)
                    RETURN m, p
                    """,
                    {
                        "id": message.id,
                        "content": message.content,
                        "author": message.author
                    }
                )
            
            # Verify final consistency
            final_check = neo4j_client.read_query(
                "MATCH (p:Person)-[:SENT]->(m:Message) RETURN count(*) as total_relationships"
            )
            assert final_check[0]["total_relationships"] == 6
        
        # Clean up
        sample_telegram_html.unlink()