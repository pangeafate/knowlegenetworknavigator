"""
Shared helper methods for pipeline integration tests.

Provides reusable utilities for testing the complete data pipeline,
including semantic embedding generation, expertise analysis, and 
technical content scoring.
"""
import re
from typing import List

import numpy as np

from src.domain.entities.message import Message


class PipelineTestHelpers:
    """Shared helper methods for pipeline testing."""
    
    @staticmethod
    def generate_semantic_embedding(text: str) -> List[float]:
        """Generate a realistic semantic embedding for text."""
        # Simulate semantic embedding based on text content
        np.random.seed(hash(text) & 0x7fffffff)  # Deterministic but text-dependent
        
        # Base embedding
        embedding = np.random.normal(0, 1, 768)
        
        # Add semantic bias based on content
        if any(term in text.lower() for term in ["machine learning", "ml", "classification"]):
            # ML-related bias
            ml_bias = np.random.normal(0.3, 0.1, 768)
            embedding += ml_bias
            
        if any(term in text.lower() for term in ["python", "scikit-learn", "xgboost", "random forest"]):
            # Python/tech bias
            tech_bias = np.random.normal(0.2, 0.1, 768)
            embedding += tech_bias
            
        if any(term in text.lower() for term in ["data", "features", "samples", "dataset"]):
            # Data science bias
            data_bias = np.random.normal(0.15, 0.1, 768)
            embedding += data_bias
        
        # Normalize to unit vector
        embedding = embedding / np.linalg.norm(embedding)
        return embedding.tolist()
    
    @staticmethod
    def has_technical_terms(text: str) -> bool:
        """Check if text contains technical terms."""
        technical_terms = [
            "machine learning", "classification", "scikit-learn", "randomforest",
            "xgboost", "hyperparameter", "cross_validation", "feature", "algorithm"
        ]
        return any(term in text.lower() for term in technical_terms)
    
    @staticmethod
    def extract_expertise_areas(messages: List[Message], person_name: str) -> List[str]:
        """Extract expertise areas from a person's messages."""
        person_messages = [msg for msg in messages if msg.author == person_name]
        all_text = " ".join(msg.content.lower() for msg in person_messages)
        
        expertise_areas = []
        if "python" in all_text or "scikit-learn" in all_text:
            expertise_areas.append("Python")
        if "machine learning" in all_text or "classification" in all_text:
            expertise_areas.append("Machine Learning")
        if "data" in all_text and ("feature" in all_text or "sample" in all_text):
            expertise_areas.append("Data Science")
        if "xgboost" in all_text or "random forest" in all_text:
            expertise_areas.append("Advanced Algorithms")
            
        return expertise_areas
    
    @staticmethod
    def calculate_technical_score(text: str) -> float:
        """Calculate technical sophistication score for message."""
        technical_indicators = [
            "randomforestclassifier", "labelencoder", "stratifiedkfold", 
            "feature_importances_", "gridsearchcv", "hyperparameter",
            "cross_validation", "xgboost", "scikit-learn"
        ]
        
        matches = sum(1 for indicator in technical_indicators if indicator in text.lower())
        technical_words = len([word for word in text.lower().split() 
                             if len(word) > 8 and word.isalpha()])  # Long technical words
        
        # Normalize score between 0 and 1
        score = min(1.0, (matches * 0.3 + technical_words * 0.05))
        return score
    
    @staticmethod
    def extract_keywords(text: str) -> List[str]:
        """Extract key terms from message content."""
        # Technical terms
        technical_terms = re.findall(
            r'\b(?:machine learning|scikit-learn|xgboost|python|classification|randomforest|data science|hyperparameter)\b', 
            text.lower()
        )
        
        # Important nouns (simplified)
        important_words = re.findall(
            r'\b(?:algorithm|model|feature|dataset|sample|prediction|accuracy|performance)\b', 
            text.lower()
        )
        
        return list(set(technical_terms + important_words))


class MockDataGenerator:
    """Generate mock data for pipeline testing."""
    
    @staticmethod
    def create_mock_neo4j_response(query_type: str) -> dict:
        """Create mock Neo4j response based on query type."""
        if query_type == "person_query":
            return {
                "records": [
                    {"p.name": "Alice Johnson", "p.message_count": 3},
                    {"p.name": "Bob Smith", "p.message_count": 2}, 
                    {"p.name": "Carol Davis", "p.message_count": 1}
                ]
            }
        elif query_type == "message_query":
            return {
                "records": [
                    {"m.content": "I'm working on ML", "m.author": "Alice Johnson"},
                    {"m.content": "Use RandomForest", "m.author": "Bob Smith"},
                    {"m.content": "Try XGBoost", "m.author": "Carol Davis"}
                ]
            }
        return {"records": []}
    
    @staticmethod
    def create_mock_qdrant_search_result(similarity: float = 0.85) -> dict:
        """Create mock Qdrant search result."""
        return {
            "result": [
                {
                    "id": "msg_1",
                    "score": similarity,
                    "payload": {
                        "author": "Bob Smith",
                        "content": "Yes! I've used scikit-learn extensively",
                        "expertise_areas": ["Machine Learning", "Python"]
                    }
                }
            ]
        }