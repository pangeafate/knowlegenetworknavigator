"""
Test module for DataBuilder classes following TDD principles.

This test module verifies that builders can create complex test scenarios
with proper relationships, constraints, and realistic patterns.
"""
import pytest
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any

from test.factories.data_builders import (
    ConversationBuilder, KnowledgeGraphBuilder, UserJourneyBuilder,
    EmbeddingSpaceBuilder, TestScenarioBuilder
)
from src.domain.entities.message import Message
from src.domain.entities.person import Person
from src.infrastructure.databases.qdrant.vector_models import MessageVector, PersonVector


class TestConversationBuilder:
    """Test ConversationBuilder for complex conversation scenarios."""
    
    def test_build_technical_discussion(self):
        """Test building a realistic technical discussion."""
        conversation = (ConversationBuilder()
                       .with_topic("Python async programming")
                       .with_participants(4)
                       .with_duration_hours(3)
                       .with_expertise_levels({"beginner": 1, "intermediate": 2, "expert": 1})
                       .with_message_types({"question": 0.3, "answer": 0.4, "discussion": 0.3})
                       .build())
        
        assert len(conversation.messages) >= 15  # At least 15 messages in 3 hours
        assert len(conversation.participants) == 4
        assert conversation.topic == "Python async programming"
        
        # Check expertise distribution
        expert_messages = [msg for msg in conversation.messages if "async" in msg.content.lower() or "await" in msg.content.lower()]
        assert len(expert_messages) > 0
        
        # Check message flow (questions followed by answers)
        question_indices = [i for i, msg in enumerate(conversation.messages) if "?" in msg.content]
        for q_idx in question_indices[:3]:  # Check first 3 questions
            # Should be followed by an answer within next few messages
            next_messages = conversation.messages[q_idx+1:q_idx+4]
            has_answer = any("answer" in msg.content.lower() or 
                           "solution" in msg.content.lower() or
                           "try" in msg.content.lower() for msg in next_messages)
    
    def test_build_multilingual_conversation(self):
        """Test building conversation with multiple languages."""
        conversation = (ConversationBuilder()
                       .with_topic("International collaboration")
                       .with_participants(3)
                       .with_languages(["en", "es", "fr"])
                       .with_translation_patterns()
                       .build())
        
        assert len(conversation.participants) == 3
        
        # Should have messages in different languages
        message_contents = [msg.content for msg in conversation.messages]
        has_english = any("hello" in content.lower() or "thanks" in content.lower() for content in message_contents)
        has_spanish = any("hola" in content.lower() or "gracias" in content.lower() for content in message_contents)
        has_french = any("bonjour" in content.lower() or "merci" in content.lower() for content in message_contents)
        
        # At least 2 languages should be present
        language_count = sum([has_english, has_spanish, has_french])
        assert language_count >= 2
    
    def test_build_conversation_with_conflict(self):
        """Test building a conversation with disagreement and resolution."""
        conversation = (ConversationBuilder()
                       .with_topic("Technology choices")
                       .with_participants(5)
                       .with_conflict_pattern("disagreement_resolution")
                       .with_emotional_progression("neutral", "heated", "resolved")
                       .build())
        
        assert len(conversation.participants) == 5
        
        # Should have disagreement indicators
        contents = [msg.content.lower() for msg in conversation.messages]
        disagreement_indicators = ["disagree", "wrong", "but", "however", "actually"]
        has_disagreement = any(indicator in " ".join(contents) for indicator in disagreement_indicators)
        assert has_disagreement
        
        # Should have resolution indicators later in conversation
        later_messages = contents[len(contents)//2:]
        resolution_indicators = ["agree", "compromise", "solution", "resolved", "understand"]
        has_resolution = any(indicator in " ".join(later_messages) for indicator in resolution_indicators)


class TestKnowledgeGraphBuilder:
    """Test KnowledgeGraphBuilder for complex graph scenarios."""
    
    def test_build_expertise_network(self):
        """Test building a network of people with expertise relationships."""
        graph = (KnowledgeGraphBuilder()
                .with_people(20)
                .with_expertise_domains(["Python", "Machine Learning", "Web Dev", "Data Science"])
                .with_collaboration_patterns("small_world")
                .with_knowledge_transfer_edges()
                .build())
        
        assert len(graph.people) == 20
        assert len(graph.expertise_domains) == 4
        
        # Check that people have expertise
        total_expertise = sum(len(person.expertise_areas) for person in graph.people)
        assert total_expertise > 20  # More expertise than people
        
        # Check small-world properties
        assert graph.clustering_coefficient > 0.3
        assert graph.average_path_length < 4
        
        # Check knowledge transfer edges exist
        assert len(graph.knowledge_edges) > 0
        
    def test_build_learning_progression_graph(self):
        """Test building a graph showing learning progression."""
        graph = (KnowledgeGraphBuilder()
                .with_learning_path("Beginner Python", "Advanced Python")
                .with_milestones(["Variables", "Functions", "Classes", "Async", "Metaprogramming"])
                .with_prerequisite_relationships()
                .with_difficulty_progression()
                .build())
        
        assert len(graph.milestones) == 5
        assert graph.start_concept == "Beginner Python"
        assert graph.end_concept == "Advanced Python"
        
        # Check prerequisite relationships
        prerequisites = graph.prerequisite_edges
        assert len(prerequisites) > 0
        
        # Variables should be prerequisite for Functions
        var_to_func = any(edge.from_concept == "Variables" and edge.to_concept == "Functions" 
                         for edge in prerequisites)
        assert var_to_func
        
        # Check difficulty progression
        concept_difficulties = {concept: graph.get_concept_difficulty(concept) 
                              for concept in graph.milestones}
        assert concept_difficulties["Variables"] < concept_difficulties["Metaprogramming"]


class TestUserJourneyBuilder:
    """Test UserJourneyBuilder for user experience scenarios."""
    
    def test_build_onboarding_journey(self):
        """Test building a realistic user onboarding journey."""
        journey = (UserJourneyBuilder()
                  .with_user_type("new_developer")
                  .with_journey_stages(["discovery", "signup", "first_use", "engagement", "mastery"])
                  .with_realistic_timing()
                  .with_success_failure_branches()
                  .build())
        
        assert len(journey.stages) == 5
        assert journey.user_type == "new_developer"
        
        # Should have realistic timing between stages
        stage_durations = journey.get_stage_durations()
        assert all(duration.total_seconds() > 0 for duration in stage_durations)
        
        # Should have both success and failure paths
        assert len(journey.success_paths) > 0
        assert len(journey.failure_points) > 0
        
        # First use should come before mastery
        discovery_time = journey.get_stage_timestamp("discovery")
        mastery_time = journey.get_stage_timestamp("mastery")
        assert discovery_time < mastery_time
    
    def test_build_expert_workflow(self):
        """Test building an expert user workflow."""
        journey = (UserJourneyBuilder()
                  .with_user_type("power_user")
                  .with_workflow_pattern("efficient_batch_processing")
                  .with_shortcuts_and_optimizations()
                  .with_advanced_features()
                  .build())
        
        assert journey.user_type == "power_user"
        assert len(journey.shortcuts_used) > 0
        assert len(journey.advanced_features) > 0
        
        # Power users should have shorter overall journey time
        total_duration = journey.get_total_duration()
        assert total_duration < timedelta(hours=2)  # Efficient workflow


class TestEmbeddingSpaceBuilder:
    """Test EmbeddingSpaceBuilder for semantic space scenarios."""
    
    def test_build_semantic_clusters(self):
        """Test building semantic clusters in embedding space."""
        space = (EmbeddingSpaceBuilder()
                .with_dimensions(768)
                .with_semantic_clusters(["technology", "biology", "literature"])
                .with_cluster_separation(0.3)
                .with_intra_cluster_similarity(0.8)
                .with_realistic_noise(0.1)
                .build())
        
        assert space.dimensions == 768
        assert len(space.clusters) == 3
        
        # Check cluster properties
        for cluster in space.clusters:
            assert len(cluster.vectors) > 5  # Each cluster has multiple vectors
            
            # Check intra-cluster similarity
            similarities = cluster.calculate_pairwise_similarities()
            avg_similarity = sum(similarities) / len(similarities)
            assert avg_similarity > 0.7  # High intra-cluster similarity
        
        # Check inter-cluster separation
        inter_cluster_similarities = space.calculate_inter_cluster_similarities()
        assert all(sim < 0.5 for sim in inter_cluster_similarities)  # Low inter-cluster similarity
    
    def test_build_progressive_semantic_space(self):
        """Test building space with semantic progression."""
        space = (EmbeddingSpaceBuilder()
                .with_dimensions(384)
                .with_semantic_progression("novice", "expert")
                .with_progression_steps(10)
                .with_branching_paths(["theoretical", "practical"])
                .build())
        
        assert space.dimensions == 384
        assert len(space.progression_vectors) == 10
        
        # Check progression property
        similarities_to_start = [
            space.calculate_similarity(space.start_vector, vec)
            for vec in space.progression_vectors
        ]
        
        # Similarity to start should decrease along progression
        assert similarities_to_start[0] > similarities_to_start[-1]
        
        # Check branching paths
        assert len(space.branching_paths) == 2
        theoretical_path = space.branching_paths["theoretical"]
        practical_path = space.branching_paths["practical"]
        
        # Paths should diverge from each other
        path_similarity = space.calculate_similarity(theoretical_path[-1], practical_path[-1])
        assert path_similarity < 0.6


class TestTestScenarioBuilder:
    """Test TestScenarioBuilder for complete test scenarios."""
    
    def test_build_integration_test_scenario(self):
        """Test building complete integration test scenario."""
        scenario = (TestScenarioBuilder()
                   .with_scenario_type("message_processing_pipeline")
                   .with_test_data_volume("medium")  # 1000s of messages
                   .with_realistic_user_behavior()
                   .with_system_constraints()
                   .with_expected_outcomes()
                   .build())
        
        assert scenario.type == "message_processing_pipeline"
        assert len(scenario.test_messages) >= 500  # Medium volume
        assert len(scenario.test_users) >= 10
        
        # Should have realistic behavior patterns
        assert scenario.message_frequency_distribution is not None
        assert scenario.user_activity_patterns is not None
        
        # Should have system constraints
        assert scenario.memory_constraints is not None
        assert scenario.performance_requirements is not None
        
        # Should have expected outcomes
        assert len(scenario.expected_outcomes) > 0
    
    def test_build_performance_test_scenario(self):
        """Test building performance test scenario."""
        scenario = (TestScenarioBuilder()
                   .with_scenario_type("vector_search_performance")
                   .with_test_data_volume("large")  # 10000s of vectors
                   .with_load_patterns("gradual_ramp_up")
                   .with_performance_targets({"latency": 100, "throughput": 1000})
                   .build())
        
        assert scenario.type == "vector_search_performance"
        assert len(scenario.test_vectors) >= 5000  # Large volume
        
        # Check load patterns
        assert scenario.load_pattern == "gradual_ramp_up"
        assert scenario.ramp_up_duration is not None
        
        # Check performance targets
        assert scenario.performance_targets["latency"] == 100
        assert scenario.performance_targets["throughput"] == 1000
    
    def test_build_edge_case_scenario(self):
        """Test building edge case test scenario."""
        scenario = (TestScenarioBuilder()
                   .with_scenario_type("edge_cases")
                   .with_edge_cases(["empty_input", "malformed_data", "memory_pressure"])
                   .with_error_conditions()
                   .with_recovery_expectations()
                   .build())
        
        assert scenario.type == "edge_cases"
        assert len(scenario.edge_cases) == 3
        
        # Should have error conditions
        assert len(scenario.error_conditions) > 0
        
        # Should have recovery expectations
        assert len(scenario.recovery_expectations) > 0
        
        # Each edge case should have corresponding test data
        for edge_case in scenario.edge_cases:
            assert edge_case in scenario.test_data
            assert len(scenario.test_data[edge_case]) > 0


class TestBuilderPatternIntegration:
    """Test integration between different builders."""
    
    def test_conversation_with_embeddings(self):
        """Test building conversation with corresponding embeddings."""
        # First build conversation
        conversation = (ConversationBuilder()
                       .with_topic("Machine Learning")
                       .with_participants(3)
                       .build())
        
        # Then build corresponding embedding space
        embedding_space = (EmbeddingSpaceBuilder()
                          .from_conversation(conversation)
                          .with_semantic_coherence()
                          .build())
        
        assert len(embedding_space.message_vectors) == len(conversation.messages)
        
        # Embeddings should have semantic coherence for ML topic
        ml_similarities = []
        for i in range(len(embedding_space.message_vectors)):
            for j in range(i+1, min(i+5, len(embedding_space.message_vectors))):
                sim = embedding_space.calculate_similarity(
                    embedding_space.message_vectors[i].vector_embedding,
                    embedding_space.message_vectors[j].vector_embedding
                )
                ml_similarities.append(sim)
        
        avg_similarity = sum(ml_similarities) / len(ml_similarities)
        assert avg_similarity > 0.4  # Coherent conversation should have decent similarity
    
    def test_user_journey_with_knowledge_graph(self):
        """Test building user journey with corresponding knowledge graph."""
        # Build user learning journey
        journey = (UserJourneyBuilder()
                  .with_user_type("learning_developer")
                  .with_journey_stages(["beginner", "intermediate", "advanced"])
                  .build())
        
        # Build corresponding knowledge graph
        knowledge_graph = (KnowledgeGraphBuilder()
                         .from_user_journey(journey)
                         .with_learning_relationships()
                         .build())
        
        # Knowledge graph should reflect journey stages
        assert len(knowledge_graph.learning_stages) == 3
        
        # Should have progression edges
        progression_edges = knowledge_graph.get_progression_edges()
        assert len(progression_edges) >= 2  # beginner->intermediate->advanced