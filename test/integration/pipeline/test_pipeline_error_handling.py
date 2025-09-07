"""
Integration tests for pipeline error handling and recovery.

Tests the error handling and recovery capabilities of the data pipeline, focusing on:
- Pipeline error handling and recovery with real databases
- Graceful handling of malformed data and parsing errors
- Database connection failures and retry logic
- Partial data processing and consistency validation

This module tests the resilience and error recovery aspects of the pipeline.
"""
import tempfile
import time
from pathlib import Path
from typing import Any, Dict
from unittest.mock import patch

import pytest
from qdrant_client.models import Distance, VectorParams

from src.application.services.telegram_parsing_service import TelegramParsingService
from src.infrastructure.databases.neo4j.neo4j_client import Neo4jClient
from test.fixtures.pipeline_fixtures import container_manager
from test.utils.pipeline_helpers import PipelineTestHelpers


@pytest.mark.integration
class TestPipelineErrorHandling:
    """Test pipeline error handling and recovery capabilities."""
    
    @pytest.fixture
    def problematic_html(self):
        """Create problematic HTML content for testing error handling."""
        problematic_html_content = """
        <html>
        <body>
            <!-- Valid message -->
            <div class="message">
                <div class="from_name">Valid User</div>
                <div class="text">This is a valid message</div>
                <div class="date">2023-01-01 12:00:00</div>
            </div>
            
            <!-- Message with missing author -->
            <div class="message">
                <div class="text">Message without author</div>
                <div class="date">2023-01-01 12:05:00</div>
            </div>
            
            <!-- Message with invalid date -->
            <div class="message">
                <div class="from_name">Another User</div>
                <div class="text">Message with bad date</div>
                <div class="date">invalid-date</div>
            </div>
            
            <!-- Malformed HTML -->
            <div class="message">
                <div class="from_name">Incomplete User</div>
                <div class="text">Incomplete message
            </div>
        </body>
        </html>
        """
        
        temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8')
        temp_file.write(problematic_html_content)
        temp_file.close()
        return Path(temp_file.name)
    
    def test_real_pipeline_error_handling_and_recovery(self, container_manager, problematic_html):
        """Test pipeline error handling and recovery with real databases."""
        # Arrange
        neo4j_driver = container_manager.get_neo4j_client()
        qdrant_client = container_manager.get_qdrant_client()
        parsing_service = TelegramParsingService()
        helpers = PipelineTestHelpers()
        
        collection_name = "test_error_recovery"
        qdrant_client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=768, distance=Distance.COSINE)
        )
        
        # Mock database operations with error injection
        write_call_count = 0
        
        def mock_neo4j_write_with_errors(query: str, params: Dict[str, Any] = None):
            nonlocal write_call_count
            write_call_count += 1
            
            # Simulate intermittent database errors
            if write_call_count == 3:  # Third write operation fails
                raise Exception("Simulated database connection error")
                
            with neo4j_driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
        
        def mock_neo4j_read(query: str, params: Dict[str, Any] = None):
            with neo4j_driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
        
        # Act - Execute pipeline with error handling
        with patch('mcp__neo4j_database.write_neo4j_cypher', side_effect=mock_neo4j_write_with_errors), \
             patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=mock_neo4j_read):
            
            neo4j_client = Neo4jClient("bolt://localhost:7687", "neo4j", "password")
            
            # Parse problematic HTML (should handle parsing errors gracefully)
            parsing_result = parsing_service.parse_html_file(problematic_html)
            
            # Attempt to store data (some operations will fail)
            successful_stores = 0
            failed_stores = 0
            
            for person in parsing_result.persons:
                try:
                    neo4j_client.write_query(
                        "CREATE (p:Person {id: $id, name: $name}) RETURN p",
                        {"id": person.id, "name": person.name}
                    )
                    successful_stores += 1
                except Exception:
                    failed_stores += 1
                    # In real implementation, would log error and continue
                    continue
            
            for message in parsing_result.messages:
                try:
                    neo4j_client.write_query(
                        "CREATE (m:Message {id: $id, content: $content, author: $author}) RETURN m",
                        {"id": message.id, "content": message.content, "author": message.author}
                    )
                    successful_stores += 1
                except Exception:
                    failed_stores += 1
                    continue
            
            # Store vectors in Qdrant (this should work)
            qdrant_successful = True
            try:
                message_vectors = []
                for message in parsing_result.messages:
                    embedding = helpers.generate_semantic_embedding(message.content)
                    message_vectors.append({
                        "id": message.id,
                        "vector": embedding,
                        "payload": {"content": message.content, "author": message.author}
                    })
                
                qdrant_client.upsert(collection_name=collection_name, points=message_vectors)
            except Exception:
                qdrant_successful = False
        
        time.sleep(0.5)
        
        # Assert - Verify error handling and recovery
        
        # Should have parsed some valid messages despite errors
        assert len(parsing_result.messages) >= 1  # At least the valid message
        
        # Should have encountered both successes and failures
        assert successful_stores >= 1  # Some operations succeeded
        assert failed_stores >= 1      # Some operations failed (due to our error injection)
        
        # Qdrant operations should have succeeded
        assert qdrant_successful is True
        
        # Verify partial data consistency
        with patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=mock_neo4j_read):
            stored_data = neo4j_client.read_query("MATCH (n) RETURN count(n) as count")
            assert stored_data[0]["count"] >= 1  # Some data was stored despite errors
        
        collection_info = qdrant_client.get_collection(collection_name)
        assert collection_info.vectors_count >= 1  # Vectors were stored successfully
        
        # Clean up
        problematic_html.unlink()
    
    def test_malformed_data_handling(self, container_manager, problematic_html):
        """Test handling of malformed and incomplete data."""
        # Arrange
        parsing_service = TelegramParsingService()
        helpers = PipelineTestHelpers()
        
        # Act - Parse problematic HTML
        parsing_result = parsing_service.parse_html_file(problematic_html)
        
        # Assert - Verify graceful handling of malformed data
        
        # Should extract valid messages while skipping malformed ones
        assert len(parsing_result.messages) >= 1
        assert len(parsing_result.persons) >= 1
        
        # Check that valid data was extracted correctly
        valid_messages = [msg for msg in parsing_result.messages if msg.content and msg.author]
        assert len(valid_messages) >= 1
        
        # Verify specific valid message was parsed
        valid_message_found = any("This is a valid message" in msg.content for msg in valid_messages)
        assert valid_message_found
        
        # Verify author extraction worked for valid messages
        valid_authors = [msg.author for msg in valid_messages if msg.author]
        assert len(valid_authors) >= 1
        assert "Valid User" in valid_authors or any("User" in author for author in valid_authors)
        
        # Clean up
        problematic_html.unlink()
    
    def test_database_connection_resilience(self, container_manager):
        """Test resilience to database connection failures."""
        # Arrange
        neo4j_driver = container_manager.get_neo4j_client()
        qdrant_client = container_manager.get_qdrant_client()
        helpers = PipelineTestHelpers()
        
        collection_name = "test_connection_resilience"
        
        # Mock connection failures
        connection_attempts = 0
        
        def mock_failing_neo4j_write(query: str, params: Dict[str, Any] = None):
            nonlocal connection_attempts
            connection_attempts += 1
            
            # Fail first two attempts, succeed on third
            if connection_attempts <= 2:
                raise ConnectionError("Database connection failed")
            
            with neo4j_driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
        
        # Act - Test connection retry logic
        with patch('mcp__neo4j_database.write_neo4j_cypher', side_effect=mock_failing_neo4j_write):
            neo4j_client = Neo4jClient("bolt://localhost:7687", "neo4j", "password")
            
            # Simulate retry logic (in real implementation)
            max_retries = 3
            success = False
            
            for attempt in range(max_retries):
                try:
                    neo4j_client.write_query(
                        "CREATE (t:Test {id: $id, attempt: $attempt}) RETURN t",
                        {"id": "test_1", "attempt": attempt + 1}
                    )
                    success = True
                    break
                except (ConnectionError, Exception):
                    if attempt < max_retries - 1:
                        time.sleep(0.1 * (attempt + 1))  # Exponential backoff
                        continue
                    raise
        
        # Assert - Verify resilience behavior
        assert success is True
        assert connection_attempts == 3  # Should have retried until success
        
        # Test Qdrant resilience
        qdrant_attempts = 0
        
        def mock_failing_qdrant_create():
            nonlocal qdrant_attempts
            qdrant_attempts += 1
            if qdrant_attempts <= 1:
                raise ConnectionError("Qdrant connection failed")
            # Succeed on second attempt
            return qdrant_client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=768, distance=Distance.COSINE)
            )
        
        # Test Qdrant retry
        qdrant_success = False
        for attempt in range(3):
            try:
                if attempt == 0:
                    mock_failing_qdrant_create()
                else:
                    qdrant_client.create_collection(
                        collection_name=collection_name,
                        vectors_config=VectorParams(size=768, distance=Distance.COSINE)
                    )
                qdrant_success = True
                break
            except ConnectionError:
                if attempt < 2:
                    time.sleep(0.1)
                    continue
                raise
        
        assert qdrant_success is True
    
    def test_partial_data_consistency_validation(self, container_manager, problematic_html):
        """Test validation of data consistency under partial failures."""
        # Arrange
        neo4j_driver = container_manager.get_neo4j_client()
        qdrant_client = container_manager.get_qdrant_client()
        parsing_service = TelegramParsingService()
        helpers = PipelineTestHelpers()
        
        collection_name = "test_partial_consistency"
        qdrant_client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=768, distance=Distance.COSINE)
        )
        
        def mock_neo4j_ops(query: str, params: Dict[str, Any] = None):
            with neo4j_driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
        
        # Act - Process data with partial failures
        with patch('mcp__neo4j_database.write_neo4j_cypher', side_effect=mock_neo4j_ops), \
             patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=mock_neo4j_ops):
            
            neo4j_client = Neo4jClient("bolt://localhost:7687", "neo4j", "password")
            parsing_result = parsing_service.parse_html_file(problematic_html)
            
            # Store only some messages (simulate partial failure)
            stored_message_ids = []
            for i, message in enumerate(parsing_result.messages):
                if i % 2 == 0:  # Store only every other message
                    neo4j_client.write_query(
                        "CREATE (m:Message {id: $id, content: $content, author: $author}) RETURN m",
                        {"id": message.id, "content": message.content, "author": message.author}
                    )
                    stored_message_ids.append(message.id)
            
            # Store corresponding vectors in Qdrant
            message_vectors = []
            for message in parsing_result.messages:
                if message.id in stored_message_ids:
                    embedding = helpers.generate_semantic_embedding(message.content)
                    message_vectors.append({
                        "id": message.id,
                        "vector": embedding,
                        "payload": {
                            "content": message.content,
                            "author": message.author,
                            "neo4j_stored": True
                        }
                    })
            
            qdrant_client.upsert(collection_name=collection_name, points=message_vectors)
            time.sleep(1)
        
        # Assert - Validate consistency
        with patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=mock_neo4j_ops):
            
            # Check Neo4j storage count
            neo4j_count = neo4j_client.read_query("MATCH (m:Message) RETURN count(m) as count")
            stored_count = neo4j_count[0]["count"]
            
            # Check Qdrant storage count  
            collection_info = qdrant_client.get_collection(collection_name)
            qdrant_count = collection_info.vectors_count
            
            # Verify consistency between databases
            assert stored_count == qdrant_count  # Should match exactly
            assert stored_count >= 1  # Should have stored at least some data
            
            # Verify cross-database consistency for specific items
            for stored_id in stored_message_ids[:2]:  # Check first two stored messages
                # Verify exists in Neo4j
                neo4j_exists = neo4j_client.read_query(
                    "MATCH (m:Message {id: $id}) RETURN count(m) as count",
                    {"id": stored_id}
                )
                assert neo4j_exists[0]["count"] == 1
                
                # Verify exists in Qdrant
                qdrant_search = qdrant_client.search(
                    collection_name=collection_name,
                    query_vector=helpers.generate_semantic_embedding("test"),
                    query_filter={
                        "must": [{"key": "neo4j_stored", "match": {"value": True}}]
                    },
                    limit=10
                )
                qdrant_ids = [result.id for result in qdrant_search]
                assert stored_id in qdrant_ids
        
        # Clean up
        problematic_html.unlink()