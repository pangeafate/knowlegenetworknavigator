"""
Embedding generators for Knowledge Network Navigator.

This module provides services for generating embeddings from domain entities:
- MessageEmbedder: Processes Message objects into vector embeddings
- MessageEmbedding: Data structure for embedding results
- TextPreprocessor: Handles text cleaning for embeddings
"""

from .message_embedder import MessageEmbedder, EncoderProtocol
from .message_embedding import MessageEmbedding
from .text_preprocessor import TextPreprocessor

__all__ = [
    'MessageEmbedder',
    'MessageEmbedding', 
    'TextPreprocessor',
    'EncoderProtocol'
]