from sqlalchemy import Column, String, Integer, Float, ForeignKey, JSON, Text, Boolean, Index, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from .base import BaseModel

class AnalysisStatus(str, enum.Enum):
    """Analysis processing status"""
    PENDING = "pending"
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class AnalysisType(str, enum.Enum):
    """Type of plagiarism analysis"""
    DOCUMENT_TO_DOCUMENT = "document_to_document"
    DOCUMENT_TO_CORPUS = "document_to_corpus"
    BATCH_ANALYSIS = "batch_analysis"
    DEEP_ANALYSIS = "deep_analysis"

class Analysis(BaseModel):
    """
    Analysis model for plagiarism detection results
    
    Relationships:
    - Many analyses belong to one user (many-to-one)
    - Many analyses reference one source document (many-to-one)
    - One analysis has many similarity matches (one-to-many)
    """
    __tablename__ = "analyses"
    
    # Analysis identification
    analysis_name = Column(String(255))
    analysis_type = Column(Enum(AnalysisType), default=AnalysisType.DOCUMENT_TO_CORPUS, nullable=False)
    
    # Status tracking
    status = Column(Enum(AnalysisStatus), default=AnalysisStatus.PENDING, nullable=False, index=True)
    progress = Column(Float, default=0.0)  # 0.0 to 100.0
    
    # Source document reference
    source_document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Overall similarity scores
    overall_similarity_score = Column(Float, default=0.0)  # 0.0 to 100.0
    max_similarity_score = Column(Float, default=0.0)
    min_similarity_score = Column(Float, default=0.0)
    avg_similarity_score = Column(Float, default=0.0)
    median_similarity_score = Column(Float, default=0.0)
    
    # Statistical analysis
    total_comparisons = Column(Integer, default=0)
    flagged_documents = Column(Integer, default=0)  # Documents above threshold
    matched_segments_count = Column(Integer, default=0)
    unique_sources_count = Column(Integer, default=0)
    
    # Algorithm configuration
    algorithm = Column(String(50), default="tfidf_cosine")  # tfidf_cosine, ngram, semantic
    threshold = Column(Float, default=50.0)  # Similarity threshold percentage
    ngram_size = Column(Integer, default=3)  # For n-gram analysis
    
    # Detailed results
    similarity_distribution = Column(JSON)  # Distribution of similarity scores
    top_matches = Column(JSON)  # Top 10 matches summary
    meta_data = Column(JSON)  # Additional analysis parameters and results
    
    # Performance metrics
    processing_time = Column(Float)  # Time taken in seconds
    started_at = Column(String(50))
    completed_at = Column(String(50))
    
    # Results summary
    plagiarism_percentage = Column(Float, default=0.0)  # Overall plagiarism percentage
    original_percentage = Column(Float, default=0.0)  # Original content percentage
    is_plagiarized = Column(Boolean, default=False)  # Overall plagiarism flag
    risk_level = Column(String(20))  # low, medium, high, critical
    
    # Error handling
    error_message = Column(Text)
    error_details = Column(JSON)
    
    # Report generation
    report_generated = Column(Boolean, default=False)
    report_path = Column(String(500))
    
    # Foreign keys
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Relationships
    user = relationship("User", back_populates="analyses")
    
    source_document = relationship(
        "Document",
        foreign_keys=[source_document_id],
        back_populates="analyses_as_source"
    )
    
    similarity_matches = relationship(
        "SimilarityMatch",
        back_populates="analysis",
        cascade="all, delete-orphan",
        lazy="dynamic",
        order_by="desc(SimilarityMatch.similarity_score)"
    )
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_analysis_user_status', 'user_id', 'status'),
        Index('idx_analysis_document', 'source_document_id'),
        Index('idx_analysis_created', 'created_at'),
        Index('idx_analysis_score', 'overall_similarity_score'),
    )
    
    def __repr__(self):
        return f"<Analysis(id={self.id}, score={self.overall_similarity_score:.2f}%, status='{self.status.value}')>"
    
    def update_status(self, status: AnalysisStatus, error_message: str = None):
        """Update analysis status"""
        self.status = status
        if status == AnalysisStatus.PROCESSING:
            self.started_at = datetime.utcnow().isoformat()
        elif status in [AnalysisStatus.COMPLETED, AnalysisStatus.FAILED]:
            self.completed_at = datetime.utcnow().isoformat()
        if error_message:
            self.error_message = error_message
    
    def calculate_risk_level(self):
        """Calculate risk level based on similarity score"""
        score = self.overall_similarity_score
        if score >= 80:
            self.risk_level = "critical"
        elif score >= 60:
            self.risk_level = "high"
        elif score >= 40:
            self.risk_level = "medium"
        else:
            self.risk_level = "low"
    
    def update_scores(self, scores: list):
        """Update similarity scores from list of match scores"""
        if not scores:
            return
        
        self.max_similarity_score = max(scores)
        self.min_similarity_score = min(scores)
        self.avg_similarity_score = sum(scores) / len(scores)
        self.overall_similarity_score = self.avg_similarity_score
        
        # Calculate median
        sorted_scores = sorted(scores)
        n = len(sorted_scores)
        if n % 2 == 0:
            self.median_similarity_score = (sorted_scores[n//2-1] + sorted_scores[n//2]) / 2
        else:
            self.median_similarity_score = sorted_scores[n//2]
        
        # Count flagged documents
        self.flagged_documents = sum(1 for s in scores if s >= self.threshold)
        
        # Set plagiarism flag
        self.is_plagiarized = self.overall_similarity_score >= self.threshold
        
        # Calculate risk level
        self.calculate_risk_level()