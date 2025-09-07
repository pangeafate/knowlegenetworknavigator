"""
Test suite for MigrationWorkflow domain component.

Tests business rules and validation logic for data migration workflow.
"""
import pytest
from datetime import datetime
from unittest.mock import Mock, MagicMock
from dataclasses import dataclass
from typing import List

from src.application.workflows.migration_workflow import (
    MigrationWorkflow,
    MigrationPlan,
    MigrationValidationResult
)
from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.domain.entities.chat_session import ChatSession
from src.domain.enums.message_type import MessageType


@dataclass
class MockMigrationPlan:
    """Mock migration plan for testing."""
    messages: List[Message]
    persons: List[Person] 
    chat_sessions: List[ChatSession]
    enable_graph_import: bool = True
    enable_vector_import: bool = True
    create_relationships: bool = True


class TestMigrationWorkflow:
    """Test suite for migration workflow business logic."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.workflow = MigrationWorkflow()
        
        # Create test entities
        self.test_person = Person(
            name="Test User",
            user_id="person_1",
            first_seen=datetime(2023, 1, 1),
            last_seen=datetime(2023, 1, 2),
            message_count=5
        )
        
        self.test_message = Message(
            id="msg_1",
            content="Test message",
            timestamp=datetime(2023, 1, 1, 12, 0),
            author="person_1",
            message_type=MessageType.USER,
            thread_id="Test Chat"
        )
        
        self.test_chat_session = ChatSession(
            chat_name="Test Chat",
            start_date=datetime(2023, 1, 1),
            end_date=datetime(2023, 1, 2),
            participants={"person_1", "person_2"},
            message_count=10
        )
    
    def test_validates_empty_migration_plan(self):
        """Test validation fails for empty migration plan."""
        empty_plan = MockMigrationPlan(
            messages=[], 
            persons=[], 
            chat_sessions=[]
        )
        
        result = self.workflow.validate_migration_plan(empty_plan)
        
        assert not result.is_valid
        assert "empty dataset" in result.error_message.lower()
    
    def test_validates_migration_plan_with_data(self):
        """Test validation passes for plan with valid data."""
        valid_plan = MockMigrationPlan(
            messages=[self.test_message],
            persons=[self.test_person],
            chat_sessions=[self.test_chat_session]
        )
        
        result = self.workflow.validate_migration_plan(valid_plan)
        
        assert result.is_valid
        assert result.error_message is None
    
    def test_validates_author_references(self):
        """Test validation catches invalid author references."""
        # Message with unknown author
        invalid_message = Message(
            id="msg_2",
            content="Test message",
            timestamp=datetime(2023, 1, 1, 12, 0),
            author="unknown_person",
            message_type=MessageType.USER,
            thread_id="Test Chat"
        )
        
        invalid_plan = MockMigrationPlan(
            messages=[invalid_message],
            persons=[self.test_person],
            chat_sessions=[self.test_chat_session]
        )
        
        result = self.workflow.validate_migration_plan(invalid_plan)
        
        assert not result.is_valid
        assert "unknown author" in result.error_message.lower()
    
    def test_validates_thread_references(self):
        """Test validation catches invalid thread references."""
        # Message with unknown thread
        invalid_message = Message(
            id="msg_2", 
            content="Test message",
            timestamp=datetime(2023, 1, 1, 12, 0),
            author="person_1",
            message_type=MessageType.USER,
            thread_id="unknown_thread"
        )
        
        invalid_plan = MockMigrationPlan(
            messages=[invalid_message],
            persons=[self.test_person],
            chat_sessions=[self.test_chat_session]
        )
        
        result = self.workflow.validate_migration_plan(invalid_plan)
        
        assert not result.is_valid
        assert "unknown thread" in result.error_message.lower()
    
    def test_determines_migration_success_from_results(self):
        """Test success assessment from migration results."""
        mock_graph_result = Mock()
        mock_graph_result.success = True
        mock_graph_result.success_count = 10
        mock_graph_result.failure_count = 0
        
        mock_vector_result = Mock() 
        mock_vector_result.success = True
        mock_vector_result.success_count = 10
        mock_vector_result.failure_count = 0
        
        success = self.workflow.assess_migration_completion(
            mock_graph_result, 
            mock_vector_result
        )
        
        assert success is True
    
    def test_determines_migration_failure_from_results(self):
        """Test failure detection from migration results."""
        mock_graph_result = Mock()
        mock_graph_result.success = False
        mock_graph_result.success_count = 5
        mock_graph_result.failure_count = 5
        
        mock_vector_result = Mock()
        mock_vector_result.success = True
        mock_vector_result.success_count = 10
        mock_vector_result.failure_count = 0
        
        success = self.workflow.assess_migration_completion(
            mock_graph_result,
            mock_vector_result
        )
        
        assert success is False
    
    def test_calculates_migration_statistics(self):
        """Test statistics calculation from migration results."""
        mock_graph_result = Mock()
        mock_graph_result.success_count = 8
        mock_graph_result.failure_count = 2
        mock_graph_result.total_processed = 10
        
        mock_vector_result = Mock()
        mock_vector_result.success_count = 9
        mock_vector_result.failure_count = 1
        mock_vector_result.total_processed = 10
        
        stats = self.workflow.calculate_migration_statistics(
            mock_graph_result,
            mock_vector_result
        )
        
        assert stats.graph_success_rate == 0.8
        assert stats.vector_success_rate == 0.9
        assert stats.overall_success_rate == 0.85
    
    def test_determines_workflow_steps_based_on_config(self):
        """Test workflow step determination based on configuration."""
        config_both = MockMigrationPlan(
            messages=[self.test_message],
            persons=[self.test_person],
            chat_sessions=[self.test_chat_session],
            enable_graph_import=True,
            enable_vector_import=True,
            create_relationships=True
        )
        
        steps = self.workflow.determine_workflow_steps(config_both)
        
        expected_steps = [
            "validate_data",
            "import_persons_to_graph", 
            "import_messages_to_graph",
            "import_persons_to_vector",
            "import_messages_to_vector", 
            "create_relationships"
        ]
        
        assert steps == expected_steps
    
    def test_determines_workflow_steps_graph_only(self):
        """Test workflow steps for graph-only import."""
        config_graph_only = MockMigrationPlan(
            messages=[self.test_message],
            persons=[self.test_person],
            chat_sessions=[self.test_chat_session],
            enable_graph_import=True,
            enable_vector_import=False,
            create_relationships=True
        )
        
        steps = self.workflow.determine_workflow_steps(config_graph_only)
        
        expected_steps = [
            "validate_data",
            "import_persons_to_graph",
            "import_messages_to_graph",
            "create_relationships"
        ]
        
        assert steps == expected_steps