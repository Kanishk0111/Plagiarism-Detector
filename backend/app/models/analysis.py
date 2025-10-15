from sqlalchemy import Column, String, Integer, Float, ForeignKey, JSON, Text, Boolean
from sqlalchemy.orm import relationship
from .base import BaseModel

class Analysis(BaseModel):
    """Analysis model for plagiarism detection results"""
    __tablename__ = "analyses"
    
    # Analysis metadata
    analysis_type = Column(String(50), default="similarity", nullable=False)  # similarity, corpus, etc.
    status = Column(String(50), default="pending", nullable=False)  # pending, processing, completed, failed
    
    # Source document
    source_document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    
    # Overall results
    overall_similarity_score = Column(Float, default=0.0)  # 0.0 to 100.0
    max_similarity_score = Column(Float, default=0.0)
    min_similarity_score = Column(Float, default=0.0)
    avg_similarity_score = Column(Float, default=0.0)
    
    # Statistics
    total_comparisons = Column(Integer, default=0)
    flagged_documents = Column(Integer, default=0)  # Documents above threshold
    
    # Configuration used
    algorithm = Column(String(50), default="tfidf_cosine")  # tfidf_cosine, ngram, etc.
    threshold = Column(Float, default=50.0)  # Similarity threshold
    
    # Additional analysis data
    metadata = Column(JSON)  # Store additional analysis parameters
    processing_time = Column(Float)  # Time taken in seconds
    
    # Error handling
    error_message = Column(Text)
    
    # Flags
    is_plagiarized = Column(Boolean, default=False)  # Overall plagiarism flag
    
    # Foreign keys
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="analyses")
    source_document = relationship("Document", foreign_keys=[source_document_id], back_populates="analyses_as_source")
    similarity_matches = relationship("SimilarityMatch", back_populates="analysis", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Analysis(id={self.id}, score={self.overall_similarity_score:.2f}%, status='{self.status}')>"