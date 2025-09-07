"""
Expertise area detection for person profile building.

This module provides functionality to detect expertise areas from
message embeddings using clustering techniques.
"""
from typing import List
import numpy as np
from sklearn.cluster import KMeans


class ExpertiseDetector:
    """
    Detects expertise areas from message embeddings using clustering.
    
    Uses K-means clustering to group similar message embeddings and
    infer expertise areas from the clusters.
    """
    
    def __init__(self, max_clusters: int = 5):
        """
        Initialize expertise detector.
        
        Args:
            max_clusters: Maximum number of clusters for expertise detection
        """
        self.max_clusters = max_clusters
    
    def detect_expertise_areas(self, embeddings: List[List[float]]) -> List[str]:
        """
        Detect expertise areas using clustering of embeddings.
        
        Args:
            embeddings: List of message embeddings
            
        Returns:
            List[str]: Identified expertise areas
            
        Raises:
            ValueError: If no embeddings provided
        """
        if not embeddings:
            raise ValueError("Must provide at least one embedding")
            
        if len(embeddings) == 1:
            return ["general_communication"]
        
        # Determine optimal number of clusters
        n_clusters = min(self.max_clusters, len(embeddings))
        if n_clusters < 2:
            return ["general_communication"]
        
        # Perform clustering
        embeddings_array = np.array(embeddings)
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        cluster_labels = kmeans.fit_predict(embeddings_array)
        
        # Generate expertise area names based on clusters
        expertise_areas = []
        for cluster_id in range(n_clusters):
            cluster_messages_count = np.sum(cluster_labels == cluster_id)
            if cluster_messages_count > 0:
                # For now, use generic names. In real implementation,
                # this could use topic modeling or keyword extraction
                expertise_areas.append(f"expertise_cluster_{cluster_id}")
        
        return expertise_areas if expertise_areas else ["general_communication"]