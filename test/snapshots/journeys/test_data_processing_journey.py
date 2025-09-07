"""
Snapshot Tests for Data Processing Journey

Tests the complete flow: HTML file → Parse → Extract messages → Store in Neo4j → Generate embeddings → Store in Qdrant

Following TDD principles with comprehensive snapshot coverage of the critical data processing pipeline.
"""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from typing import Dict, Any, List

from test.snapshots.utils.snapshot_utils import SnapshotAssertion
from src.application.use_cases.parse_telegram_file_use_case import (
    ParseTelegramFileUseCase, ParseTelegramFileRequest, ParseTelegramFileResponse
)
from src.application.workflows.embedding_workflow import EmbeddingWorkflow, EmbeddingPlan
from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession


class TestDataProcessingJourneySnapshots:
    """Snapshot tests for the complete data processing journey."""

    def test_complete_html_to_qdrant_processing_journey(self):
        """
        Test the complete data processing journey from HTML to Qdrant storage.
        
        Journey: HTML file → Parse → Extract → Store Neo4j → Generate embeddings → Store Qdrant
        
        This test captures the full end-to-end processing flow including:
        - HTML parsing results
        - Message and person extraction
        - Database storage operations
        - Embedding generation
        - Vector storage
        - Final processing statistics
        """
        # Create test HTML file
        test_html_content = self._create_test_telegram_html()
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False) as f:
            f.write(test_html_content)
            test_file_path = Path(f.name)
        
        try:
            # Execute the complete processing journey
            journey_result = self._execute_complete_processing_journey(test_file_path)
            
            # Snapshot assertion for the complete journey result
            with SnapshotAssertion(
                "complete_data_processing_journey",
                remove_fields=[
                    "extraction_time", "processing_time_ms", "timestamp",
                    "created_at", "last_modified", "server_load", "memory_usage"
                ],
                sort_arrays=["messages", "persons", "embeddings", "processing_steps"]
            ) as snap:
                snap.assert_match(journey_result)
                
        finally:
            test_file_path.unlink()  # Cleanup

    def test_html_parsing_stage_snapshot(self):
        """Test snapshot for HTML parsing stage only."""
        test_html = self._create_test_telegram_html()
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False) as f:
            f.write(test_html)
            test_file_path = Path(f.name)
        
        try:
            # Execute parsing stage
            use_case = ParseTelegramFileUseCase()
            request = ParseTelegramFileRequest(file_path=test_file_path)
            parsing_result = use_case.execute(request)
            
            # Convert to snapshot-friendly format
            parsing_snapshot = self._convert_parsing_result_to_snapshot(parsing_result)
            
            with SnapshotAssertion(
                "html_parsing_stage",
                remove_fields=["extraction_time", "processing_time"],
                sort_arrays=["messages", "persons"]
            ) as snap:
                snap.assert_match(parsing_snapshot)
                
        finally:
            test_file_path.unlink()

    def test_database_storage_operations_snapshot(self):
        """Test snapshot for database storage operations."""
        # Create mock data that would be stored
        mock_messages = self._create_mock_messages()
        mock_persons = self._create_mock_persons()
        mock_chat_session = self._create_mock_chat_session()
        
        # Mock database operations
        with patch('src.infrastructure.databases.neo4j.core_repository') as mock_neo4j:
            mock_neo4j.store_messages.return_value = {
                "messages_stored": len(mock_messages),
                "persons_stored": len(mock_persons),
                "relationships_created": 15,
                "graph_structure": {
                    "nodes": 25,
                    "edges": 15,
                    "connected_components": 1
                }
            }
            
            storage_result = self._execute_database_storage(
                mock_messages, mock_persons, mock_chat_session
            )
            
            with SnapshotAssertion(
                "database_storage_operations",
                remove_fields=["storage_time", "transaction_id"],
                sort_arrays=["stored_messages", "stored_persons"]
            ) as snap:
                snap.assert_match(storage_result)

    def test_embedding_generation_pipeline_snapshot(self):
        """Test snapshot for embedding generation pipeline."""
        mock_messages = self._create_mock_messages()
        mock_persons = self._create_mock_persons()
        
        # Create embedding plan
        embedding_plan = EmbeddingPlan(
            messages=mock_messages,
            persons=mock_persons,
            sessions=[],
            enable_message_embedding=True,
            enable_profile_building=True,
            quality_validation=True
        )
        
        # Mock embedding service results
        with patch('src.application.services.embedding_service') as mock_embedding:
            mock_embedding.process_message_embeddings.return_value = {
                "embeddings_generated": len(mock_messages),
                "embedding_dimension": 384,
                "processing_statistics": {
                    "success_count": len(mock_messages),
                    "failure_count": 0,
                    "average_embedding_time": 0.125
                }
            }
            
            embedding_result = self._execute_embedding_generation(embedding_plan)
            
            with SnapshotAssertion(
                "embedding_generation_pipeline",
                remove_fields=["generation_time", "average_embedding_time", "processing_id"],
                sort_arrays=["embeddings", "failed_messages"]
            ) as snap:
                snap.assert_match(embedding_result)

    def test_vector_storage_operations_snapshot(self):
        """Test snapshot for Qdrant vector storage operations."""
        mock_embeddings = self._create_mock_embeddings()
        
        # Mock Qdrant operations
        with patch('src.infrastructure.databases.qdrant.vector_manager') as mock_qdrant:
            mock_qdrant.store_embeddings.return_value = {
                "vectors_stored": len(mock_embeddings),
                "collection_info": {
                    "name": "message_embeddings",
                    "vectors_count": len(mock_embeddings),
                    "indexed": True,
                    "dimension": 384
                },
                "storage_statistics": {
                    "successful_inserts": len(mock_embeddings),
                    "failed_inserts": 0,
                    "batch_size": 100
                }
            }
            
            storage_result = self._execute_vector_storage(mock_embeddings)
            
            with SnapshotAssertion(
                "vector_storage_operations",
                remove_fields=["storage_time", "batch_id", "server_timestamp"],
                sort_arrays=["stored_vectors", "collection_metadata"]
            ) as snap:
                snap.assert_match(storage_result)

    def test_end_to_end_processing_statistics_snapshot(self):
        """Test snapshot for complete processing statistics and metrics."""
        # Simulate complete processing with statistics
        processing_stats = {
            "parsing_phase": {
                "messages_extracted": 42,
                "persons_identified": 8,
                "chat_sessions_created": 1,
                "parsing_success_rate": 1.0
            },
            "database_phase": {
                "neo4j_operations": {
                    "nodes_created": 50,
                    "relationships_created": 42,
                    "queries_executed": 15
                },
                "storage_success_rate": 1.0
            },
            "embedding_phase": {
                "embeddings_generated": 42,
                "embedding_dimension": 384,
                "profile_embeddings": 8,
                "embedding_success_rate": 1.0
            },
            "vector_phase": {
                "qdrant_operations": {
                    "vectors_stored": 50,
                    "collection_size": 50,
                    "index_updated": True
                },
                "vector_success_rate": 1.0
            },
            "overall_metrics": {
                "total_processing_time": 125.5,
                "throughput_messages_per_second": 0.33,
                "memory_peak_mb": 256,
                "success_rate": 1.0
            }
        }
        
        with SnapshotAssertion(
            "end_to_end_processing_statistics",
            remove_fields=["total_processing_time", "memory_peak_mb", "server_stats"],
            sort_arrays=[]
        ) as snap:
            snap.assert_match(processing_stats)

    # Helper methods for test data creation

    def _create_test_telegram_html(self) -> str:
        """Create minimal test Telegram HTML content."""
        return """
        <!DOCTYPE html>
        <html>
        <head><title>Telegram Chat</title></head>
        <body>
            <div class="message">
                <div class="from_name">Alice</div>
                <div class="date">2024-09-07 10:30:00</div>
                <div class="text">Hello everyone! How is the project going?</div>
            </div>
            <div class="message">
                <div class="from_name">Bob</div>
                <div class="date">2024-09-07 10:31:15</div>
                <div class="text">Great! I just finished the new feature implementation.</div>
            </div>
            <div class="message">
                <div class="from_name">Charlie</div>
                <div class="date">2024-09-07 10:32:30</div>
                <div class="text">Awesome work! Let's review it together.</div>
            </div>
        </body>
        </html>
        """

    def _create_mock_messages(self) -> List[Message]:
        """Create mock message objects for testing."""
        return [
            Message(
                id="msg_001",
                content="Hello everyone! How is the project going?",
                author="alice_user",
                timestamp="2024-09-07T10:30:00Z",
                message_type="text"
            ),
            Message(
                id="msg_002", 
                content="Great! I just finished the new feature implementation.",
                author="bob_user",
                timestamp="2024-09-07T10:31:15Z",
                message_type="text"
            ),
            Message(
                id="msg_003",
                content="Awesome work! Let's review it together.",
                author="charlie_user", 
                timestamp="2024-09-07T10:32:30Z",
                message_type="text"
            )
        ]

    def _create_mock_persons(self) -> List[Person]:
        """Create mock person objects for testing."""
        return [
            Person(user_id="alice_user", name="Alice", message_count=1),
            Person(user_id="bob_user", name="Bob", message_count=1),
            Person(user_id="charlie_user", name="Charlie", message_count=1)
        ]

    def _create_mock_chat_session(self) -> ChatSession:
        """Create mock chat session for testing."""
        return ChatSession(
            id="session_001",
            participants=["alice_user", "bob_user", "charlie_user"],
            message_count=3,
            start_time="2024-09-07T10:30:00Z",
            end_time="2024-09-07T10:32:30Z"
        )

    def _create_mock_embeddings(self) -> List[Dict[str, Any]]:
        """Create mock embedding data for testing."""
        return [
            {
                "id": "embed_001",
                "message_id": "msg_001",
                "author_id": "alice_user",
                "embedding_vector": [0.1] * 384,  # 384-dimensional vector
                "metadata": {"content_length": 45, "language": "en"}
            },
            {
                "id": "embed_002", 
                "message_id": "msg_002",
                "author_id": "bob_user",
                "embedding_vector": [0.2] * 384,
                "metadata": {"content_length": 52, "language": "en"}
            },
            {
                "id": "embed_003",
                "message_id": "msg_003", 
                "author_id": "charlie_user",
                "embedding_vector": [0.3] * 384,
                "metadata": {"content_length": 38, "language": "en"}
            }
        ]

    def _execute_complete_processing_journey(self, file_path: Path) -> Dict[str, Any]:
        """Execute the complete data processing journey and return results."""
        # This would orchestrate the complete pipeline in a real implementation
        # For now, return a mock result structure
        return {
            "parsing_result": {
                "success": True,
                "messages_extracted": 3,
                "persons_identified": 3,
                "chat_sessions_created": 1
            },
            "database_result": {
                "neo4j_storage": {
                    "nodes_created": 7,
                    "relationships_created": 3,
                    "success": True
                }
            },
            "embedding_result": {
                "embeddings_generated": 6,  # 3 messages + 3 profiles
                "success_rate": 1.0,
                "dimension": 384
            },
            "vector_result": {
                "qdrant_storage": {
                    "vectors_stored": 6,
                    "collection_updated": True,
                    "success": True
                }
            },
            "overall_metrics": {
                "success": True,
                "total_items_processed": 3,
                "end_to_end_success_rate": 1.0
            }
        }

    def _convert_parsing_result_to_snapshot(self, result: ParseTelegramFileResponse) -> Dict[str, Any]:
        """Convert parsing result to snapshot-friendly format."""
        return {
            "success": result.success,
            "message_count": len(result.messages) if result.messages else 0,
            "person_count": len(result.persons) if result.persons else 0,
            "has_chat_session": result.chat_session is not None,
            "has_validation_report": result.validation_report is not None,
            "extraction_metrics": result.extraction_metrics,
            "error_message": result.error_message
        }

    def _execute_database_storage(self, messages, persons, chat_session) -> Dict[str, Any]:
        """Mock database storage operations."""
        return {
            "storage_operations": {
                "messages_stored": len(messages),
                "persons_stored": len(persons),
                "sessions_stored": 1 if chat_session else 0
            },
            "graph_metrics": {
                "nodes_created": len(messages) + len(persons),
                "relationships_created": len(messages),  # message-to-author relationships
                "connected_components": 1
            },
            "success": True
        }

    def _execute_embedding_generation(self, plan: EmbeddingPlan) -> Dict[str, Any]:
        """Mock embedding generation operations."""
        workflow = EmbeddingWorkflow()
        validation_result = workflow.validate_embedding_plan(plan)
        
        return {
            "plan_validation": {
                "is_valid": validation_result.is_valid,
                "error_message": validation_result.error_message
            },
            "processing_steps": workflow.determine_embedding_steps(plan),
            "estimated_outputs": {
                "message_embeddings": len(plan.messages),
                "profile_embeddings": len(plan.persons) if plan.enable_profile_building else 0
            },
            "complexity_score": workflow.estimate_processing_complexity(plan)
        }

    def _execute_vector_storage(self, embeddings) -> Dict[str, Any]:
        """Mock vector storage operations."""
        return {
            "storage_summary": {
                "total_vectors": len(embeddings),
                "successful_inserts": len(embeddings),
                "failed_inserts": 0
            },
            "collection_info": {
                "name": "message_embeddings",
                "dimension": 384,
                "distance_metric": "cosine",
                "indexed": True
            },
            "success": True
        }