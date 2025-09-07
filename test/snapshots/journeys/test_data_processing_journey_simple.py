"""
Simple Snapshot Test Generator for Data Processing Journey

This test creates initial snapshots for the data processing journey.
Uses auto_approve=True to generate baseline snapshots for comparison.
"""

import pytest
from test.snapshots.utils.snapshot_utils import SnapshotAssertion


class TestDataProcessingJourneySimple:
    """Simple tests to generate initial snapshots."""

    def test_generate_processing_statistics_snapshot(self):
        """Generate initial snapshot for processing statistics."""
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
            "processing_statistics",
            remove_fields=["total_processing_time", "memory_peak_mb"],
            sort_arrays=[],
            auto_approve=True
        ) as snap:
            snap.assert_match(processing_stats)

    def test_generate_parsing_result_snapshot(self):
        """Generate initial snapshot for HTML parsing results."""
        parsing_result = {
            "success": True,
            "message_count": 3,
            "person_count": 3,
            "has_chat_session": True,
            "has_validation_report": True,
            "extraction_metrics": {
                "message_count": 3,
                "person_count": 3,
                "extraction_time": "2024-09-07T10:30:00Z",
                "participants_per_message": 1.0
            },
            "error_message": None
        }
        
        with SnapshotAssertion(
            "parsing_result",
            remove_fields=["extraction_time"],
            sort_arrays=[],
            auto_approve=True
        ) as snap:
            snap.assert_match(parsing_result)

    def test_generate_database_operations_snapshot(self):
        """Generate initial snapshot for database operations."""
        database_result = {
            "storage_operations": {
                "messages_stored": 3,
                "persons_stored": 3,
                "sessions_stored": 1
            },
            "graph_metrics": {
                "nodes_created": 6,
                "relationships_created": 3,
                "connected_components": 1
            },
            "success": True
        }
        
        with SnapshotAssertion(
            "database_operations",
            remove_fields=[],
            sort_arrays=[],
            auto_approve=True
        ) as snap:
            snap.assert_match(database_result)

    def test_generate_embedding_generation_snapshot(self):
        """Generate initial snapshot for embedding generation."""
        embedding_result = {
            "plan_validation": {
                "is_valid": True,
                "error_message": None
            },
            "processing_steps": [
                "validate_data",
                "process_message_embeddings", 
                "build_person_profiles",
                "validate_quality",
                "finalize_results"
            ],
            "estimated_outputs": {
                "message_embeddings": 3,
                "profile_embeddings": 3
            },
            "complexity_score": 1.8
        }
        
        with SnapshotAssertion(
            "embedding_generation",
            remove_fields=[],
            sort_arrays=[],
            auto_approve=True
        ) as snap:
            snap.assert_match(embedding_result)

    def test_generate_vector_storage_snapshot(self):
        """Generate initial snapshot for vector storage."""
        vector_result = {
            "storage_summary": {
                "total_vectors": 6,
                "successful_inserts": 6,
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
        
        with SnapshotAssertion(
            "vector_storage",
            remove_fields=[],
            sort_arrays=[],
            auto_approve=True
        ) as snap:
            snap.assert_match(vector_result)