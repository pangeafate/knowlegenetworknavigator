"""
Integration tests for complete pipeline integration.

Tests the complete end-to-end data pipeline integration, focusing on:
- Complete pipeline: HTML → Parsing → Neo4j + Qdrant → Cross-DB queries
- Cross-database consistency and referential integrity
- End-to-end data lineage validation  
- Performance characteristics of full pipeline

This module tests the complete integrated pipeline flow.
"""
import time
from typing import Any, Dict
from unittest.mock import patch

import pytest
from qdrant_client.models import Distance, VectorParams

from src.application.services.telegram_parsing_service import TelegramParsingService
from src.infrastructure.databases.neo4j.neo4j_client import Neo4jClient
from test.fixtures.pipeline_fixtures import sample_telegram_html, pipeline_test_data, container_manager
from test.utils.pipeline_helpers import PipelineTestHelpers


@pytest.mark.integration
class TestCompletePipelineIntegration:
    """Test complete end-to-end pipeline integration."""
    
    def test_real_complete_pipeline_integration(self, container_manager, sample_telegram_html):
        """Test complete pipeline: HTML → Parsing → Neo4j + Qdrant → Cross-DB queries."""
        # Arrange
        neo4j_driver = container_manager.get_neo4j_client()
        qdrant_client = container_manager.get_qdrant_client()
        parsing_service = TelegramParsingService()
        helpers = PipelineTestHelpers()
        
        collection_name = "test_complete_pipeline"
        qdrant_client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=768, distance=Distance.COSINE)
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
                        "message_count": len([m for m in parsing_result.messages if m.author == person.name]),
                        "expertise_areas": helpers.extract_expertise_areas(parsing_result.messages, person.name)
                    }
                )
            
            for message in parsing_result.messages:
                neo4j_client.write_query(
                    """
                    CREATE (m:Message {
                        id: $id, 
                        content: $content, 
                        author: $author,
                        timestamp: $timestamp,
                        technical_score: $technical_score
                    }) 
                    RETURN m
                    """,
                    {
                        "id": message.id,
                        "content": message.content,
                        "author": message.author,
                        "timestamp": int(message.timestamp.timestamp()),
                        "technical_score": helpers.calculate_technical_score(message.content)
                    }
                )
                
                # Create SENT relationships
                neo4j_client.write_query(
                    """
                    MATCH (p:Person {name: $author}), (m:Message {id: $message_id})
                    CREATE (p)-[:SENT {timestamp: $timestamp}]->(m)
                    """,
                    {
                        "author": message.author,
                        "message_id": message.id,
                        "timestamp": int(message.timestamp.timestamp())
                    }
                )
            
            # Step 3: Generate embeddings and store in Qdrant
            message_vectors = []
            for message in parsing_result.messages:
                embedding = helpers.generate_semantic_embedding(message.content)
                
                message_vectors.append({
                    "id": message.id,
                    "vector": embedding,
                    "payload": {
                        "neo4j_id": message.id,  # Link back to Neo4j
                        "content": message.content[:300],
                        "author": message.author,
                        "timestamp": int(message.timestamp.timestamp()),
                        "technical_score": helpers.calculate_technical_score(message.content),
                        "topic_keywords": helpers.extract_keywords(message.content)
                    }
                })
            
            qdrant_client.upsert(collection_name=collection_name, points=message_vectors)
            
            pipeline_time = time.time() - pipeline_start
            time.sleep(1)  # Wait for indexing
            
            # Step 4: Cross-database queries and validation
            
            # Neo4j: Find technical experts
            expert_query = """
            MATCH (p:Person)-[:SENT]->(m:Message)
            WHERE m.technical_score > 0.5
            RETURN p.name as expert, 
                   avg(m.technical_score) as avg_technical_score,
                   count(m) as technical_messages,
                   p.expertise_areas as areas
            ORDER BY avg_technical_score DESC, technical_messages DESC
            """
            
            technical_experts = neo4j_client.read_query(expert_query)
            
            # Qdrant: Find similar technical discussions
            technical_query_embedding = helpers.generate_semantic_embedding(
                "machine learning algorithms classification scikit-learn"
            )
            
            similar_discussions = qdrant_client.search(
                collection_name=collection_name,
                query_vector=technical_query_embedding,
                query_filter={
                    "must": [
                        {"key": "technical_score", "range": {"gte": 0.3}}
                    ]
                },
                limit=10
            )
            
            # Cross-reference: Verify data consistency between databases
            consistency_check_results = []
            for vector_result in similar_discussions:
                neo4j_message = neo4j_client.read_query(
                    "MATCH (m:Message {id: $id}) RETURN m.author as author, m.technical_score as score",
                    {"id": vector_result.id}
                )
                
                if neo4j_message:
                    consistency_check_results.append({
                        "message_id": vector_result.id,
                        "qdrant_author": vector_result.payload["author"],
                        "neo4j_author": neo4j_message[0]["author"],
                        "qdrant_score": vector_result.payload["technical_score"],
                        "neo4j_score": neo4j_message[0]["score"],
                        "consistent": vector_result.payload["author"] == neo4j_message[0]["author"]
                    })
        
        # Assert - Validate complete pipeline results
        
        # Pipeline performance
        assert pipeline_time < 5.0  # Complete pipeline should finish in under 5 seconds
        
        # Data consistency between databases
        assert len(consistency_check_results) >= 3  # Should find several technical discussions
        consistency_rate = sum(1 for result in consistency_check_results if result["consistent"]) / len(consistency_check_results)
        assert consistency_rate >= 0.95  # 95%+ consistency between databases
        
        # Technical expertise detection
        assert len(technical_experts) >= 1
        top_expert = technical_experts[0]
        assert top_expert["expert"] in ["Bob Smith", "Carol Davis"]  # These users gave technical advice
        assert top_expert["avg_technical_score"] > 0.5
        
        # Semantic search quality
        assert len(similar_discussions) >= 3
        
        # Verify semantic relevance
        ml_relevant_count = sum(1 for result in similar_discussions 
                              if any(keyword in result.payload.get("topic_keywords", []) 
                                   for keyword in ["machine", "learning", "scikit", "classification"]))
        assert ml_relevant_count >= 2
        
        # Cross-database relationship integrity
        with patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=mock_neo4j_read):
            relationship_integrity = neo4j_client.read_query(
                """
                MATCH (p:Person)-[:SENT]->(m:Message)
                RETURN count(DISTINCT p) as unique_persons,
                       count(DISTINCT m) as unique_messages,
                       count(*) as total_relationships
                """
            )
            
            integrity_result = relationship_integrity[0]
            assert integrity_result["unique_persons"] == 3  # Alice, Bob, Carol
            assert integrity_result["unique_messages"] == 6  # 6 messages
            assert integrity_result["total_relationships"] == 6  # Each message has one author
        
        # Clean up
        sample_telegram_html.unlink()
    
    def test_cross_database_data_lineage(self, container_manager, sample_telegram_html):
        """Test data lineage tracking across Neo4j and Qdrant databases."""
        # Arrange
        neo4j_driver = container_manager.get_neo4j_client()
        qdrant_client = container_manager.get_qdrant_client()
        parsing_service = TelegramParsingService()
        helpers = PipelineTestHelpers()
        
        collection_name = "test_data_lineage"
        qdrant_client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=768, distance=Distance.COSINE)
        )
        
        # Mock database operations
        def mock_neo4j_ops(query: str, params: Dict[str, Any] = None):
            with neo4j_driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
        
        # Act - Set up data pipeline with lineage tracking
        with patch('mcp__neo4j_database.write_neo4j_cypher', side_effect=mock_neo4j_ops), \
             patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=mock_neo4j_ops):
            
            neo4j_client = Neo4jClient("bolt://localhost:7687", "neo4j", "password")
            parsing_result = parsing_service.parse_html_file(sample_telegram_html)
            
            # Create data lineage tracking in Neo4j
            for message in parsing_result.messages:
                # Create message with lineage metadata
                neo4j_client.write_query(
                    """
                    CREATE (m:Message {
                        id: $id,
                        content: $content,
                        author: $author,
                        source_file: $source_file,
                        processed_at: datetime(),
                        pipeline_stage: 'neo4j_storage'
                    }) RETURN m
                    """,
                    {
                        "id": message.id,
                        "content": message.content,
                        "author": message.author,
                        "source_file": "sample_telegram_html"
                    }
                )
            
            # Store in Qdrant with cross-references
            message_vectors = []
            for message in parsing_result.messages:
                embedding = helpers.generate_semantic_embedding(message.content)
                
                message_vectors.append({
                    "id": message.id,
                    "vector": embedding,
                    "payload": {
                        "neo4j_message_id": message.id,  # Cross-reference
                        "content": message.content[:200],
                        "author": message.author,
                        "source_pipeline": "telegram_html_parser",
                        "storage_timestamp": int(time.time()),
                        "pipeline_stage": "vector_storage"
                    }
                })
            
            qdrant_client.upsert(collection_name=collection_name, points=message_vectors)
            time.sleep(1)
        
        # Assert - Verify data lineage integrity
        with patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=mock_neo4j_ops):
            
            # Verify all messages have lineage data in Neo4j
            lineage_check = neo4j_client.read_query(
                """
                MATCH (m:Message) 
                WHERE m.source_file IS NOT NULL AND m.pipeline_stage IS NOT NULL
                RETURN count(m) as messages_with_lineage
                """
            )
            assert lineage_check[0]["messages_with_lineage"] == 6
            
            # Test cross-database lineage validation
            neo4j_messages = neo4j_client.read_query(
                "MATCH (m:Message) RETURN m.id as id, m.author as author ORDER BY m.id"
            )
            
            # Verify corresponding vectors exist in Qdrant
            for neo4j_msg in neo4j_messages:
                qdrant_search = qdrant_client.search(
                    collection_name=collection_name,
                    query_vector=helpers.generate_semantic_embedding("search"),
                    query_filter={
                        "must": [
                            {"key": "neo4j_message_id", "match": {"value": neo4j_msg["id"]}}
                        ]
                    },
                    limit=1
                )
                
                assert len(qdrant_search) == 1
                assert qdrant_search[0].payload["neo4j_message_id"] == neo4j_msg["id"]
                assert qdrant_search[0].payload["author"] == neo4j_msg["author"]
            
            # Verify pipeline stage tracking
            qdrant_vectors = qdrant_client.search(
                collection_name=collection_name,
                query_vector=helpers.generate_semantic_embedding("pipeline"),
                limit=10
            )
            
            for vector in qdrant_vectors:
                assert vector.payload["pipeline_stage"] == "vector_storage"
                assert vector.payload["source_pipeline"] == "telegram_html_parser"
                assert "storage_timestamp" in vector.payload
        
        # Clean up
        sample_telegram_html.unlink()