"""
Complete pipeline integration tests for real data pipeline.

Tests the end-to-end data pipeline from HTML parsing through Neo4j and Qdrant storage,
validating cross-database operations and complete data lineage.
Focuses on the full pipeline integration and cross-system functionality.

GL-RDD Compliance: < 200 lines, single responsibility (end-to-end integration).
"""
import time
from typing import Any, Dict
from unittest.mock import patch

import pytest
from qdrant_client.models import Distance, VectorParams

# # from test.utils.containers import ContainerManager  # Docker removed  # Docker removed
from src.application.services.telegram_parsing_service import TelegramParsingService
from src.infrastructure.databases.neo4j.neo4j_client import Neo4jClient
from .html_fixtures import TelegramHTMLFixtures
from .semantic_utils import SemanticAnalysisUtils


@pytest.mark.integration
class TestRealDataIntegration(TelegramHTMLFixtures):
    """Test complete pipeline: HTML → Parsing → Neo4j + Qdrant → Cross-DB queries."""
    
    def test_real_complete_pipeline_integration(self, container_manager: ContainerManager, sample_telegram_html):
        """Test complete pipeline: HTML → Parsing → Neo4j + Qdrant → Cross-DB queries."""
        # Arrange
        neo4j_driver = container_manager.get_neo4j_client()
        qdrant_client = container_manager.get_qdrant_client()
        parsing_service = TelegramParsingService()
        
        collection_name = "test_complete_pipeline"
        qdrant_client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=384, distance=Distance.COSINE)
        )
        
        # Mock both database clients
        def mock_neo4j_write(query: str, params: Dict[str, Any] = None):
            with neo4j_driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
                
        def mock_neo4j_read(query: str, params: Dict[str, Any] = None):
            with neo4j_driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
        
        # Act - Execute complete pipeline
        with patch('mcp__neo4j_database.write_neo4j_cypher', side_effect=mock_neo4j_write), \
             patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=mock_neo4j_read):
            
            neo4j_client = Neo4jClient("bolt://localhost:7687", "neo4j", "password")
            
            # Step 1: Parse HTML
            pipeline_start = time.time()
            parsing_result = parsing_service.parse_html_file(sample_telegram_html)
            
            # Step 2: Store in Neo4j with relationships
            for person in parsing_result.persons:
                person_messages = [m for m in parsing_result.messages if m.author == person.name]
                expertise_areas = SemanticAnalysisUtils.extract_expertise_areas(parsing_result.messages, person.name)
                
                neo4j_client.write_query(
                    """
                    CREATE (p:Person {
                        id: $id, 
                        name: $name, 
                        message_count: $message_count,
                        expertise_areas: $expertise_areas
                    }) 
                    RETURN p
                    """,
                    {
                        "id": person.id,
                        "name": person.name,
                        "message_count": len(person_messages),
                        "expertise_areas": expertise_areas
                    }
                )
            
            # Store messages with enhanced metadata
            for message in parsing_result.messages:
                technical_score = SemanticAnalysisUtils.calculate_technical_score(message.content)
                keywords = SemanticAnalysisUtils.extract_keywords(message.content)
                
                neo4j_client.write_query(
                    """
                    CREATE (m:Message {
                        id: $id,
                        content: $content,
                        author: $author,
                        timestamp: $timestamp,
                        technical_score: $technical_score,
                        keywords: $keywords,
                        word_count: $word_count
                    })
                    WITH m
                    MATCH (p:Person {name: $author})
                    CREATE (p)-[:SENT]->(m)
                    RETURN m
                    """,
                    {
                        "id": message.id,
                        "content": message.content,
                        "author": message.author,
                        "timestamp": int(message.timestamp.timestamp()),
                        "technical_score": technical_score,
                        "keywords": keywords,
                        "word_count": len(message.content.split())
                    }
                )
            
            # Step 3: Store embeddings in Qdrant
            message_vectors = []
            for message in parsing_result.messages:
                embedding = SemanticAnalysisUtils.generate_semantic_embedding(message.content)
                
                message_vectors.append({
                    "id": message.id,
                    "vector": embedding,
                    "payload": {
                        "content": message.content[:500],
                        "author": message.author,
                        "timestamp": int(message.timestamp.timestamp()),
                        "neo4j_id": message.id,  # Cross-reference
                        "technical_score": SemanticAnalysisUtils.calculate_technical_score(message.content)
                    }
                })
            
            qdrant_client.upsert(collection_name=collection_name, points=message_vectors)
            time.sleep(1)  # Wait for indexing
            
            pipeline_time = time.time() - pipeline_start
            
            # Step 4: Test cross-database operations
            
            # Find technical experts in Neo4j
            experts = neo4j_client.read_query(
                """
                MATCH (p:Person)-[:SENT]->(m:Message)
                WHERE m.technical_score > 0.3
                RETURN p.name as expert, avg(m.technical_score) as avg_score
                ORDER BY avg_score DESC
                LIMIT 2
                """
            )
            
            # Use expert information to search similar content in Qdrant
            if experts:
                expert_name = experts[0]["expert"]
                
                # Find expert's messages in Qdrant
                expert_messages = qdrant_client.scroll(
                    collection_name=collection_name,
                    scroll_filter={
                        "must": [
                            {"key": "author", "match": {"value": expert_name}}
                        ]
                    }
                )[0]  # Get points
                
                if expert_messages:
                    # Use one expert message as query to find similar content
                    similar_results = qdrant_client.search(
                        collection_name=collection_name,
                        query_vector=expert_messages[0].vector,
                        limit=3
                    )
                    
                    # Cross-reference back to Neo4j
                    similar_message_ids = [r.id for r in similar_results]
                    related_conversations = neo4j_client.read_query(
                        """
                        MATCH (p:Person)-[:SENT]->(m:Message)
                        WHERE m.id IN $message_ids
                        RETURN p.name as participant, m.content as content, m.technical_score as score
                        ORDER BY score DESC
                        """,
                        {"message_ids": similar_message_ids}
                    )
                    
                    # Assert cross-database consistency
                    assert len(related_conversations) >= 1
                    assert all(conv["participant"] for conv in related_conversations)
        
        # Assert - Verify complete pipeline success
        assert pipeline_time < 10.0  # Complete pipeline under 10 seconds
        assert len(parsing_result.messages) == 6
        assert len(parsing_result.persons) == 3
        
        # Verify both databases have consistent data
        with patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=mock_neo4j_read):
            neo4j_message_count = neo4j_client.read_query("MATCH (m:Message) RETURN count(m) as count")
            assert neo4j_message_count[0]["count"] == 6
        
        qdrant_info = qdrant_client.get_collection(collection_name)
        assert qdrant_info.vectors_count == 6
        
        # Clean up
        sample_telegram_html.unlink()

    def test_pipeline_data_lineage_validation(self, container_manager: ContainerManager, sample_telegram_html):
        """Test that data lineage is maintained across the entire pipeline."""
        # Arrange
        neo4j_driver = container_manager.get_neo4j_client()
        qdrant_client = container_manager.get_qdrant_client()
        parsing_service = TelegramParsingService()
        collection_name = "test_lineage"
        
        qdrant_client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=384, distance=Distance.COSINE)
        )
        
        # Mock Neo4j client
        def mock_neo4j_operation(query: str, params: Dict[str, Any] = None):
            with neo4j_driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
        
        # Act - Execute pipeline with lineage tracking
        with patch('mcp__neo4j_database.write_neo4j_cypher', side_effect=mock_neo4j_operation), \
             patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=mock_neo4j_operation):
            
            neo4j_client = Neo4jClient("bolt://localhost:7687", "neo4j", "password")
            
            # Parse and track original data
            parsing_result = parsing_service.parse_html_file(sample_telegram_html)
            original_message_ids = [msg.id for msg in parsing_result.messages]
            
            # Store with lineage information
            for message in parsing_result.messages:
                neo4j_client.write_query(
                    "CREATE (m:Message {id: $id, content: $content, source: 'telegram_html'}) RETURN m",
                    {"id": message.id, "content": message.content}
                )
                
                # Store in Qdrant with same ID
                embedding = SemanticAnalysisUtils.generate_semantic_embedding(message.content)
                qdrant_client.upsert(
                    collection_name=collection_name,
                    points=[{
                        "id": message.id,
                        "vector": embedding,
                        "payload": {"neo4j_id": message.id, "source": "telegram_html"}
                    }]
                )
            
            time.sleep(1)
            
            # Verify lineage consistency
            neo4j_ids = neo4j_client.read_query("MATCH (m:Message) RETURN m.id as id ORDER BY id")
            neo4j_message_ids = [record["id"] for record in neo4j_ids]
            
            qdrant_records = qdrant_client.scroll(collection_name=collection_name)[0]
            qdrant_message_ids = [record.id for record in qdrant_records]
            
            # Assert - Data lineage maintained
            assert set(original_message_ids) == set(neo4j_message_ids)
            assert set(original_message_ids) == set(qdrant_message_ids)
            
            # Verify cross-references
            for record in qdrant_records:
                assert record.payload["neo4j_id"] in neo4j_message_ids
                assert record.payload["source"] == "telegram_html"
        
        # Clean up
        sample_telegram_html.unlink()