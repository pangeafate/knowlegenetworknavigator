"""
Embedding format utilities component.

Contains author extraction, conversion helpers, and formatting utilities.
Pure utility functions with no I/O operations or domain logic.
"""
import math
from typing import List, Dict, Optional, Any
from unittest.mock import Mock


class AuthorExtractor:
    """Utility for extracting authors from embeddings."""
    
    def extract_from_metadata(self, embedding) -> Optional[str]:
        """Extract author from embedding metadata."""
        if hasattr(embedding, 'metadata') and isinstance(embedding.metadata, dict):
            return embedding.metadata.get('author_id')
        return None
    
    def extract_from_message_lookup(self, embedding, messages: List) -> Optional[str]:
        """Extract author via message lookup."""
        if not hasattr(embedding, 'message_id'):
            return None
            
        for message in messages:
            if hasattr(message, 'id') and message.id == embedding.message_id:
                return getattr(message, 'author', None)
        return None


class ProfileConverter:
    """Utility for converting embeddings to profile format."""
    
    def convert_to_profile_format(self, message_embeddings: List, person_id: str) -> List:
        """Convert message embeddings to profile format."""
        profile_embeddings = []
        
        for embedding in message_embeddings:
            profile_embedding = Mock()
            profile_embedding.person_id = person_id
            profile_embedding.vector = embedding.vector
            profile_embedding.message_id = embedding.message_id
            if hasattr(embedding, 'metadata'):
                profile_embedding.metadata = embedding.metadata
            
            profile_embeddings.append(profile_embedding)
        
        return profile_embeddings


class EmbeddingFormatter:
    """Utility for formatting embedding data."""
    
    def format_embedding_summary(self, embedding) -> str:
        """Format embedding summary for display."""
        message_id = getattr(embedding, 'message_id', 'unknown')
        vector_dim = len(getattr(embedding, 'vector', []))
        quality_score = getattr(embedding, 'quality_score', 0.0)
        
        return f"Embedding {message_id}: {vector_dim} dimensions, {quality_score * 100:.1f}% quality"


class EmbeddingFormatUtils:
    """
    Utility component for embedding formatting operations.
    
    Handles author extraction, conversion helpers, and formatting utilities
    without any I/O operations or domain logic.
    """
    
    def __init__(self):
        """Initialize format utils with helper components."""
        self.author_extractor = AuthorExtractor()
        self.profile_converter = ProfileConverter()
        self.embedding_formatter = EmbeddingFormatter()
    
    def get_author_from_embedding(self, embedding, messages: List) -> Optional[str]:
        """
        Extract author ID from embedding using metadata or message lookup.
        
        Args:
            embedding: Embedding object with metadata or message_id
            messages: List of message objects for lookup
            
        Returns:
            Author ID if found, None otherwise
        """
        # Try metadata first
        author_id = self.author_extractor.extract_from_metadata(embedding)
        if author_id:
            return author_id
        
        # Fallback to message lookup
        return self.author_extractor.extract_from_message_lookup(embedding, messages)
    
    def convert_to_profile_embeddings(self, message_embeddings: List, person_id: str) -> List:
        """
        Convert message embeddings to profile embedding format.
        
        Args:
            message_embeddings: List of message embeddings
            person_id: ID of person for profile embeddings
            
        Returns:
            List of profile embeddings
        """
        return self.profile_converter.convert_to_profile_format(
            message_embeddings, person_id
        )
    
    def filter_embeddings_by_quality(self, embeddings: List, min_quality: float) -> List:
        """
        Filter embeddings by minimum quality score.
        
        Args:
            embeddings: List of embeddings with quality_score attribute
            min_quality: Minimum quality threshold
            
        Returns:
            Filtered list of embeddings
        """
        filtered = []
        for embedding in embeddings:
            if hasattr(embedding, 'quality_score') and embedding.quality_score >= min_quality:
                filtered.append(embedding)
        return filtered
    
    def normalize_embedding_vectors(self, embeddings: List) -> List:
        """
        Normalize embedding vectors to unit length.
        
        Args:
            embeddings: List of embeddings with vector attribute
            
        Returns:
            List of embeddings with normalized vectors
        """
        normalized = []
        
        for embedding in embeddings:
            if not hasattr(embedding, 'vector'):
                normalized.append(embedding)
                continue
                
            vector = embedding.vector
            magnitude = math.sqrt(sum(x * x for x in vector))
            
            if magnitude > 0:
                normalized_vector = [x / magnitude for x in vector]
                
                # Create copy with normalized vector
                normalized_embedding = Mock()
                normalized_embedding.vector = normalized_vector
                
                # Copy other attributes
                for attr in ['message_id', 'quality_score', 'metadata']:
                    if hasattr(embedding, attr):
                        setattr(normalized_embedding, attr, getattr(embedding, attr))
                
                normalized.append(normalized_embedding)
            else:
                normalized.append(embedding)
        
        return normalized
    
    def format_embedding_metadata(self, embedding) -> Dict[str, Any]:
        """
        Format embedding metadata for display or storage.
        
        Args:
            embedding: Embedding object with metadata
            
        Returns:
            Formatted metadata dictionary
        """
        formatted = {}
        
        if hasattr(embedding, 'message_id'):
            formatted['message_id'] = embedding.message_id
            
        if hasattr(embedding, 'vector'):
            formatted['vector_dimensions'] = len(embedding.vector)
            
        if hasattr(embedding, 'metadata') and isinstance(embedding.metadata, dict):
            formatted.update(embedding.metadata)
        
        return formatted
    
    def aggregate_person_statistics(self, person_embeddings: List, person_id: str) -> Dict[str, Any]:
        """
        Aggregate statistics for person embeddings.
        
        Args:
            person_embeddings: List of embeddings for a person
            person_id: ID of the person
            
        Returns:
            Dictionary with aggregated statistics
        """
        stats = {
            'person_id': person_id,
            'total_embeddings': len(person_embeddings),
            'average_quality': 0.0,
            'vector_dimensions': 0
        }
        
        if not person_embeddings:
            return stats
        
        # Calculate average quality
        quality_scores = []
        for embedding in person_embeddings:
            if hasattr(embedding, 'quality_score'):
                quality_scores.append(embedding.quality_score)
        
        if quality_scores:
            stats['average_quality'] = sum(quality_scores) / len(quality_scores)
        
        # Get vector dimensions from first embedding
        first_embedding = person_embeddings[0]
        if hasattr(first_embedding, 'vector'):
            stats['vector_dimensions'] = len(first_embedding.vector)
        
        return stats
    
    def format_quality_report(self, quality_data: Dict[str, Any]) -> str:
        """
        Format embedding quality report for display.
        
        Args:
            quality_data: Dictionary with quality metrics
            
        Returns:
            Formatted quality report string
        """
        total = quality_data.get('total_embeddings', 0)
        high_quality = quality_data.get('high_quality_count', 0)
        avg_quality = quality_data.get('average_quality_score', 0.0)
        
        quality_percentage = avg_quality * 100
        
        if quality_percentage >= 80:
            assessment = "Excellent"
        elif quality_percentage >= 60:
            assessment = "Good"
        else:
            assessment = "Needs Improvement"
        
        report = f"""Quality Report:
High Quality: {high_quality}/{total}
Average Quality: {quality_percentage:.1f}%
Assessment: {assessment}"""
        
        return report
    
    def reduce_embedding_dimensions(self, embedding, target_dimensions: int):
        """
        Reduce embedding dimensions by taking first N dimensions.
        
        Args:
            embedding: Embedding object with vector
            target_dimensions: Target number of dimensions
            
        Returns:
            Embedding with reduced dimensions
        """
        if not hasattr(embedding, 'vector'):
            return embedding
        
        reduced_embedding = Mock()
        reduced_embedding.vector = embedding.vector[:target_dimensions]
        
        # Copy other attributes
        for attr in ['message_id', 'quality_score', 'metadata']:
            if hasattr(embedding, attr):
                setattr(reduced_embedding, attr, getattr(embedding, attr))
        
        return reduced_embedding
    
    def validate_embedding_consistency(self, embeddings: List) -> bool:
        """
        Validate that all embeddings have consistent vector dimensions.
        
        Args:
            embeddings: List of embeddings to validate
            
        Returns:
            True if all embeddings have consistent dimensions
        """
        if not embeddings:
            return True
        
        # Check if all embeddings have vectors
        for embedding in embeddings:
            if not hasattr(embedding, 'vector'):
                return False
        
        # Check dimension consistency
        first_dim = len(embeddings[0].vector)
        for embedding in embeddings[1:]:
            if len(embedding.vector) != first_dim:
                return False
        
        return True


# Helper functions for backward compatibility
def get_author_from_embedding(embedding, messages: List) -> Optional[str]:
    """Get author from embedding - utility function."""
    utils = EmbeddingFormatUtils()
    return utils.get_author_from_embedding(embedding, messages)


def convert_to_profile_embeddings(message_embeddings: List, person_id: str) -> List:
    """Convert to profile embeddings - utility function."""
    utils = EmbeddingFormatUtils()
    return utils.convert_to_profile_embeddings(message_embeddings, person_id)