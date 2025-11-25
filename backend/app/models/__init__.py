# backend/app/models/__init__.py

from .base import Base, BaseModel
from .user import User
from .document import Document, DocumentStatus, DocumentType
from .analysis import Analysis, AnalysisStatus, AnalysisType
from .similarity_match import SimilarityMatch, MatchType
from .corpus import CorpusDocument
from .batch_analysis import BatchAnalysis
from .batch_analysis_result import BatchAnalysisResult

__all__ = [
    "Base",
    "BaseModel",
    "User",
    "Document",
    "DocumentStatus",
    "DocumentType",
    "Analysis",
    "AnalysisStatus",
    "AnalysisType",
    "SimilarityMatch",
    "MatchType",
    "CorpusDocument",
    "BatchAnalysis",
    "BatchAnalysisResult",
]
