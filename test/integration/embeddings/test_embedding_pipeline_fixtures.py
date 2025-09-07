"""
Shared fixtures for embedding pipeline integration tests.

This module contains all shared fixtures and setup code for the SP_003 
embedding pipeline integration tests. Split from the original monolithic
test file to comply with GL-RDD 150-line limit.
"""

import pytest
import logging
from pathlib import Path
from typing import Dict, Any

from src.application.services.telegram_parsing_service import TelegramParsingService
from src.application.services.embedding_service import EmbeddingService
from src.infrastructure.parsers.telegram_html_parser import TelegramHTMLParser
from src.infrastructure.embeddings.labse_encoder import LaBSEEncoder
from src.infrastructure.embeddings.generators.message_embedder import MessageEmbedder
from src.infrastructure.embeddings.generators.profile_builder import ProfileBuilder
from src.infrastructure.databases.qdrant.qdrant_client import QdrantClient
from src.infrastructure.databases.qdrant.vector_repository import VectorRepository
from src.infrastructure.databases.qdrant.collection_manager import CollectionManager

logger = logging.getLogger(__name__)


@pytest.fixture(scope="session")
def sample_html_file():
    """Get path to sample HTML file for testing."""
    html_data_path = Path(__file__).parent.parent.parent.parent / "HTML_DATA" / "messages.html"
    if not html_data_path.exists():
        pytest.skip("Sample HTML file not found")
    return html_data_path


@pytest.fixture(scope="session")
def labse_encoder():
    """Create LaBSE encoder instance for testing."""
    encoder = LaBSEEncoder()
    yield encoder
    encoder.cleanup()


@pytest.fixture(scope="session")
def qdrant_client():
    """Create Qdrant client for testing."""
    client = QdrantClient()
    client.connect()
    yield client
    client.close()


@pytest.fixture(scope="session")
def collection_manager(qdrant_client):
    """Create collection manager for testing."""
    return CollectionManager(qdrant_client.get_client())


@pytest.fixture(scope="session")
def vector_repository(qdrant_client):
    """Create vector repository for testing."""
    return VectorRepository(qdrant_client.get_client())


@pytest.fixture(scope="session")
def embedding_pipeline_components(labse_encoder, vector_repository, collection_manager):
    """Create all embedding pipeline components."""
    message_embedder = MessageEmbedder(labse_encoder)
    profile_builder = ProfileBuilder(labse_encoder)
    
    embedding_service = EmbeddingService(
        message_embedder=message_embedder,
        profile_builder=profile_builder, 
        vector_repository=vector_repository,
        collection_manager=collection_manager
    )
    
    return {
        'encoder': labse_encoder,
        'message_embedder': message_embedder,
        'profile_builder': profile_builder,
        'embedding_service': embedding_service,
        'vector_repository': vector_repository,
        'collection_manager': collection_manager
    }


@pytest.fixture(scope="session")
def parsed_sample_data(sample_html_file):
    """Parse sample HTML file to get test data."""
    parser = TelegramHTMLParser()
    parsing_service = TelegramParsingService(parser)
    
    # Parse the HTML file
    parsing_result = parsing_service.parse_file(str(sample_html_file))
    
    # Take a subset for testing (first 50 messages)
    sample_messages = parsing_result.messages[:50]
    sample_persons = parsing_result.persons
    sample_sessions = parsing_result.chat_sessions
    
    return {
        'messages': sample_messages,
        'persons': sample_persons,
        'sessions': sample_sessions,
        'original_count': len(parsing_result.messages)
    }


@pytest.fixture
def test_collection_schema():
    """Standard test collection schema."""
    from src.infrastructure.databases.qdrant.collection_manager import CollectionSchema
    
    return CollectionSchema(
        name="test_collection",
        vector_size=768,
        distance="Cosine",
        payload_schema={"content_type": "str", "source_id": "str"}
    )


@pytest.fixture
def test_vector_records():
    """Create sample test vector records."""
    from src.infrastructure.databases.qdrant.vector_models import VectorRecord, VectorPayload
    
    test_vectors = []
    for i in range(5):
        payload = VectorPayload(
            content_type="test_message",
            source_id=f"test_msg_{i}",
            metadata={"test": True, "index": i}
        )
        
        # Create a simple test vector
        vector = [0.1 * (i + 1)] * 768
        
        test_vectors.append(VectorRecord(
            id=f"test_vector_{i}",
            vector=vector,
            payload=payload
        ))
    
    return test_vectors