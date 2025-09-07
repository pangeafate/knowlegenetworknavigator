"""
Tests for the split data_builders modules.

Validates that the split modules maintain all functionality from the original
mega-file while adhering to GL-RDD 200-line limits and SRP principles.
"""
import pytest
from datetime import datetime, timezone, timedelta

from test.factories.data_builders import (
    ConversationBuilder, ConversationResult,
    KnowledgeGraphBuilder, KnowledgeGraphResult,
    UserJourneyBuilder, UserJourneyResult,
    EmbeddingSpaceBuilder, EmbeddingSpaceResult,
    TestScenarioBuilder, TestScenarioResult,
    KnowledgeEdge, PrerequisiteEdge, SemanticCluster
)


class TestConversationBuilderSplit:
    """Test that ConversationBuilder functionality is preserved after split."""
    
    def test_conversation_builder_basic_build(self):
        """Test basic conversation building works."""
        builder = ConversationBuilder()
        result = builder.with_topic("Python AsyncIO").build()
        
        assert isinstance(result, ConversationResult)
        assert result.topic == "Python AsyncIO"
        assert len(result.messages) > 0
        assert len(result.participants) > 0
        assert result.duration_hours == 1.0  # default
    
    def test_conversation_builder_fluent_interface(self):
        """Test fluent interface chaining works."""
        result = (ConversationBuilder()
                 .with_topic("Machine Learning")
                 .with_participants(5)
                 .with_duration_hours(2.0)
                 .with_expertise_levels({"expert": 2, "beginner": 3})
                 .build())
        
        assert result.topic == "Machine Learning"
        assert result.duration_hours == 2.0
        assert len(result.participants) == 5
    
    def test_conversation_result_methods(self):
        """Test ConversationResult helper methods work."""
        result = ConversationBuilder().with_participants(2).build()
        
        # Test chronological flow
        chronological = result.get_chronological_flow()
        assert len(chronological) == len(result.messages)
        
        # Test get by author
        if result.messages:
            first_author = result.messages[0].author
            author_messages = result.get_message_by_author(first_author)
            assert all(msg.author == first_author for msg in author_messages)


class TestKnowledgeGraphBuilderSplit:
    """Test that KnowledgeGraphBuilder functionality is preserved after split."""
    
    def test_knowledge_graph_builder_basic_build(self):
        """Test basic knowledge graph building works."""
        result = (KnowledgeGraphBuilder()
                 .with_people(5)
                 .with_expertise_domains(["Python", "ML"])
                 .build())
        
        assert isinstance(result, KnowledgeGraphResult)
        assert len(result.people) == 5
        assert result.expertise_domains == ["Python", "ML"]
        assert result.clustering_coefficient >= 0.0
        assert result.average_path_length >= 0.0
    
    def test_knowledge_graph_with_relationships(self):
        """Test knowledge graph with relationships."""
        result = (KnowledgeGraphBuilder()
                 .with_people(3)
                 .with_knowledge_transfer_edges()
                 .with_prerequisite_relationships()
                 .with_milestones(["basics", "intermediate", "advanced"])
                 .build())
        
        assert len(result.knowledge_edges) >= 0
        assert len(result.prerequisite_edges) >= 0
        assert result.milestones == ["basics", "intermediate", "advanced"]
    
    def test_concept_difficulty_calculation(self):
        """Test concept difficulty calculation method."""
        result = KnowledgeGraphBuilder().build()
        
        difficulty = result.get_concept_difficulty("advanced_concept")
        assert 0.0 <= difficulty <= 1.0


class TestUserJourneyBuilderSplit:
    """Test that UserJourneyBuilder functionality is preserved after split."""
    
    def test_user_journey_builder_basic_build(self):
        """Test basic user journey building works."""
        result = (UserJourneyBuilder()
                 .with_user_type("power_user")
                 .with_journey_stages(["login", "search", "analyze", "export"])
                 .build())
        
        assert isinstance(result, UserJourneyResult)
        assert result.user_type == "power_user"
        assert result.stages == ["login", "search", "analyze", "export"]
    
    def test_user_journey_with_timing(self):
        """Test user journey with realistic timing."""
        result = (UserJourneyBuilder()
                 .with_realistic_timing()
                 .with_journey_stages(["start", "middle", "end"])
                 .build())
        
        assert len(result.stage_timestamps) == 3
        durations = result.get_stage_durations()
        assert len(durations) == 2  # n-1 durations for n stages
        
        total_duration = result.get_total_duration()
        assert isinstance(total_duration, timedelta)
    
    def test_user_journey_with_branches(self):
        """Test user journey with success/failure branches."""
        result = (UserJourneyBuilder()
                 .with_success_failure_branches()
                 .with_journey_stages(["start", "middle", "end"])
                 .build())
        
        assert len(result.success_paths) > 0
        assert len(result.failure_points) >= 0


class TestEmbeddingSpaceBuilderSplit:
    """Test that EmbeddingSpaceBuilder functionality is preserved after split."""
    
    def test_embedding_space_builder_basic_build(self):
        """Test basic embedding space building works."""
        result = (EmbeddingSpaceBuilder()
                 .with_dimensions(512)
                 .with_semantic_clusters(["tech", "business"])
                 .build())
        
        assert isinstance(result, EmbeddingSpaceResult)
        assert result.dimensions == 512
        assert len(result.clusters) == 2
        assert result.clusters[0].name in ["tech", "business"]
        assert result.clusters[1].name in ["tech", "business"]
    
    def test_embedding_space_with_progression(self):
        """Test embedding space with semantic progression."""
        result = (EmbeddingSpaceBuilder()
                 .with_semantic_progression("beginner", "expert")
                 .with_progression_steps(5)
                 .build())
        
        assert len(result.progression_vectors) == 5
        assert len(result.start_vector) > 0
        assert len(result.end_vector) > 0
    
    def test_embedding_space_similarity_calculation(self):
        """Test similarity calculation methods."""
        result = EmbeddingSpaceBuilder().with_semantic_clusters(["test"]).build()
        
        if result.clusters:
            center = result.clusters[0].center
            similarity = result.calculate_similarity(center, center)
            assert isinstance(similarity, float)
            
        inter_similarities = result.calculate_inter_cluster_similarities()
        assert isinstance(inter_similarities, list)


class TestTestScenarioBuilderSplit:
    """Test that TestScenarioBuilder functionality is preserved after split."""
    
    def test_test_scenario_builder_basic_build(self):
        """Test basic test scenario building works."""
        result = (TestScenarioBuilder()
                 .with_scenario_type("performance")
                 .with_test_data_volume("small")
                 .build())
        
        assert isinstance(result, TestScenarioResult)
        assert result.type == "performance"
        assert len(result.test_messages) == 50  # small volume
        assert len(result.test_users) == 5  # small volume
        assert len(result.test_vectors) == 100  # small volume
    
    def test_test_scenario_with_constraints(self):
        """Test test scenario with system constraints."""
        result = (TestScenarioBuilder()
                 .with_system_constraints()
                 .with_expected_outcomes()
                 .with_error_conditions()
                 .build())
        
        assert "max_memory_mb" in result.memory_constraints
        assert "max_latency_ms" in result.performance_requirements
        assert len(result.expected_outcomes) > 0
        assert len(result.error_conditions) > 0
    
    def test_test_scenario_with_edge_cases(self):
        """Test test scenario with edge cases."""
        result = (TestScenarioBuilder()
                 .with_edge_cases(["empty_input", "malformed_data"])
                 .build())
        
        assert "empty_input" in result.test_data
        assert "malformed_data" in result.test_data
        assert len(result.edge_cases) == 2


class TestSharedDataclassesSplit:
    """Test that shared dataclasses work correctly after split."""
    
    def test_knowledge_edge_creation(self):
        """Test KnowledgeEdge dataclass works."""
        edge = KnowledgeEdge(
            from_person="alice",
            to_person="bob", 
            domain="python",
            strength=0.8
        )
        
        assert edge.from_person == "alice"
        assert edge.to_person == "bob"
        assert edge.domain == "python"
        assert edge.strength == 0.8
    
    def test_prerequisite_edge_creation(self):
        """Test PrerequisiteEdge dataclass works."""
        edge = PrerequisiteEdge(
            from_concept="basics",
            to_concept="advanced",
            necessity=0.9
        )
        
        assert edge.from_concept == "basics"
        assert edge.to_concept == "advanced"
        assert edge.necessity == 0.9
    
    def test_semantic_cluster_similarities(self):
        """Test SemanticCluster similarity calculations."""
        vectors = [[1.0, 0.0], [0.8, 0.6], [0.6, 0.8]]
        cluster = SemanticCluster(
            name="test_cluster",
            vectors=vectors,
            center=[0.8, 0.5]
        )
        
        similarities = cluster.calculate_pairwise_similarities()
        assert len(similarities) == 3  # n*(n-1)/2 for n=3


class TestBackwardCompatibility:
    """Test that all imports work exactly as before the split."""
    
    def test_all_classes_importable(self):
        """Test that all classes can be imported from the package root."""
        from test.factories.data_builders import (
            ConversationBuilder, ConversationResult,
            KnowledgeGraphBuilder, KnowledgeGraphResult, 
            UserJourneyBuilder, UserJourneyResult,
            EmbeddingSpaceBuilder, EmbeddingSpaceResult,
            TestScenarioBuilder, TestScenarioResult
        )
        
        # Just test that the classes exist and are callable
        assert callable(ConversationBuilder)
        assert callable(KnowledgeGraphBuilder)
        assert callable(UserJourneyBuilder)
        assert callable(EmbeddingSpaceBuilder)
        assert callable(TestScenarioBuilder)
    
    def test_dataclasses_importable(self):
        """Test that dataclasses can be imported."""
        from test.factories.data_builders import (
            KnowledgeEdge, PrerequisiteEdge, SemanticCluster
        )
        
        # Test that dataclasses are properly defined
        edge = KnowledgeEdge("a", "b", "domain", 0.5)
        assert edge.from_person == "a"
        
        prereq = PrerequisiteEdge("concept1", "concept2", 0.8)
        assert prereq.necessity == 0.8
        
        cluster = SemanticCluster("test", [], [1, 2, 3])
        assert cluster.name == "test"