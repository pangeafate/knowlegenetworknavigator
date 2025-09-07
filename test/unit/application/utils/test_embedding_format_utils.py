"""
Test suite for EmbeddingFormatUtils utility component.

Tests author extraction, conversion helpers, and formatting utilities.
"""
import pytest
from datetime import datetime
from unittest.mock import Mock

from src.application.utils.embedding_format_utils import (
    EmbeddingFormatUtils,
    AuthorExtractor,
    ProfileConverter,
    EmbeddingFormatter
)
from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.enums.message_type import MessageType


class TestEmbeddingFormatUtils:
    """Test suite for embedding format utilities."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.format_utils = EmbeddingFormatUtils()
        
        # Create test data
        self.test_message = Message(
            id="msg_1",
            content="Test message content",
            timestamp=datetime(2023, 1, 1, 12, 0),
            author="person_1",
            message_type=MessageType.USER,
            thread_id="Test Chat"
        )
        
        self.test_person = Person(
            name="Test User",
            user_id="person_1",
            first_seen=datetime(2023, 1, 1),
            last_seen=datetime(2023, 1, 2),
            message_count=5
        )
    
    @pytest.mark.parametrize("scenario,metadata,message_id,expected", [
        ("from_metadata", {"author_id": "person_1"}, "msg_1", "person_1"),
        ("from_fallback", {}, "msg_1", "person_1"),
        ("missing_author", {}, "unknown_msg", None)
    ])
    def test_author_extraction(self, scenario, metadata, message_id, expected):
        """Test author extraction in various scenarios."""
        mock_embedding = Mock()
        mock_embedding.message_id = message_id
        mock_embedding.metadata = metadata
        
        mock_messages = [self.test_message]
        
        author_id = self.format_utils.get_author_from_embedding(
            mock_embedding, mock_messages
        )
        
        assert author_id == expected
    
    def test_converts_message_embeddings_to_profile_embeddings(self):
        """Test conversion of message embeddings to profile embeddings."""
        mock_message_embeddings = [
            Mock(
                message_id="msg_1",
                vector=[0.1, 0.2, 0.3],
                metadata={"timestamp": "2023-01-01T12:00:00"}
            ),
            Mock(
                message_id="msg_2", 
                vector=[0.4, 0.5, 0.6],
                metadata={"timestamp": "2023-01-02T12:00:00"}
            )
        ]
        
        profile_embeddings = self.format_utils.convert_to_profile_embeddings(
            mock_message_embeddings, "person_1"
        )
        
        assert len(profile_embeddings) == 2
        assert all(emb.person_id == "person_1" for emb in profile_embeddings)
        assert profile_embeddings[0].vector == [0.1, 0.2, 0.3]
        assert profile_embeddings[1].vector == [0.4, 0.5, 0.6]
    
    @pytest.mark.parametrize("operation,test_data,expected_result", [
        (
            "filter_quality",
            {
                "embeddings": [
                    Mock(vector=[0.1, 0.2, 0.3], quality_score=0.9),
                    Mock(vector=[0.4, 0.5, 0.6], quality_score=0.3),
                    Mock(vector=[0.7, 0.8, 0.9], quality_score=0.8)
                ],
                "min_quality": 0.5
            },
            {"filtered_count": 2, "min_quality": 0.5}
        ),
        (
            "normalize_vectors",
            {
                "embeddings": [
                    Mock(vector=[3.0, 4.0]),  # Length = 5
                    Mock(vector=[1.0, 1.0])   # Length = sqrt(2)
                ]
            },
            {
                "normalized_first": [0.6, 0.8],
                "normalized_second_approx": 0.707
            }
        ),
        (
            "format_metadata",
            {
                "embedding": Mock(
                    message_id="msg_1",
                    vector=[0.1, 0.2, 0.3],
                    metadata={
                        "timestamp": "2023-01-01T12:00:00",
                        "content_length": 25
                    }
                )
            },
            {
                "required_keys": ["message_id", "vector_dimensions", "timestamp", "content_length"],
                "message_id": "msg_1",
                "vector_dimensions": 3
            }
        )
    ])
    def test_embedding_operations(self, operation, test_data, expected_result):
        """Test various embedding operations (filtering, normalization, formatting)."""
        if operation == "filter_quality":
            filtered = self.format_utils.filter_embeddings_by_quality(
                test_data["embeddings"], min_quality=test_data["min_quality"]
            )
            assert len(filtered) == expected_result["filtered_count"]
            assert all(emb.quality_score >= expected_result["min_quality"] for emb in filtered)
            
        elif operation == "normalize_vectors":
            normalized = self.format_utils.normalize_embedding_vectors(test_data["embeddings"])
            # First vector normalized: [3/5, 4/5] = [0.6, 0.8]
            assert abs(normalized[0].vector[0] - expected_result["normalized_first"][0]) < 0.001
            assert abs(normalized[0].vector[1] - expected_result["normalized_first"][1]) < 0.001
            # Second vector normalized: [1/sqrt(2), 1/sqrt(2)] ≈ [0.707, 0.707]
            assert abs(normalized[1].vector[0] - expected_result["normalized_second_approx"]) < 0.01
            assert abs(normalized[1].vector[1] - expected_result["normalized_second_approx"]) < 0.01
            
        elif operation == "format_metadata":
            formatted = self.format_utils.format_embedding_metadata(test_data["embedding"])
            assert all(key in formatted for key in expected_result["required_keys"])
            assert formatted["message_id"] == expected_result["message_id"]
            assert formatted["vector_dimensions"] == expected_result["vector_dimensions"]
    
    @pytest.mark.parametrize("operation,input_data,expected", [
        (
            "aggregate_statistics",
            {
                "embeddings": [
                    Mock(vector=[0.1, 0.2, 0.3], quality_score=0.8),
                    Mock(vector=[0.4, 0.5, 0.6], quality_score=0.9),
                    Mock(vector=[0.7, 0.8, 0.9], quality_score=0.7)
                ],
                "person_id": "person_1"
            },
            {
                "person_id": "person_1",
                "total_embeddings": 3,
                "average_quality": 0.8,
                "vector_dimensions": 3
            }
        ),
        (
            "format_quality_report",
            {
                "total_embeddings": 100,
                "high_quality_count": 85,
                "medium_quality_count": 12,
                "low_quality_count": 3,
                "average_quality_score": 0.82
            },
            {
                "contains": ["Quality Report", "85/100", "82.0%", "Excellent"]
            }
        ),
        (
            "reduce_dimensions",
            {
                "embedding": Mock(vector=[0.1, 0.2, 0.3, 0.4, 0.5]),
                "target_dimensions": 3
            },
            {
                "length": 3,
                "vector": [0.1, 0.2, 0.3]
            }
        )
    ])
    def test_advanced_operations(self, operation, input_data, expected):
        """Test advanced embedding operations (statistics, reporting, dimension reduction)."""
        if operation == "aggregate_statistics":
            stats = self.format_utils.aggregate_person_statistics(
                input_data["embeddings"], input_data["person_id"]
            )
            assert stats["person_id"] == expected["person_id"]
            assert stats["total_embeddings"] == expected["total_embeddings"]
            assert abs(stats["average_quality"] - expected["average_quality"]) < 0.001
            assert stats["vector_dimensions"] == expected["vector_dimensions"]
            
        elif operation == "format_quality_report":
            formatted_report = self.format_utils.format_quality_report(input_data)
            for text in expected["contains"]:
                assert text in formatted_report
                
        elif operation == "reduce_dimensions":
            reduced = self.format_utils.reduce_embedding_dimensions(
                input_data["embedding"], target_dimensions=input_data["target_dimensions"]
            )
            assert len(reduced.vector) == expected["length"]
            assert reduced.vector == expected["vector"]
    
    @pytest.mark.parametrize("test_case,embeddings,expected_outcome", [
        (
            "empty_lists",
            [],
            {"filter_result": [], "normalize_result": [], "stats_total": 0}
        ),
        (
            "consistent_format",
            [
                Mock(vector=[0.1, 0.2, 0.3]),
                Mock(vector=[0.4, 0.5, 0.6]),
                Mock(vector=[0.7, 0.8, 0.9])
            ],
            {"validation_result": True}
        ),
        (
            "inconsistent_format",
            [
                Mock(vector=[0.1, 0.2, 0.3]),
                Mock(vector=[0.4, 0.5])  # Different dimension
            ],
            {"validation_result": False}
        )
    ])
    def test_edge_cases_and_validation(self, test_case, embeddings, expected_outcome):
        """Test edge cases and validation scenarios."""
        if test_case == "empty_lists":
            # Test empty list handling
            filtered = self.format_utils.filter_embeddings_by_quality(embeddings, 0.5)
            assert filtered == expected_outcome["filter_result"]
            
            normalized = self.format_utils.normalize_embedding_vectors(embeddings)
            assert normalized == expected_outcome["normalize_result"]
            
            stats = self.format_utils.aggregate_person_statistics(embeddings, "person_1")
            assert stats["total_embeddings"] == expected_outcome["stats_total"]
            
        elif test_case in ["consistent_format", "inconsistent_format"]:
            # Test consistency validation
            is_valid = self.format_utils.validate_embedding_consistency(embeddings)
            assert is_valid == expected_outcome["validation_result"]

    def test_specialized_utilities(self):
        """Test specialized utility components (AuthorExtractor, ProfileConverter, EmbeddingFormatter)."""
        # Test AuthorExtractor
        extractor = AuthorExtractor()
        
        mock_embedding = Mock(metadata={"author_id": "person_1"})
        author = extractor.extract_from_metadata(mock_embedding)
        assert author == "person_1"
        
        mock_embedding_lookup = Mock(message_id="msg_1")
        mock_messages = [Mock(id="msg_1", author="person_1")]
        author_lookup = extractor.extract_from_message_lookup(mock_embedding_lookup, mock_messages)
        assert author_lookup == "person_1"
        
        # Test ProfileConverter
        converter = ProfileConverter()
        message_embeddings = [Mock(vector=[0.1, 0.2], message_id="msg_1")]
        profile_embeddings = converter.convert_to_profile_format(message_embeddings, "person_1")
        assert len(profile_embeddings) == 1
        assert profile_embeddings[0].person_id == "person_1"
        
        # Test EmbeddingFormatter
        formatter = EmbeddingFormatter()
        mock_embedding = Mock(
            message_id="msg_1",
            vector=[0.1, 0.2, 0.3],
            quality_score=0.85
        )
        summary = formatter.format_embedding_summary(mock_embedding)
        assert "msg_1" in summary
        assert "3 dimensions" in summary  
        assert "85.0%" in summary