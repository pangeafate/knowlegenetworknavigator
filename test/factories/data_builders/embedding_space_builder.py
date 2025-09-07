"""
Embedding space builder for complex embedding space test scenarios.

Provides builders for creating realistic embedding spaces with semantic clusters,
progression vectors, and branching paths for testing vector operations.
"""
import random
from dataclasses import dataclass, field
from typing import List, Dict, Optional

from .shared_dataclasses import EmbeddingFactory, SemanticCluster, MessageVector
from .conversation_builder import ConversationResult


@dataclass
class EmbeddingSpaceResult:
    """Result of building an embedding space."""
    dimensions: int
    clusters: List[SemanticCluster]
    progression_vectors: List[List[float]] = field(default_factory=list)
    start_vector: List[float] = field(default_factory=list)
    end_vector: List[float] = field(default_factory=list)
    branching_paths: Dict[str, List[List[float]]] = field(default_factory=dict)
    message_vectors: List[MessageVector] = field(default_factory=list)
    
    def calculate_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        import numpy as np
        return float(np.dot(vec1, vec2))
    
    def calculate_inter_cluster_similarities(self) -> List[float]:
        similarities = []
        for i in range(len(self.clusters)):
            for j in range(i+1, len(self.clusters)):
                sim = self.calculate_similarity(self.clusters[i].center, self.clusters[j].center)
                similarities.append(sim)
        return similarities


class EmbeddingSpaceBuilder:
    """Builder for embedding space scenarios."""
    
    def __init__(self):
        self._dimensions = 768
        self._cluster_names = ["general"]
        self._cluster_separation = 0.5
        self._intra_cluster_similarity = 0.8
        self._noise_level = 0.1
        self._progression = None
        self._progression_steps = 5
        self._branching_paths = {}
        self._conversation = None
        self._semantic_coherence = False
    
    def with_dimensions(self, dimensions: int) -> 'EmbeddingSpaceBuilder':
        self._dimensions = dimensions
        return self
    
    def with_semantic_clusters(self, cluster_names: List[str]) -> 'EmbeddingSpaceBuilder':
        self._cluster_names = cluster_names
        return self
    
    def with_cluster_separation(self, separation: float) -> 'EmbeddingSpaceBuilder':
        self._cluster_separation = separation
        return self
    
    def with_intra_cluster_similarity(self, similarity: float) -> 'EmbeddingSpaceBuilder':
        self._intra_cluster_similarity = similarity
        return self
    
    def with_realistic_noise(self, noise_level: float) -> 'EmbeddingSpaceBuilder':
        self._noise_level = noise_level
        return self
    
    def with_semantic_progression(self, start: str, end: str) -> 'EmbeddingSpaceBuilder':
        self._progression = (start, end)
        return self
    
    def with_progression_steps(self, steps: int) -> 'EmbeddingSpaceBuilder':
        self._progression_steps = steps
        return self
    
    def with_branching_paths(self, paths: List[str]) -> 'EmbeddingSpaceBuilder':
        for path in paths:
            self._branching_paths[path] = []
        return self
    
    def from_conversation(self, conversation: ConversationResult) -> 'EmbeddingSpaceBuilder':
        self._conversation = conversation
        return self
    
    def with_semantic_coherence(self) -> 'EmbeddingSpaceBuilder':
        self._semantic_coherence = True
        return self
    
    def build(self) -> EmbeddingSpaceResult:
        # Create semantic clusters
        clusters = self._create_semantic_clusters()
        
        # Create progression vectors if specified
        progression_vectors = []
        start_vector = []
        end_vector = []
        
        if self._progression:
            progression_vectors = EmbeddingFactory.create_semantic_progression(
                self._progression[0], self._progression[1], self._progression_steps
            )
            start_vector = progression_vectors[0] if progression_vectors else []
            end_vector = progression_vectors[-1] if progression_vectors else []
        
        # Create branching paths
        branching_paths = {}
        for path_name in self._branching_paths.keys():
            if start_vector:
                path_vectors = EmbeddingFactory.create_similar_vectors(
                    start_vector, 5, (0.6, 0.8)
                )
                branching_paths[path_name] = path_vectors
        
        # Create message vectors if from conversation
        message_vectors = []
        if self._conversation and self._semantic_coherence:
            message_vectors = EmbeddingFactory.create_conversation_embeddings(
                thread_id="conversation_thread",
                message_count=len(self._conversation.messages)
            )
        
        return EmbeddingSpaceResult(
            dimensions=self._dimensions,
            clusters=clusters,
            progression_vectors=progression_vectors,
            start_vector=start_vector,
            end_vector=end_vector,
            branching_paths=branching_paths,
            message_vectors=message_vectors
        )
    
    def _create_semantic_clusters(self) -> List[SemanticCluster]:
        clusters = []
        
        for cluster_name in self._cluster_names:
            # Create cluster center
            center = EmbeddingFactory.create_normalized_vector(self._dimensions)
            
            # Create vectors around center
            vector_count = random.randint(8, 20)
            similarity_range = (self._intra_cluster_similarity - 0.1, 
                              self._intra_cluster_similarity + 0.1)
            cluster_vectors = EmbeddingFactory.create_similar_vectors(
                center, vector_count, similarity_range
            )
            
            cluster = SemanticCluster(
                name=cluster_name,
                vectors=cluster_vectors,
                center=center
            )
            clusters.append(cluster)
        
        return clusters