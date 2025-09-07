"""
Semantic analysis utilities for pipeline integration tests.

Helper functions for analyzing text content, extracting semantic features,
and calculating technical scores. Shared utilities for pipeline testing
across different test modules.

GL-RDD Compliance: < 200 lines, single responsibility (semantic utilities).
"""
import re
from typing import List
from src.domain.entities.message import Message


class SemanticAnalysisUtils:
    """Utilities for semantic analysis in pipeline tests."""

    @staticmethod
    def generate_semantic_embedding(text: str) -> List[float]:
        """
        Generate a realistic semantic embedding for testing.
        
        Creates embeddings that reflect semantic similarity based on content analysis.
        Used for validating embedding generation without requiring actual model inference.
        """
        # Base embedding with text-based variations
        base_embedding = [0.1] * 384  # LaBSE-like dimensionality
        
        # Semantic adjustments based on content
        text_lower = text.lower()
        
        # Technical content indicators
        if 'machine learning' in text_lower or 'ml' in text_lower:
            base_embedding[0] += 0.3
            base_embedding[10] += 0.2
        
        if 'python' in text_lower:
            base_embedding[1] += 0.4
            base_embedding[15] += 0.25
        
        if 'data' in text_lower:
            base_embedding[2] += 0.35
            base_embedding[20] += 0.15
        
        if 'classification' in text_lower or 'classifier' in text_lower:
            base_embedding[3] += 0.3
            base_embedding[25] += 0.2
        
        # Question vs answer patterns
        if '?' in text:
            base_embedding[5] += 0.2  # Question indicator
        
        if any(word in text_lower for word in ['recommend', 'suggest', 'try', 'use']):
            base_embedding[6] += 0.25  # Advice indicator
        
        # Normalize to reasonable range
        embedding = [max(-1.0, min(1.0, val)) for val in base_embedding]
        return embedding

    @staticmethod
    def has_technical_terms(text: str) -> bool:
        """Check if text contains technical terminology."""
        technical_terms = [
            'machine learning', 'scikit-learn', 'python', 'classification',
            'random forest', 'svm', 'xgboost', 'hyperparameter', 'cross validation',
            'gridsearch', 'feature', 'model', 'algorithm', 'data'
        ]
        text_lower = text.lower()
        return any(term in text_lower for term in technical_terms)

    @staticmethod
    def extract_expertise_areas(messages: List[Message], person_name: str) -> List[str]:
        """Extract expertise areas for a person based on their messages."""
        person_messages = [msg for msg in messages if msg.author_name == person_name]
        expertise_areas = []
        
        for message in person_messages:
            text_lower = message.text.lower()
            
            # Machine Learning expertise
            if any(term in text_lower for term in ['scikit-learn', 'random forest', 'svm', 'classification']):
                expertise_areas.append('Machine Learning')
            
            # Python expertise  
            if 'python' in text_lower:
                expertise_areas.append('Python Programming')
            
            # Data Science expertise
            if any(term in text_lower for term in ['data', 'dataset', 'features', 'samples']):
                expertise_areas.append('Data Science')
            
            # Advanced ML expertise
            if any(term in text_lower for term in ['xgboost', 'hyperparameter', 'gridsearch']):
                expertise_areas.append('Advanced Machine Learning')
        
        return list(set(expertise_areas))

    @staticmethod
    def calculate_technical_score(text: str) -> float:
        """Calculate technical sophistication score for text content."""
        technical_terms = [
            'machine learning', 'scikit-learn', 'randomforestclassifier',
            'preprocessing', 'cross_validation', 'stratifiedkfold',
            'feature_importances_', 'gridsearchcv', 'hyperparameter',
            'xgboost', 'structured data'
        ]
        
        score = 0.0
        text_lower = text.lower()
        
        for term in technical_terms:
            if term in text_lower:
                score += 0.1
        
        # Bonus for code-like patterns
        if re.search(r'\b\w+\.\w+', text):  # Method calls like rf.feature_importances_
            score += 0.2
        
        if re.search(r'\d+[kK]', text):  # Numbers like 50k
            score += 0.1
        
        return min(1.0, score)

    @staticmethod
    def extract_keywords(text: str) -> List[str]:
        """Extract relevant keywords from text content."""
        # Common technical terms in the domain
        technical_terms = [
            'machine learning', 'python', 'scikit-learn', 'classification',
            'random forest', 'svm', 'data', 'features', 'model', 'algorithm',
            'hyperparameter', 'cross validation', 'xgboost', 'gridsearch'
        ]
        
        # Extract important words (longer than 3 chars, not common words)
        words = re.findall(r'\b\w{4,}\b', text.lower())
        common_words = {'that', 'this', 'with', 'from', 'they', 'have', 'will', 'been', 'what', 'when', 'where'}
        important_words = [word for word in words if word not in common_words][:10]
        
        # Combine technical terms found in text with important words
        found_technical = [term for term in technical_terms if term in text.lower()]
        
        return list(set(found_technical + important_words))