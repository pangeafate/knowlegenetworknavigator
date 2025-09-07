"""
Data models for EmbeddingService results and reports.

Contains the core data structures used by the embedding service
for reporting results and quality metrics.
"""
from dataclasses import dataclass
from typing import List

from src.infrastructure.embeddings.generators.message_embedding import MessageEmbedding
from src.infrastructure.embeddings.generators.profile_models import PersonProfile


@dataclass(frozen=True)
class QualityReport:
    """Report on embedding quality and processing results."""
    total_processed: int
    successful: int
    failed: int
    quality_score: float
    issues: List[str]


@dataclass(frozen=True)
class EmbeddingResult:
    """Complete result of embedding pipeline processing."""
    message_embeddings: List[MessageEmbedding]
    person_profiles: List[PersonProfile]
    quality_report: QualityReport
    processing_time: float