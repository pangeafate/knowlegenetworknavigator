"""
Message Embedder Service for Knowledge Network Navigator.

Processes domain Message objects into embeddings using LaBSE encoder
with text preprocessing for HTML cleaning and emoji handling.
"""
import logging
from typing import List, Protocol
import numpy as np

from src.domain.entities.message import Message
from .message_embedding import MessageEmbedding
from .text_preprocessor import TextPreprocessor

logger = logging.getLogger(__name__)


class EncoderProtocol(Protocol):
    """Protocol for embedding encoders (LaBSE)."""
    
    def encode(self, text: str) -> np.ndarray:
        """Encode single text into embedding vector."""
        ...
    
    def encode_batch(self, texts: List[str]) -> np.ndarray:
        """Encode batch of texts into embedding vectors."""
        ...


class MessageEmbedder:
    """Service for embedding domain Message objects into vector representations."""
    
    def __init__(self, encoder: EncoderProtocol) -> None:
        """Initialize the message embedder with encoder dependency."""
        self.encoder = encoder
        self._preprocessor = TextPreprocessor()
        self._last_batch_stats = {
            'total_input': 0,
            'processed': 0,
            'skipped': 0
        }
    
    def preprocess_text(self, text: str) -> str:
        """Clean and preprocess text for embedding generation."""
        return self._preprocessor.preprocess(text)
    
    def embed_message(self, message: Message) -> MessageEmbedding:
        """Generate embedding for a single message."""
        if not isinstance(message, Message):
            raise TypeError("Expected Message instance")
        
        if not message.content:
            raise ValueError("Empty message content")
        
        preprocessed_text = self.preprocess_text(message.content)
        
        if not preprocessed_text.strip():
            raise ValueError("Empty message content after preprocessing")
        
        try:
            vector = self.encoder.encode(preprocessed_text)
            vector_list = vector.tolist() if isinstance(vector, np.ndarray) else list(vector)
            
            return MessageEmbedding(
                message_id=message.id,
                vector=vector_list,
                preprocessed_text=preprocessed_text,
                original_text=message.content
            )
            
        except Exception as e:
            logger.error(f"Failed to encode message {message.id}: {str(e)}")
            raise
    
    def embed_batch(self, messages: List[Message]) -> List[MessageEmbedding]:
        """Generate embeddings for multiple messages efficiently, gracefully handling empty content."""
        if not messages:
            return []
        
        # Initialize batch statistics
        self._last_batch_stats = {
            'total_input': len(messages),
            'processed': 0,
            'skipped': 0
        }
        
        preprocessed_texts, message_metadata = self._prepare_batch_data(messages)
        
        # Update statistics
        self._last_batch_stats['processed'] = len(preprocessed_texts)
        self._last_batch_stats['skipped'] = len(messages) - len(preprocessed_texts)
        
        if not preprocessed_texts:
            logger.warning(f"All {len(messages)} messages were skipped due to empty content after preprocessing")
            return []
        
        try:
            vectors = self.encoder.encode_batch(preprocessed_texts)
            embeddings = self._create_embeddings_from_batch(vectors, preprocessed_texts, message_metadata)
            
            if self._last_batch_stats['skipped'] > 0:
                logger.info(f"Processed {self._last_batch_stats['processed']} messages, "
                           f"skipped {self._last_batch_stats['skipped']} messages with empty content")
            
            return embeddings
            
        except Exception as e:
            logger.error(f"Failed to encode batch of {len(preprocessed_texts)} messages: {str(e)}")
            raise
    
    def _prepare_batch_data(self, messages: List[Message]):
        """Prepare and validate batch data for processing, skipping empty messages."""
        preprocessed_texts = []
        message_metadata = []
        
        for message in messages:
            if not isinstance(message, Message):
                raise TypeError("Expected Message instance")
            
            # Skip messages with empty content
            if not message.content:
                logger.debug(f"Skipping message {message.id}: empty content")
                continue
            
            preprocessed_text = self.preprocess_text(message.content)
            
            # Skip messages that become empty after preprocessing  
            if not preprocessed_text.strip():
                logger.debug(f"Skipping message {message.id}: empty after preprocessing")
                continue
            
            preprocessed_texts.append(preprocessed_text)
            message_metadata.append({'id': message.id, 'original_content': message.content})
        
        return preprocessed_texts, message_metadata
    
    def _create_embeddings_from_batch(self, vectors, preprocessed_texts, message_metadata):
        """Create MessageEmbedding objects from batch results."""
        embeddings = []
        for i, (text, metadata) in enumerate(zip(preprocessed_texts, message_metadata)):
            vector = vectors[i]
            vector_list = vector.tolist() if isinstance(vector, np.ndarray) else list(vector)
            
            embedding = MessageEmbedding(
                message_id=metadata['id'],
                vector=vector_list,
                preprocessed_text=text,
                original_text=metadata['original_content']
            )
            embeddings.append(embedding)
        
        return embeddings