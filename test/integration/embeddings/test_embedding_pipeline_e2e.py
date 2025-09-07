"""
End-to-end integration tests for the complete embedding pipeline.

Tests the full SP_003 embedding pipeline from data parsing through vector
storage and semantic search. Split from the original monolithic test file
to comply with GL-RDD 150-line limit.
"""

import pytest
import logging
import time

# Fixtures are imported from conftest.py automatically

logger = logging.getLogger(__name__)


class TestEmbeddingPipelineE2E:
    """End-to-end tests for the complete embedding pipeline."""

    def test_end_to_end_pipeline(self, embedding_pipeline_components, parsed_sample_data):
        """Test complete end-to-end embedding pipeline."""
        components = embedding_pipeline_components
        data = parsed_sample_data
        test_collection = "test_e2e_pipeline"
        
        # Setup collection
        if components['collection_manager'].collection_exists(test_collection):
            components['collection_manager'].delete_collection(test_collection)
        
        from src.infrastructure.databases.qdrant.collection_manager import CollectionSchema
        schema = CollectionSchema(
            name=test_collection,
            vector_size=768,
            distance="Cosine",
            payload_schema={"content_type": "str", "source_id": "str"}
        )
        components['collection_manager'].create_collection(schema)
        
        try:
            # Take subset of data for comprehensive test
            test_messages = data['messages'][:30]
            test_persons = data['persons'][:5]  # Limit persons for focused testing
            test_sessions = data['sessions'][:3]
            
            logger.info(f"Testing E2E pipeline with {len(test_messages)} messages, {len(test_persons)} persons")
            
            # Step 1: Generate all embeddings
            start_time = time.time()
            embedding_result = components['embedding_service'].generate_all_embeddings(
                messages=test_messages,
                persons=test_persons,
                sessions=test_sessions
            )
            generation_time = time.time() - start_time
            
            assert embedding_result.message_embeddings is not None
            assert len(embedding_result.message_embeddings) == len(test_messages)
            assert embedding_result.person_profiles is not None
            assert len(embedding_result.person_profiles) > 0
            assert embedding_result.quality_report is not None
            assert embedding_result.quality_report.quality_score > 0
            
            # Step 2: Store message embeddings in Qdrant
            from src.infrastructure.databases.qdrant.vector_models import VectorRecord, VectorPayload
            
            vector_records = []
            for emb in embedding_result.message_embeddings:
                payload = VectorPayload(
                    content_type="message_embedding",
                    source_id=emb.message_id,
                    metadata={
                        "preprocessed_text": emb.preprocessed_text[:100],  # Truncate for storage
                        "original_length": len(emb.original_text)
                    }
                )
                
                vector_records.append(VectorRecord(
                    id=f"msg_{emb.message_id}",
                    vector=emb.vector,
                    payload=payload
                ))
            
            storage_start = time.time()
            components['vector_repository'].upsert_batch_vectors(
                test_collection, vector_records
            )
            storage_time = time.time() - storage_start
            
            # Step 3: Store person profile embeddings
            profile_records = []
            for profile in embedding_result.person_profiles:
                payload = VectorPayload(
                    content_type="person_profile",
                    source_id=profile.person_id,
                    metadata={
                        "embedding_count": profile.embedding_count,
                        "profile_type": "aggregated"
                    }
                )
                
                profile_records.append(VectorRecord(
                    id=f"profile_{profile.person_id}",
                    vector=profile.aggregated_embedding,
                    payload=payload
                ))
            
            components['vector_repository'].upsert_batch_vectors(
                test_collection, profile_records
            )
            
            # Step 4: Test semantic search
            search_queries = [
                "hello world",
                "how are you",
                "thank you very much"
            ]
            
            search_results = []
            for query in search_queries:
                query_vector = components['encoder'].encode(query)
                results = components['vector_repository'].search_vectors(
                    collection_name=test_collection,
                    query_vector=query_vector.tolist(),
                    top_k=5,
                    score_threshold=0.1
                )
                search_results.extend(results)
            
            # Validate results
            total_vectors = len(vector_records) + len(profile_records)
            stored_count = components['vector_repository'].count_vectors(test_collection)
            assert stored_count == total_vectors
            
            # Performance metrics
            total_time = generation_time + storage_time
            messages_per_second = len(test_messages) / generation_time
            vectors_per_second = total_vectors / storage_time
            
            logger.info("=== END-TO-END PIPELINE RESULTS ===")
            logger.info(f"Messages processed: {len(test_messages)}")
            logger.info(f"Persons profiled: {len(embedding_result.person_profiles)}")
            logger.info(f"Total vectors stored: {total_vectors}")
            logger.info(f"Generation time: {generation_time:.2f}s ({messages_per_second:.1f} msg/s)")
            logger.info(f"Storage time: {storage_time:.2f}s ({vectors_per_second:.1f} vectors/s)")
            logger.info(f"Total pipeline time: {total_time:.2f}s")
            logger.info(f"Quality score: {embedding_result.quality_report.quality_score:.3f}")
            logger.info(f"Search queries executed: {len(search_queries)}")
            logger.info(f"Search results found: {len(search_results)}")
            
            # Assertions for success criteria
            assert generation_time < 60.0, "Generation should complete within 60 seconds"
            assert storage_time < 30.0, "Storage should complete within 30 seconds"  
            assert embedding_result.quality_report.quality_score > 0.5, "Quality should be decent"
            assert len(search_results) > 0, "Search should return results"
            assert messages_per_second > 0.5, "Should process at least 0.5 messages per second"
            
        finally:
            # Cleanup
            components['collection_manager'].delete_collection(test_collection)


if __name__ == "__main__":
    """Run E2E tests manually."""
    logging.basicConfig(level=logging.INFO)
    pytest.main([__file__, "-v", "-s"])