"""
Knowledge graph builder for complex graph test scenarios.

Provides builders for creating realistic knowledge graphs with proper
collaboration patterns, expertise domains, and learning relationships.
"""
import random
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from .shared_dataclasses import (
    PersonFactory, KnowledgeEdge, PrerequisiteEdge, Person
)


@dataclass
class KnowledgeGraphResult:
    """Result of building a knowledge graph."""
    people: List[Person]
    expertise_domains: List[str]
    knowledge_edges: List[KnowledgeEdge]
    prerequisite_edges: List[PrerequisiteEdge]
    milestones: List[str] = field(default_factory=list)
    start_concept: str = ""
    end_concept: str = ""
    clustering_coefficient: float = 0.0
    average_path_length: float = 0.0
    learning_stages: List[str] = field(default_factory=list)
    
    def get_concept_difficulty(self, concept: str) -> float:
        """Get difficulty level of a concept (0.0 to 1.0)."""
        return hash(concept) % 100 / 100.0
    
    def get_progression_edges(self) -> List[PrerequisiteEdge]:
        """Get progression edges showing learning progression."""
        return self.prerequisite_edges


class KnowledgeGraphBuilder:
    """Builder for knowledge graph scenarios."""
    
    def __init__(self):
        self._people_count = 10
        self._expertise_domains = ["general"]
        self._collaboration_pattern = "random"
        self._has_knowledge_transfer = False
        self._learning_path = None
        self._milestones = []
        self._has_prerequisites = False
        self._has_difficulty = False
    
    def with_people(self, count: int) -> 'KnowledgeGraphBuilder':
        self._people_count = count
        return self
    
    def with_expertise_domains(self, domains: List[str]) -> 'KnowledgeGraphBuilder':
        self._expertise_domains = domains
        return self
    
    def with_collaboration_patterns(self, pattern: str) -> 'KnowledgeGraphBuilder':
        self._collaboration_pattern = pattern
        return self
    
    def with_knowledge_transfer_edges(self) -> 'KnowledgeGraphBuilder':
        self._has_knowledge_transfer = True
        return self
    
    def with_learning_path(self, start: str, end: str) -> 'KnowledgeGraphBuilder':
        self._learning_path = (start, end)
        return self
    
    def with_milestones(self, milestones: List[str]) -> 'KnowledgeGraphBuilder':
        self._milestones = milestones
        return self
    
    def with_prerequisite_relationships(self) -> 'KnowledgeGraphBuilder':
        self._has_prerequisites = True
        return self
    
    def with_difficulty_progression(self) -> 'KnowledgeGraphBuilder':
        self._has_difficulty = True
        return self
    
    def from_user_journey(self, journey: 'UserJourneyResult') -> 'KnowledgeGraphBuilder':
        self._milestones = journey.stages
        return self
    
    def with_learning_relationships(self) -> 'KnowledgeGraphBuilder':
        self._has_prerequisites = True
        return self
    
    def build(self) -> KnowledgeGraphResult:
        # Create people with expertise
        people = self._create_expert_people()
        
        # Create knowledge transfer edges
        knowledge_edges = []
        if self._has_knowledge_transfer:
            knowledge_edges = self._create_knowledge_edges(people)
        
        # Create prerequisite relationships
        prerequisite_edges = []
        if self._has_prerequisites:
            prerequisite_edges = self._create_prerequisite_edges()
        
        # Calculate graph properties
        clustering_coeff = self._calculate_clustering_coefficient()
        avg_path_length = self._calculate_average_path_length()
        
        start_concept = self._learning_path[0] if self._learning_path else ""
        end_concept = self._learning_path[1] if self._learning_path else ""
        
        return KnowledgeGraphResult(
            people=people,
            expertise_domains=self._expertise_domains,
            knowledge_edges=knowledge_edges,
            prerequisite_edges=prerequisite_edges,
            milestones=self._milestones,
            start_concept=start_concept,
            end_concept=end_concept,
            clustering_coefficient=clustering_coeff,
            average_path_length=avg_path_length,
            learning_stages=self._milestones  # Use milestones as learning stages
        )
    
    def _create_expert_people(self) -> List[Person]:
        people = []
        for i in range(self._people_count):
            # Assign expertise domains
            domain_count = random.randint(1, min(3, len(self._expertise_domains)))
            person_domains = random.sample(self._expertise_domains, domain_count)
            
            person = PersonFactory.create_with_expertise(1, person_domains[0])[0]
            # Add additional domains to expertise_areas if person has them
            if hasattr(person, 'expertise_areas'):
                person.expertise_areas.extend(person_domains[1:])
            
            people.append(person)
        
        return people
    
    def _create_knowledge_edges(self, people: List[Person]) -> List[KnowledgeEdge]:
        edges = []
        
        for domain in self._expertise_domains:
            # Find experts and learners in this domain
            domain_people = [p for p in people if hasattr(p, 'expertise_areas') and domain in getattr(p, 'expertise_areas', [])]
            
            # Create knowledge transfer edges
            for expert in domain_people:
                # Expert might teach others
                potential_learners = [p for p in people if p != expert]
                learner_count = random.randint(1, min(3, len(potential_learners)))
                learners = random.sample(potential_learners, learner_count)
                
                for learner in learners:
                    strength = random.uniform(0.3, 1.0)
                    edge = KnowledgeEdge(
                        from_person=expert.user_id,
                        to_person=learner.user_id,
                        domain=domain,
                        strength=strength
                    )
                    edges.append(edge)
        
        return edges
    
    def _create_prerequisite_edges(self) -> List[PrerequisiteEdge]:
        edges = []
        
        if not self._milestones:
            return edges
        
        # Create prerequisite chain
        for i in range(len(self._milestones) - 1):
            necessity = random.uniform(0.7, 1.0)  # High necessity for sequential learning
            edge = PrerequisiteEdge(
                from_concept=self._milestones[i],
                to_concept=self._milestones[i + 1],
                necessity=necessity
            )
            edges.append(edge)
        
        # Add some additional cross-prerequisites
        if len(self._milestones) > 3:
            for i in range(len(self._milestones) - 2):
                if random.random() < 0.3:  # 30% chance of skip-level prerequisite
                    necessity = random.uniform(0.3, 0.7)
                    edge = PrerequisiteEdge(
                        from_concept=self._milestones[i],
                        to_concept=self._milestones[i + 2],
                        necessity=necessity
                    )
                    edges.append(edge)
        
        return edges
    
    def _calculate_clustering_coefficient(self) -> float:
        if self._collaboration_pattern == "small_world":
            return random.uniform(0.4, 0.8)
        elif self._collaboration_pattern == "dense":
            return random.uniform(0.7, 0.9)
        else:
            return random.uniform(0.1, 0.4)
    
    def _calculate_average_path_length(self) -> float:
        if self._collaboration_pattern == "small_world":
            return random.uniform(2.5, 4.0)
        elif self._collaboration_pattern == "star":
            return random.uniform(2.0, 2.5)
        else:
            return random.uniform(3.0, 6.0)