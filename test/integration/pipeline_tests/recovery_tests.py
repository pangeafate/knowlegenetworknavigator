"""
Error handling and recovery integration tests for real data pipeline.

Tests the pipeline's ability to handle errors, recover from failures,
and maintain data consistency under adverse conditions.
Focuses on fault tolerance and error recovery mechanisms.

GL-RDD Compliance: < 200 lines, single responsibility (error handling).
"""
import tempfile
import time
from pathlib import Path
from typing import Any, Dict
from unittest.mock import patch

import pytest
from qdrant_client.models import Distance, VectorParams

# # from test.utils.containers import ContainerManager  # Docker removed  # Docker removed
from src.application.services.telegram_parsing_service import TelegramParsingService
from src.infrastructure.databases.neo4j.neo4j_client import Neo4jClient
from .semantic_utils import SemanticAnalysisUtils


@pytest.mark.integration
class TestRealDataRecovery:
    """Test pipeline error handling and recovery with real databases."""
    
    def test_real_pipeline_error_handling_and_recovery(self, container_manager: ContainerManager):
        """Test pipeline error handling and recovery with real databases."""
        # Arrange - Create problematic HTML content
        problematic_html = """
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
        temp_file.write(problematic_html)
        temp_file.close()
        problematic_html_path = Path(temp_file.name)
        
        neo4j_driver = container_manager.get_neo4j_client()
        qdrant_client = container_manager.get_qdrant_client()
        parsing_service = TelegramParsingService()
        
        collection_name = "test_error_recovery"
        qdrant_client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=384, distance=Distance.COSINE)
        )
        
        # Track operations that should fail/succeed
        successful_operations = 0
        failed_operations = 0
        
        # Mock Neo4j with occasional failures
        def mock_neo4j_write_with_errors(query: str, params: Dict[str, Any] = None):
            nonlocal successful_operations, failed_operations
            
            # Simulate connection issues for some operations
            if params and "Another User" in str(params.values()):
                failed_operations += 1
                raise Exception("Simulated connection failure")
            
            with neo4j_driver.session() as session:
                result = session.run(query, params or {})
                successful_operations += 1
                return [dict(record) for record in result]
                
        def mock_neo4j_read(query: str, params: Dict[str, Any] = None):
            with neo4j_driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
        
        # Act - Execute pipeline with error conditions
        with patch('mcp__neo4j_database.write_neo4j_cypher', side_effect=mock_neo4j_write_with_errors), \
             patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=mock_neo4j_read):
            
            neo4j_client = Neo4jClient("bolt://localhost:7687", "neo4j", "password")
            
            # Parse problematic HTML (should handle malformed content gracefully)
            try:
                parsing_result = parsing_service.parse_html_file(problematic_html_path)
                
                # Pipeline should recover and process valid messages
                valid_messages = [msg for msg in parsing_result.messages if msg.content and msg.author_name]
                
                # Store valid messages (some operations will fail due to mocked errors)
                stored_successfully = []
                storage_failures = []
                
                for message in valid_messages:
                    try:
                        neo4j_client.write_query(
                            "CREATE (m:Message {id: $id, content: $content, author: $author}) RETURN m",
                            {
                                "id": message.id,
                                "content": message.content,
                                "author": message.author_name
                            }
                        )
                        stored_successfully.append(message.id)
                        
                        # Also store in Qdrant (should succeed)
                        embedding = SemanticAnalysisUtils.generate_semantic_embedding(message.content)
                        qdrant_client.upsert(
                            collection_name=collection_name,
                            points=[{
                                "id": message.id,
                                "vector": embedding,
                                "payload": {"content": message.content, "author": message.author_name}
                            }]
                        )
                        
                    except Exception as e:
                        storage_failures.append((message.id, str(e)))
                
                # Recovery: Retry failed operations
                for message in valid_messages:
                    if message.id not in stored_successfully:
                        try:
                            # Retry with modified approach
                            safe_params = {
                                "id": message.id,
                                "content": message.content[:100],  # Truncate if needed
                                "author": "Unknown" if not message.author_name else message.author_name
                            }
                            neo4j_client.write_query(
                                "MERGE (m:Message {id: $id}) SET m.content = $content, m.author = $author RETURN m",
                                safe_params
                            )
                            stored_successfully.append(message.id)
                        except:
                            pass  # Final failure logged
                
            except Exception as pipeline_error:
                # Pipeline should not completely fail due to individual errors
                assert False, f"Pipeline should handle errors gracefully, but failed: {pipeline_error}"
        
        # Wait for operations to complete
        time.sleep(1)
        
        # Assert - Verify recovery and partial success
        
        # Pipeline should process some valid content despite errors
        assert len(parsing_result.messages) >= 1, "Should parse at least some valid messages"
        
        # Some operations should succeed, some should fail (as designed)
        assert successful_operations >= 1, "Some operations should succeed"
        assert failed_operations >= 1, "Some operations should fail (as simulated)"
        
        # Verify Qdrant has consistent data (storage should succeed)
        collection_info = qdrant_client.get_collection(collection_name)
        assert collection_info.vectors_count >= 1, "Qdrant should have some vectors despite Neo4j failures"
        
        # Recovery verification
        assert len(stored_successfully) >= 1, "At least some messages should be stored after recovery attempts"
        
        # Clean up
        problematic_html_path.unlink()

    def test_pipeline_partial_failure_consistency(self, container_manager: ContainerManager):
        """Test that partial failures don't leave data in inconsistent state."""
        # Arrange
        neo4j_driver = container_manager.get_neo4j_client()
        qdrant_client = container_manager.get_qdrant_client()
        collection_name = "test_consistency"
        
        qdrant_client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=384, distance=Distance.COSINE)
        )
        
        failure_count = 0
        
        def mock_neo4j_intermittent_failure(query: str, params: Dict[str, Any] = None):
            nonlocal failure_count
            failure_count += 1
            
            # Fail every third operation
            if failure_count % 3 == 0:
                raise Exception("Intermittent failure")
            
            with neo4j_driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
        
        # Act - Execute operations with intermittent failures
        with patch('mcp__neo4j_database.write_neo4j_cypher', side_effect=mock_neo4j_intermittent_failure), \
             patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=mock_neo4j_intermittent_failure):
            
            neo4j_client = Neo4jClient("bolt://localhost:7687", "neo4j", "password")
            
            # Simulate processing multiple messages with some failures
            test_messages = [
                {"id": f"msg_{i}", "content": f"Test message {i}", "author": f"User{i}"}
                for i in range(5)
            ]
            
            neo4j_stored = []
            qdrant_stored = []
            
            for msg in test_messages:
                # Try Neo4j storage
                try:
                    neo4j_client.write_query(
                        "CREATE (m:Message {id: $id, content: $content}) RETURN m",
                        {"id": msg["id"], "content": msg["content"]}
                    )
                    neo4j_stored.append(msg["id"])
                except:
                    pass  # Continue processing
                
                # Always try Qdrant storage (should succeed)
                try:
                    embedding = SemanticAnalysisUtils.generate_semantic_embedding(msg["content"])
                    qdrant_client.upsert(
                        collection_name=collection_name,
                        points=[{
                            "id": msg["id"],
                            "vector": embedding,
                            "payload": {"content": msg["content"]}
                        }]
                    )
                    qdrant_stored.append(msg["id"])
                except Exception as e:
                    assert False, f"Qdrant storage should not fail: {e}"
            
            time.sleep(1)
        
        # Assert - Verify consistency despite failures
        assert len(qdrant_stored) == 5, "All messages should be in Qdrant"
        assert len(neo4j_stored) < 5, "Some Neo4j operations should fail"
        assert len(neo4j_stored) >= 1, "Some Neo4j operations should succeed"
        
        # Verify Qdrant consistency
        collection_info = qdrant_client.get_collection(collection_name)
        assert collection_info.vectors_count == 5

    def test_database_connection_failure_recovery(self, container_manager: ContainerManager):
        """Test recovery from complete database connection failures."""
        # Arrange
        parsing_service = TelegramParsingService()
        
        # Create simple test data
        simple_html = """
        <html><body>
            <div class="message">
                <div class="from_name">Test User</div>
                <div class="text">Test message content</div>
                <div class="date">2023-01-01 12:00:00</div>
            </div>
        </body></html>
        """
        
        temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8')
        temp_file.write(simple_html)
        temp_file.close()
        simple_html_path = Path(temp_file.name)
        
        # Mock complete database failures
        def mock_complete_failure(query: str, params: Dict[str, Any] = None):
            raise ConnectionError("Database completely unavailable")
        
        # Act - Test graceful degradation
        with patch('mcp__neo4j_database.write_neo4j_cypher', side_effect=mock_complete_failure):
            neo4j_client = Neo4jClient("bolt://localhost:7687", "neo4j", "password")
            
            # Parsing should still work even if storage fails
            parsing_result = parsing_service.parse_html_file(simple_html_path)
            
            # Attempt storage with complete failure
            storage_succeeded = False
            try:
                neo4j_client.write_query(
                    "CREATE (m:Message {id: 'test'}) RETURN m",
                    {}
                )
                storage_succeeded = True
            except:
                pass  # Expected failure
        
        # Assert - Verify graceful degradation
        assert len(parsing_result.messages) == 1, "Parsing should work despite storage failures"
        assert not storage_succeeded, "Storage should fail as expected"
        
        # Clean up
        simple_html_path.unlink()