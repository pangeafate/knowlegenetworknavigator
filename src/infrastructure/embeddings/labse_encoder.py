"""LaBSE encoder for SP_003 embedding pipeline."""

import logging
import threading
from typing import List, Optional, Union
import numpy as np
import torch
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)


class LaBSEEncoder:
    """LaBSE encoder with singleton pattern and GPU optimization."""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls, model_name: str = "sentence-transformers/LaBSE", device: Optional[str] = None):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self, model_name: str = "sentence-transformers/LaBSE", device: Optional[str] = None):
        if hasattr(self, '_initialized'):
            return
            
        self.model_name = model_name
        self.device = self._get_optimal_device(device)
        self.model = None
        self.dimension = 768
        
        try:
            self._load_model()
            self._initialized = True
            logger.info(f"LaBSE encoder initialized on device: {self.device}")
        except Exception as e:
            logger.error(f"Failed to initialize LaBSE encoder: {e}")
            raise ValueError(f"Failed to load model {model_name}: {e}")
    
    def _get_optimal_device(self, device: Optional[str] = None) -> str:
        if device:
            return device
        if torch.backends.mps.is_available():
            return 'mps'
        elif torch.cuda.is_available():
            return 'cuda'
        else:
            return 'cpu'
    
    def _load_model(self) -> None:
        try:
            self.model = SentenceTransformer(self.model_name, device=self.device)
            logger.info(f"Model {self.model_name} loaded successfully")
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            raise
    
    def is_gpu_available(self) -> bool:
        return self.device in ['cuda', 'mps']
    
    def get_dimension(self) -> int:
        return self.dimension
    
    def _validate_text(self, text: Union[str, List[str]]) -> None:
        if isinstance(text, str):
            if not text or not text.strip():
                raise ValueError("Empty text provided")
        elif isinstance(text, list):
            if not text:
                raise ValueError("Empty text list provided")
            for i, t in enumerate(text):
                if not t or not t.strip():
                    raise ValueError(f"Empty text at index {i}")
        else:
            raise ValueError("Text must be string or list of strings")
    
    def encode(self, text: str, normalize_embeddings: bool = True) -> np.ndarray:
        """Encode single text into 768-dimensional embedding."""
        self._validate_text(text)
        
        try:
            embedding = self.model.encode(
                text,
                normalize_embeddings=normalize_embeddings,
                convert_to_numpy=True,
                device=self.device
            )
            return embedding.astype(np.float32)
        except Exception as e:
            logger.error(f"Error encoding text: {e}")
            raise
    
    def encode_batch(self, texts: List[str], 
                    batch_size: int = 32,
                    normalize_embeddings: bool = True,
                    show_progress_bar: bool = True) -> np.ndarray:
        """Encode batch of texts efficiently."""
        self._validate_text(texts)
        
        try:
            embeddings = self.model.encode(
                texts,
                batch_size=batch_size,
                normalize_embeddings=normalize_embeddings,
                convert_to_numpy=True,
                show_progress_bar=show_progress_bar,
                device=self.device
            )
            return embeddings.astype(np.float32)
        except Exception as e:
            logger.error(f"Error encoding batch: {e}")
            raise
    
    def cosine_similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """Calculate cosine similarity between embeddings."""
        try:
            norm1 = np.linalg.norm(embedding1)
            norm2 = np.linalg.norm(embedding2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
                
            similarity = np.dot(embedding1, embedding2) / (norm1 * norm2)
            return max(0.0, min(1.0, (similarity + 1.0) / 2.0))
            
        except Exception as e:
            logger.error(f"Error calculating cosine similarity: {e}")
            return 0.0
    
    def cleanup(self) -> None:
        """Clean up model resources."""
        try:
            if self.model is not None:
                if self.device == 'cuda':
                    torch.cuda.empty_cache()
                elif self.device == 'mps':
                    torch.mps.empty_cache()
                
                self.model = None
                logger.info("LaBSE encoder resources cleaned up")
        except Exception as e:
            logger.warning(f"Error during cleanup: {e}")