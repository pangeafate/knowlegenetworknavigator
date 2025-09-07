"""
Quality validation service for embeddings.

Separated from main EmbeddingService to maintain single responsibility principle
and keep file sizes manageable.
"""
import logging
import math
from typing import List

from .embedding_models import QualityReport

logger = logging.getLogger(__name__)


class EmbeddingQualityValidator:
    """Service for validating embedding quality and generating reports."""
    
    def validate_embedding_quality(self, embeddings: List[List[float]]) -> QualityReport:
        """Validate the quality of generated embeddings."""
        logger.info(f"Validating quality of {len(embeddings)} embeddings")
        
        total_processed = len(embeddings)
        successful, failed, issues = 0, 0, []
        
        for i, embedding in enumerate(embeddings):
            try:
                if len(embedding) != 768:
                    issues.append(f"Embedding {i}: Invalid dimension {len(embedding)}")
                    failed += 1
                    continue
                
                if any(math.isnan(x) or math.isinf(x) for x in embedding):
                    issues.append(f"Embedding {i}: Contains NaN or infinite values")
                    failed += 1
                    continue
                
                magnitude = sum(x**2 for x in embedding) ** 0.5
                if magnitude < 1e-6:
                    issues.append(f"Embedding {i}: Near-zero magnitude")
                    failed += 1
                    continue
                
                successful += 1
            except Exception as e:
                issues.append(f"Embedding {i}: Validation error - {str(e)}")
                failed += 1
        
        quality_score = successful / total_processed if total_processed > 0 else 0.0
        
        logger.info(f"Quality validation complete: {successful}/{total_processed} successful")
        
        return QualityReport(
            total_processed=total_processed,
            successful=successful,
            failed=failed,
            quality_score=quality_score,
            issues=issues
        )