"""
Test suite for EmbeddingWorkflow domain component.

Tests business rules and validation logic for embedding pipeline workflow.
"""
import pytest
from datetime import datetime
from unittest.mock import Mock, MagicMock
from dataclasses import dataclass
from typing import List

from src.application.workflows.embedding_workflow import (
    EmbeddingWorkflow,
    EmbeddingPlan,
    EmbeddingValidationResult,
    EmbeddingProcessingSteps
)
from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession
from src.domain.enums.message_type import MessageType


@dataclass
class MockEmbeddingPlan:
    """Mock embedding plan for testing."""
    messages: List[Message]
    persons: List[Person]
    sessions: List[ChatSession]
    enable_message_embedding: bool = True
    enable_profile_building: bool = True
    quality_validation: bool = True


class TestEmbeddingWorkflow:
    """Test suite for embedding workflow business logic."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.workflow = EmbeddingWorkflow()
        
        # Create test entities
        self.test_person = Person(
            name="Test User",
            user_id="person_1",
            first_seen=datetime(2023, 1, 1),
            last_seen=datetime(2023, 1, 2),
            message_count=2
        )
        
        self.test_message = Message(
            id="msg_1",
            content="Test message for embedding",
            timestamp=datetime(2023, 1, 1, 12, 0),
            author="person_1",
            message_type=MessageType.USER,
            thread_id="Test Chat"
        )
        
        self.test_session = ChatSession(
            chat_name="Test Chat",
            start_date=datetime(2023, 1, 1),
            end_date=datetime(2023, 1, 2),
            participants={"person_1"},
            message_count=2
        )
    
    @pytest.mark.parametrize("validation_scenario,plan_data,expected_outcome", [
        (
            "empty_plan",
            {"messages": [], "persons": [], "sessions": []},
            {"is_valid": False, "error_contains": "empty dataset"}
        ),
        (
            "valid_plan",
            {"messages": "use_test_data", "persons": "use_test_data", "sessions": "use_test_data"},
            {"is_valid": True, "error_message": None}
        ),
        (
            "author_consistency",
            {
                "messages": [
                    Message(
                        id="msg_2",
                        content="Test message",
                        timestamp=datetime(2023, 1, 1, 12, 0),
                        author="unknown_person",
                        message_type=MessageType.USER,
                        thread_id="Test Chat"
                    )
                ],
                "persons": "use_test_data",
                "sessions": "use_test_data"
            },
            {"is_valid": False, "error_contains": "unknown author"}
        ),
        (
            "empty_content",
            {
                "messages": [
                    Message(
                        id="msg_empty",
                        content="",  # Empty content
                        timestamp=datetime(2023, 1, 1, 12, 0),
                        author="person_1",
                        message_type=MessageType.USER,
                        thread_id="Test Chat"
                    )
                ],
                "persons": "use_test_data",
                "sessions": "use_test_data"
            },
            {"is_valid": False, "error_contains": "empty content"}
        )
    ])
    def test_plan_validation(self, validation_scenario, plan_data, expected_outcome):
        """Test various embedding plan validation scenarios."""
        # Prepare test data
        messages = plan_data["messages"] if plan_data["messages"] != "use_test_data" else [self.test_message]
        persons = plan_data["persons"] if plan_data["persons"] != "use_test_data" else [self.test_person]
        sessions = plan_data["sessions"] if plan_data["sessions"] != "use_test_data" else [self.test_session]
        
        test_plan = MockEmbeddingPlan(
            messages=messages,
            persons=persons,
            sessions=sessions
        )
        
        result = self.workflow.validate_embedding_plan(test_plan)
        
        assert result.is_valid == expected_outcome["is_valid"]
        
        if "error_contains" in expected_outcome:
            assert expected_outcome["error_contains"] in result.error_message.lower()
        elif expected_outcome["error_message"] is None:
            assert result.error_message is None
    
    @pytest.mark.parametrize("workflow_config,expected_steps,should_validate", [
        (
            {
                "enable_message_embedding": True,
                "enable_profile_building": True,
                "quality_validation": True
            },
            [
                "validate_data",
                "process_message_embeddings",
                "build_person_profiles", 
                "validate_quality",
                "finalize_results"
            ],
            True
        ),
        (
            {
                "enable_message_embedding": True,
                "enable_profile_building": False,
                "quality_validation": False
            },
            [
                "validate_data",
                "process_message_embeddings",
                "finalize_results"
            ],
            True
        ),
        (
            {
                "enable_message_embedding": True,
                "enable_profile_building": False,
                "quality_validation": True  # Invalid: requires profiles
            },
            [],
            False
        )
    ])
    def test_workflow_configuration_and_steps(self, workflow_config, expected_steps, should_validate):
        """Test workflow step determination and configuration validation."""
        test_plan = MockEmbeddingPlan(
            messages=[self.test_message],
            persons=[self.test_person],
            sessions=[self.test_session],
            **workflow_config
        )
        
        # Test configuration validation
        validation_result = self.workflow.validate_embedding_plan(test_plan)
        
        if should_validate:
            assert validation_result.is_valid
            # Test step determination
            steps = self.workflow.determine_embedding_steps(test_plan)
            assert steps == expected_steps
        else:
            assert not validation_result.is_valid
            assert "quality validation requires" in validation_result.error_message.lower()
    
    def test_statistics_and_grouping_operations(self):
        """Test processing statistics calculation and embedding grouping operations."""
        # Test statistics calculation
        mock_message_results = Mock(
            success_count=5,
            failure_count=0,
            total_processed=5
        )
        
        mock_profile_results = Mock(
            success_count=2,
            failure_count=0,
            total_processed=2
        )
        
        stats = self.workflow.calculate_embedding_statistics(
            mock_message_results,
            mock_profile_results
        )
        
        assert stats.message_success_rate == 1.0
        assert stats.profile_success_rate == 1.0
        assert stats.overall_success_rate == 1.0
        assert stats.total_processed == 7
        
        # Test embedding grouping by author
        mock_embeddings = [
            Mock(message_id="msg_1", author_id="person_1"),
            Mock(message_id="msg_2", author_id="person_1"),
            Mock(message_id="msg_3", author_id="person_2"),
        ]
        
        grouped = self.workflow.group_embeddings_by_author(mock_embeddings)
        
        assert "person_1" in grouped
        assert "person_2" in grouped
        assert len(grouped["person_1"]) == 2
        assert len(grouped["person_2"]) == 1