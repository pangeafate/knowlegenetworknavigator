"""
Test data management utilities for comprehensive test data handling.

Provides utilities for data cleanup, versioning, seeding, validation,
and management across different test scenarios and environments.
"""
import os
import json
import pickle
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Union, Callable, TypeVar, Generic
from dataclasses import dataclass, asdict
from enum import Enum
import logging

from test.factories.message_factory import MessageFactory
from test.factories.person_factory import PersonFactory
from test.factories.embedding_factory import EmbeddingFactory
from test.factories.data_builders import (
    ConversationBuilder, KnowledgeGraphBuilder, TestScenarioBuilder
)

logger = logging.getLogger(__name__)

T = TypeVar('T')


class DataVersion(Enum):
    """Data version identifiers for test data sets."""
    V1_0 = "1.0"
    V1_1 = "1.1"
    V2_0 = "2.0"
    V2_1 = "2.1"
    LATEST = "latest"


class DataFormat(Enum):
    """Supported data formats for persistence."""
    JSON = "json"
    PICKLE = "pickle"
    CSV = "csv"


@dataclass
class DataSet:
    """Container for versioned test data."""
    version: str
    created_at: datetime
    description: str
    data: Dict[str, Any]
    metadata: Dict[str, Any]
    checksum: str


@dataclass
class TestDataConfig:
    """Configuration for test data management."""
    base_path: Path
    default_version: DataVersion
    auto_cleanup: bool = True
    validation_enabled: bool = True
    backup_enabled: bool = True
    max_versions: int = 10


class TestDataManager:
    """
    Central manager for test data lifecycle operations.
    
    Handles versioning, persistence, validation, and cleanup
    of test data across different test scenarios.
    """
    
    def __init__(self, config: TestDataConfig):
        self.config = config
        self.config.base_path.mkdir(parents=True, exist_ok=True)
        self._versions_cache = {}
        self._validators = {}
        self._cleanup_callbacks = []
    
    def create_dataset(self,
                      name: str,
                      data: Dict[str, Any],
                      version: DataVersion = None,
                      description: str = "") -> DataSet:
        """
        Create and persist a new versioned dataset.
        
        Args:
            name: Dataset identifier
            data: Data to store
            version: Version identifier
            description: Dataset description
            
        Returns:
            Created DataSet with metadata
        """
        version = version or self.config.default_version
        
        # Create metadata
        metadata = {
            "created_by": "TestDataManager",
            "test_framework": "pytest",
            "data_types": list(data.keys()),
            "record_counts": {k: len(v) if isinstance(v, list) else 1 
                            for k, v in data.items()}
        }
        
        # Calculate checksum
        checksum = self._calculate_checksum(data)
        
        dataset = DataSet(
            version=version.value,
            created_at=datetime.now(timezone.utc),
            description=description,
            data=data,
            metadata=metadata,
            checksum=checksum
        )
        
        # Persist dataset
        self._save_dataset(name, dataset)
        
        # Update cache
        self._versions_cache[f"{name}_{version.value}"] = dataset
        
        logger.info(f"Created dataset '{name}' version {version.value}")
        return dataset
    
    def load_dataset(self, 
                    name: str, 
                    version: DataVersion = None,
                    validate: bool = None) -> Optional[DataSet]:
        """
        Load a versioned dataset.
        
        Args:
            name: Dataset identifier
            version: Version to load (latest if not specified)
            validate: Whether to validate data integrity
            
        Returns:
            Loaded DataSet or None if not found
        """
        version = version or self.config.default_version
        cache_key = f"{name}_{version.value}"
        
        # Check cache first
        if cache_key in self._versions_cache:
            return self._versions_cache[cache_key]
        
        # Load from disk
        dataset = self._load_dataset(name, version)
        if not dataset:
            return None
        
        # Validate if requested
        if validate or (validate is None and self.config.validation_enabled):
            if not self.validate_dataset(dataset):
                logger.error(f"Validation failed for dataset '{name}' version {version.value}")
                return None
        
        # Cache and return
        self._versions_cache[cache_key] = dataset
        return dataset
    
    def validate_dataset(self, dataset: DataSet) -> bool:
        """
        Validate dataset integrity and format.
        
        Args:
            dataset: Dataset to validate
            
        Returns:
            True if valid, False otherwise
        """
        try:
            # Checksum validation
            current_checksum = self._calculate_checksum(dataset.data)
            if current_checksum != dataset.checksum:
                logger.error("Dataset checksum mismatch")
                return False
            
            # Custom validators
            for data_type, data_items in dataset.data.items():
                if data_type in self._validators:
                    validator = self._validators[data_type]
                    if not validator(data_items):
                        logger.error(f"Validation failed for data type: {data_type}")
                        return False
            
            # Basic structure validation
            if not isinstance(dataset.data, dict):
                logger.error("Dataset data must be a dictionary")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Dataset validation error: {e}")
            return False
    
    def list_versions(self, name: str) -> List[str]:
        """List all available versions of a dataset."""
        pattern = f"{name}_*.json"
        versions = []
        
        for file_path in self.config.base_path.glob(pattern):
            version = file_path.stem.split('_', 1)[1]
            versions.append(version)
        
        return sorted(versions)
    
    def cleanup_old_versions(self, name: str, keep_count: int = None):
        """
        Clean up old versions of a dataset.
        
        Args:
            name: Dataset identifier
            keep_count: Number of versions to keep (uses config default if None)
        """
        keep_count = keep_count or self.config.max_versions
        versions = self.list_versions(name)
        
        if len(versions) <= keep_count:
            return
        
        # Remove oldest versions
        versions_to_remove = versions[:-keep_count]
        for version in versions_to_remove:
            file_path = self.config.base_path / f"{name}_{version}.json"
            if file_path.exists():
                file_path.unlink()
                logger.info(f"Removed old dataset version: {name}_{version}")
                
                # Remove from cache
                cache_key = f"{name}_{version}"
                self._versions_cache.pop(cache_key, None)
    
    def register_validator(self, data_type: str, validator: Callable[[Any], bool]):
        """Register a custom validator for a data type."""
        self._validators[data_type] = validator
        logger.info(f"Registered validator for data type: {data_type}")
    
    def register_cleanup_callback(self, callback: Callable[[], None]):
        """Register a cleanup callback to run during data cleanup."""
        self._cleanup_callbacks.append(callback)
    
    def cleanup_all(self):
        """Run all cleanup operations."""
        # Clear cache
        self._versions_cache.clear()
        
        # Run registered callbacks
        for callback in self._cleanup_callbacks:
            try:
                callback()
            except Exception as e:
                logger.error(f"Cleanup callback error: {e}")
        
        logger.info("Completed data cleanup")
    
    def _calculate_checksum(self, data: Dict[str, Any]) -> str:
        """Calculate SHA-256 checksum of data."""
        data_str = json.dumps(data, sort_keys=True, default=str)
        return hashlib.sha256(data_str.encode()).hexdigest()
    
    def _save_dataset(self, name: str, dataset: DataSet):
        """Save dataset to disk."""
        file_path = self.config.base_path / f"{name}_{dataset.version}.json"
        
        # Create backup if exists
        if file_path.exists() and self.config.backup_enabled:
            backup_path = file_path.with_suffix('.backup')
            file_path.rename(backup_path)
        
        # Save dataset
        with open(file_path, 'w') as f:
            dataset_dict = asdict(dataset)
            # Convert datetime to string for JSON serialization
            dataset_dict['created_at'] = dataset.created_at.isoformat()
            json.dump(dataset_dict, f, indent=2, default=str)
    
    def _load_dataset(self, name: str, version: DataVersion) -> Optional[DataSet]:
        """Load dataset from disk."""
        file_path = self.config.base_path / f"{name}_{version.value}.json"
        
        if not file_path.exists():
            return None
        
        try:
            with open(file_path, 'r') as f:
                dataset_dict = json.load(f)
            
            # Convert ISO string back to datetime
            dataset_dict['created_at'] = datetime.fromisoformat(dataset_dict['created_at'])
            
            return DataSet(**dataset_dict)
            
        except Exception as e:
            logger.error(f"Failed to load dataset {name}_{version.value}: {e}")
            return None


class TestDataSeeder:
    """
    Utility for seeding test databases and systems with realistic data.
    
    Provides methods for populating test environments with
    consistent, realistic data for different test scenarios.
    """
    
    def __init__(self, data_manager: TestDataManager):
        self.data_manager = data_manager
        self._seed_configs = {}
    
    def register_seed_config(self, scenario: str, config: Dict[str, Any]):
        """Register a seeding configuration for a scenario."""
        self._seed_configs[scenario] = config
        logger.info(f"Registered seed config for scenario: {scenario}")
    
    def seed_conversation_scenario(self,
                                 conversation_count: int = 5,
                                 participants_per_conversation: int = 4,
                                 save_as: str = "conversation_seed") -> Dict[str, Any]:
        """
        Seed data for conversation testing scenarios.
        
        Args:
            conversation_count: Number of conversations to create
            participants_per_conversation: Participants per conversation
            save_as: Dataset name to save as
            
        Returns:
            Dictionary containing all generated data
        """
        conversations = []
        all_participants = []
        all_messages = []
        all_embeddings = []
        
        for i in range(conversation_count):
            # Create conversation with different topics
            topics = ["Python Programming", "Machine Learning", "Web Development", 
                     "Data Science", "Software Architecture"]
            topic = topics[i % len(topics)]
            
            conversation = (ConversationBuilder()
                          .with_topic(topic)
                          .with_participants(participants_per_conversation)
                          .with_duration_hours(2)
                          .build())
            
            conversations.append({
                "topic": conversation.topic,
                "duration": conversation.duration_hours,
                "message_count": len(conversation.messages),
                "participant_count": len(conversation.participants)
            })
            
            all_participants.extend([asdict(p) for p in conversation.participants])
            all_messages.extend([asdict(m) for m in conversation.messages])
            all_embeddings.extend([asdict(v) for v in conversation.message_vectors])
        
        seed_data = {
            "conversations": conversations,
            "participants": all_participants,
            "messages": all_messages,
            "embeddings": all_embeddings
        }
        
        # Save as versioned dataset
        dataset = self.data_manager.create_dataset(
            name=save_as,
            data=seed_data,
            description=f"Conversation scenario seed data with {conversation_count} conversations"
        )
        
        logger.info(f"Seeded conversation scenario: {len(all_messages)} messages, {len(all_participants)} participants")
        return seed_data
    
    def seed_knowledge_graph_scenario(self,
                                    expert_count: int = 20,
                                    domains: List[str] = None,
                                    save_as: str = "knowledge_graph_seed") -> Dict[str, Any]:
        """
        Seed data for knowledge graph testing scenarios.
        
        Args:
            expert_count: Number of expert profiles to create
            domains: Knowledge domains to include
            save_as: Dataset name to save as
            
        Returns:
            Dictionary containing knowledge graph data
        """
        domains = domains or ["Python", "Machine Learning", "Web Development", "Data Science"]
        
        knowledge_graph = (KnowledgeGraphBuilder()
                         .with_people(expert_count)
                         .with_expertise_domains(domains)
                         .with_collaboration_patterns("small_world")
                         .with_knowledge_transfer_edges()
                         .build())
        
        seed_data = {
            "experts": [asdict(p) for p in knowledge_graph.people],
            "domains": knowledge_graph.expertise_domains,
            "knowledge_edges": [asdict(e) for e in knowledge_graph.knowledge_edges],
            "graph_metrics": {
                "clustering_coefficient": knowledge_graph.clustering_coefficient,
                "average_path_length": knowledge_graph.average_path_length
            }
        }
        
        # Save as versioned dataset
        dataset = self.data_manager.create_dataset(
            name=save_as,
            data=seed_data,
            description=f"Knowledge graph seed data with {expert_count} experts across {len(domains)} domains"
        )
        
        logger.info(f"Seeded knowledge graph: {expert_count} experts, {len(knowledge_graph.knowledge_edges)} edges")
        return seed_data
    
    def seed_performance_scenario(self,
                                message_count: int = 10000,
                                user_count: int = 500,
                                save_as: str = "performance_seed") -> Dict[str, Any]:
        """
        Seed data for performance testing scenarios.
        
        Args:
            message_count: Number of messages to create
            user_count: Number of users to create
            save_as: Dataset name to save as
            
        Returns:
            Dictionary containing performance test data
        """
        # Create large-scale realistic data
        messages = MessageFactory.create_batch(message_count)
        users = PersonFactory.create_batch(user_count)
        embeddings = EmbeddingFactory.create_realistic_embedding_batch(message_count)
        
        seed_data = {
            "messages": [asdict(m) for m in messages],
            "users": [asdict(u) for u in users],
            "embeddings": embeddings,
            "performance_metadata": {
                "message_count": message_count,
                "user_count": user_count,
                "embedding_dimensions": 768,
                "data_size_estimate_mb": (message_count * 2 + user_count * 0.5 + message_count * 768 * 4) / (1024 * 1024)
            }
        }
        
        # Save as versioned dataset
        dataset = self.data_manager.create_dataset(
            name=save_as,
            data=seed_data,
            description=f"Performance test seed data: {message_count} messages, {user_count} users"
        )
        
        logger.info(f"Seeded performance scenario: {message_count} messages, {user_count} users")
        return seed_data


class TestDataValidator:
    """
    Comprehensive validator for test data integrity and consistency.
    
    Provides validation rules for different data types and
    ensures data meets testing requirements.
    """
    
    def __init__(self):
        self._rules = {}
        self._setup_default_rules()
    
    def add_rule(self, data_type: str, rule_name: str, rule_func: Callable[[Any], bool]):
        """Add a validation rule for a data type."""
        if data_type not in self._rules:
            self._rules[data_type] = {}
        self._rules[data_type][rule_name] = rule_func
    
    def validate_messages(self, messages: List[Dict[str, Any]]) -> bool:
        """Validate message data."""
        for message in messages:
            if not self._validate_single_item("message", message):
                return False
        return True
    
    def validate_persons(self, persons: List[Dict[str, Any]]) -> bool:
        """Validate person data."""
        for person in persons:
            if not self._validate_single_item("person", person):
                return False
        return True
    
    def validate_embeddings(self, embeddings: List[List[float]]) -> bool:
        """Validate embedding data."""
        for embedding in embeddings:
            if not self._validate_single_item("embedding", embedding):
                return False
        return True
    
    def validate_dataset_consistency(self, data: Dict[str, Any]) -> bool:
        """Validate consistency across related data types."""
        # Check message-person consistency
        if "messages" in data and "persons" in data:
            message_authors = {msg.get("author") for msg in data["messages"]}
            person_names = {person.get("name") for person in data["persons"]}
            
            # All message authors should exist in persons
            if not message_authors.issubset(person_names):
                logger.error("Message authors not found in persons data")
                return False
        
        # Check embedding-message consistency
        if "embeddings" in data and "messages" in data:
            if len(data["embeddings"]) != len(data["messages"]):
                logger.warning("Embedding count doesn't match message count")
        
        return True
    
    def _validate_single_item(self, data_type: str, item: Any) -> bool:
        """Validate a single data item against its rules."""
        if data_type not in self._rules:
            return True  # No rules defined
        
        for rule_name, rule_func in self._rules[data_type].items():
            try:
                if not rule_func(item):
                    logger.error(f"Validation failed: {data_type}.{rule_name}")
                    return False
            except Exception as e:
                logger.error(f"Validation error in {data_type}.{rule_name}: {e}")
                return False
        
        return True
    
    def _setup_default_rules(self):
        """Setup default validation rules."""
        # Message validation rules
        self.add_rule("message", "has_id", lambda msg: "id" in msg and msg["id"])
        self.add_rule("message", "has_content", lambda msg: "content" in msg and msg["content"])
        self.add_rule("message", "has_author", lambda msg: "author" in msg and msg["author"])
        self.add_rule("message", "has_timestamp", lambda msg: "timestamp" in msg)
        
        # Person validation rules
        self.add_rule("person", "has_name", lambda person: "name" in person and person["name"])
        self.add_rule("person", "has_user_id", lambda person: "user_id" in person and person["user_id"])
        self.add_rule("person", "valid_message_count", lambda person: person.get("message_count", 0) >= 0)
        
        # Embedding validation rules
        self.add_rule("embedding", "correct_dimensions", lambda emb: len(emb) == 768)
        self.add_rule("embedding", "numeric_values", lambda emb: all(isinstance(x, (int, float)) for x in emb))
        self.add_rule("embedding", "not_all_zeros", lambda emb: any(x != 0 for x in emb))


# Utility functions for common test data operations

def create_default_data_manager(test_dir: Path = None) -> TestDataManager:
    """Create a TestDataManager with sensible defaults."""
    if test_dir is None:
        test_dir = Path(__file__).parent.parent / "data" / "managed"
    
    config = TestDataConfig(
        base_path=test_dir,
        default_version=DataVersion.LATEST,
        auto_cleanup=True,
        validation_enabled=True,
        backup_enabled=True,
        max_versions=5
    )
    
    return TestDataManager(config)


def setup_test_data_validators(manager: TestDataManager):
    """Setup standard validators for a TestDataManager."""
    validator = TestDataValidator()
    
    manager.register_validator("messages", validator.validate_messages)
    manager.register_validator("persons", validator.validate_persons)
    manager.register_validator("embeddings", validator.validate_embeddings)
    
    logger.info("Setup standard test data validators")


def quick_seed_scenario(scenario_type: str, 
                       size: str = "medium",
                       data_manager: TestDataManager = None) -> Dict[str, Any]:
    """
    Quickly seed a common test scenario.
    
    Args:
        scenario_type: Type of scenario ('conversation', 'knowledge_graph', 'performance')
        size: Data size ('small', 'medium', 'large')
        data_manager: Optional data manager (creates default if not provided)
        
    Returns:
        Dictionary containing generated test data
    """
    if data_manager is None:
        data_manager = create_default_data_manager()
    
    seeder = TestDataSeeder(data_manager)
    
    size_configs = {
        "small": {"conv": 2, "users": 10, "messages": 100},
        "medium": {"conv": 5, "users": 50, "messages": 1000},
        "large": {"conv": 10, "users": 200, "messages": 5000}
    }
    
    config = size_configs.get(size, size_configs["medium"])
    
    if scenario_type == "conversation":
        return seeder.seed_conversation_scenario(
            conversation_count=config["conv"],
            save_as=f"quick_conversation_{size}"
        )
    elif scenario_type == "knowledge_graph":
        return seeder.seed_knowledge_graph_scenario(
            expert_count=config["users"],
            save_as=f"quick_knowledge_graph_{size}"
        )
    elif scenario_type == "performance":
        return seeder.seed_performance_scenario(
            message_count=config["messages"],
            user_count=config["users"],
            save_as=f"quick_performance_{size}"
        )
    else:
        raise ValueError(f"Unknown scenario type: {scenario_type}")


# Context manager for test data cleanup
class TestDataContext:
    """Context manager for automatic test data cleanup."""
    
    def __init__(self, data_manager: TestDataManager):
        self.data_manager = data_manager
        self._created_datasets = []
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        # Cleanup created datasets if configured
        if self.data_manager.config.auto_cleanup:
            for dataset_name in self._created_datasets:
                # Remove from cache
                versions = self.data_manager.list_versions(dataset_name)
                for version in versions:
                    cache_key = f"{dataset_name}_{version}"
                    self.data_manager._versions_cache.pop(cache_key, None)
        
        self.data_manager.cleanup_all()
    
    def create_dataset(self, name: str, *args, **kwargs) -> DataSet:
        """Create dataset and track for cleanup."""
        dataset = self.data_manager.create_dataset(name, *args, **kwargs)
        self._created_datasets.append(name)
        return dataset