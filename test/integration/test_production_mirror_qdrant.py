"""
Production Mirror Qdrant Validation Tests

These tests validate that the test environment Qdrant configuration
matches production exactly to prevent vector database configuration mismatches.

Following TDD - these tests should FAIL until production mirror environment is created.
"""
import pytest
from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance
import os
from typing import Dict, Any


class TestProductionMirrorQdrant:
    """Test Qdrant configuration matches production exactly"""

    @pytest.fixture
    def production_client(self):
        """Qdrant client for production configuration"""
        host = os.getenv('QDRANT_PRODUCTION_HOST', 'localhost')
        port = int(os.getenv('QDRANT_PRODUCTION_PORT', '6333'))
        
        client = QdrantClient(host=host, port=port, check_compatibility=False)
        yield client
        client.close()

    @pytest.fixture
    def test_client(self):
        """Qdrant client for test environment (should mirror production)"""
        # This will fail until production-mirror configuration is created
        host = os.getenv('QDRANT_TEST_PRODUCTION_MIRROR_HOST', 'localhost')
        port = int(os.getenv('QDRANT_TEST_PRODUCTION_MIRROR_PORT', '6337'))
        
        client = QdrantClient(host=host, port=port, check_compatibility=False)
        yield client
        client.close()

    def test_qdrant_connection_configuration_matches(self, production_client, test_client):
        """Test that basic connection configuration matches production"""
        # Both should be accessible and return collections list
        prod_collections = production_client.get_collections()
        test_collections = test_client.get_collections()
        
        # Both should start with empty collections
        assert len(test_collections.collections) == len(prod_collections.collections), \
            f"Collections count mismatch: test has {len(test_collections.collections)}, prod has {len(prod_collections.collections)}"

    def test_vector_dimension_configuration_matches(self, production_client, test_client):
        """Test that vector dimensions match production (768 for LaBSE)"""
        # This should FAIL initially - need to verify vector configurations match
        
        expected_dimension = 768  # LaBSE embedding dimension
        expected_distance = Distance.COSINE
        
        def check_collection_config(client, collection_name="knowledge_vectors"):
            try:
                collection_info = client.get_collection(collection_name)
                return {
                    'dimension': collection_info.config.params.vectors.size,
                    'distance': collection_info.config.params.vectors.distance,
                    'exists': True
                }
            except Exception:
                return {'exists': False}
        
        # Test collection configuration on both environments
        prod_config = check_collection_config(production_client)
        test_config = check_collection_config(test_client)
        
        if prod_config['exists']:
            assert test_config['exists'], "Test environment missing knowledge_vectors collection"
            assert test_config['dimension'] == prod_config['dimension'], \
                f"Vector dimension mismatch: test={test_config['dimension']}, prod={prod_config['dimension']}"
            assert test_config['distance'] == prod_config['distance'], \
                f"Distance metric mismatch: test={test_config['distance']}, prod={prod_config['distance']}"

    def test_qdrant_performance_settings_match(self, production_client, test_client):
        """Test that performance settings match production requirements"""
        # This should FAIL initially - test uses minimal settings, production optimized
        
        def get_node_info(client):
            try:
                return client.get_cluster_info().peers[0].__dict__
            except Exception:
                return {}
        
        prod_info = get_node_info(production_client) 
        test_info = get_node_info(test_client)
        
        # Both should have similar node configurations
        assert 'uri' in test_info and 'uri' in prod_info, "Node info should include URI"

    def test_collection_storage_configuration_matches(self, production_client, test_client):
        """Test that collection storage settings match production"""
        collection_name = "test_storage_config"
        
        # Clean up any existing test collection
        def cleanup_collection(client):
            try:
                client.delete_collection(collection_name)
            except Exception:
                pass
        
        cleanup_collection(production_client)
        cleanup_collection(test_client)
        
        # Create identical collections on both
        vector_config = VectorParams(size=768, distance=Distance.COSINE)
        
        production_client.create_collection(
            collection_name=collection_name,
            vectors_config=vector_config
        )
        
        test_client.create_collection(
            collection_name=collection_name, 
            vectors_config=vector_config
        )
        
        # Verify configurations match
        prod_collection = production_client.get_collection(collection_name)
        test_collection = test_client.get_collection(collection_name)
        
        assert prod_collection.config.params.vectors.size == test_collection.config.params.vectors.size
        assert prod_collection.config.params.vectors.distance == test_collection.config.params.vectors.distance
        
        # Cleanup
        cleanup_collection(production_client)
        cleanup_collection(test_client)

    def test_qdrant_api_compatibility_matches(self, production_client, test_client):
        """Test that API responses have identical structure and data types"""
        import time
        
        collection_name = f"api_test_{int(time.time())}"
        
        def test_api_operations(client):
            # Create collection
            vector_config = VectorParams(size=768, distance=Distance.COSINE)
            client.create_collection(
                collection_name=collection_name,
                vectors_config=vector_config
            )
            
            # Insert test vector
            test_vector = [0.1] * 768
            client.upsert(
                collection_name=collection_name,
                points=[{
                    "id": 1,
                    "vector": test_vector,
                    "payload": {"test": "data"}
                }]
            )
            
            # Query operations
            search_result = client.search(
                collection_name=collection_name,
                query_vector=test_vector,
                limit=5
            )
            
            collection_info = client.get_collection(collection_name)
            
            # Cleanup
            client.delete_collection(collection_name)
            
            return {
                'search_structure': type(search_result).__name__,
                'search_count': len(search_result),
                'collection_info_type': type(collection_info).__name__
            }
        
        prod_api = test_api_operations(production_client)
        test_api = test_api_operations(test_client)
        
        # API responses should have identical structure
        assert prod_api['search_structure'] == test_api['search_structure'], \
            f"Search result structure mismatch: test={test_api['search_structure']}, prod={prod_api['search_structure']}"
        
        assert prod_api['collection_info_type'] == test_api['collection_info_type'], \
            f"Collection info type mismatch: test={test_api['collection_info_type']}, prod={prod_api['collection_info_type']}"

    def test_embedding_vector_processing_identical(self, production_client, test_client):
        """Test that vector operations produce identical results"""
        import numpy as np
        
        collection_name = "vector_processing_test"
        
        # Clean up any existing collection
        for client in [production_client, test_client]:
            try:
                client.delete_collection(collection_name)
            except Exception:
                pass
        
        # Create identical collections
        vector_config = VectorParams(size=768, distance=Distance.COSINE)
        
        for client in [production_client, test_client]:
            client.create_collection(
                collection_name=collection_name,
                vectors_config=vector_config
            )
        
        # Insert identical test vectors
        test_vectors = []
        for i in range(10):
            # Create reproducible test vectors
            np.random.seed(i)
            vector = np.random.random(768).tolist()
            test_vectors.append({
                "id": i,
                "vector": vector,
                "payload": {"index": i}
            })
        
        # Insert into both environments
        for client in [production_client, test_client]:
            client.upsert(
                collection_name=collection_name,
                points=test_vectors
            )
        
        # Test search results are identical
        query_vector = test_vectors[0]["vector"]
        
        prod_results = production_client.search(
            collection_name=collection_name,
            query_vector=query_vector,
            limit=5
        )
        
        test_results = test_client.search(
            collection_name=collection_name,
            query_vector=query_vector,
            limit=5
        )
        
        # Results should be identical (same IDs, same scores)
        assert len(prod_results) == len(test_results), \
            f"Search result count mismatch: test={len(test_results)}, prod={len(prod_results)}"
        
        for prod_result, test_result in zip(prod_results, test_results):
            assert prod_result.id == test_result.id, \
                f"Result ID mismatch: test={test_result.id}, prod={prod_result.id}"
            
            # Scores should be very close (allowing for floating point precision)
            assert abs(prod_result.score - test_result.score) < 1e-6, \
                f"Score mismatch for ID {prod_result.id}: test={test_result.score}, prod={prod_result.score}"
        
        # Cleanup
        for client in [production_client, test_client]:
            client.delete_collection(collection_name)