from sqlalchemy import Column, String, Integer, Float, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from .base import BaseModel

class SimilarityMatch(BaseModel):
    """Individual similarity match between documents"""
    __tablename__ = "similarity_matches"
    
    # Analysis reference
    analysis_id = Column(Integer, ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False)
    
    # Matched document
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"))
    corpus_document_id = Column(Integer, ForeignKey("corpus_documents.id", ondelete="SET NULL"))
    
    # Match details
    similarity_score = Column(Float, nullable=False)  # 0.0 to 100.0
    match_percentage = Column(Float)  # Percentage of content that matches
    
    # Matched segments
    matched_segments = Column(JSON)  # Array of {source_start, source_end, match_start, match_end, score}
    
    # Text snippets for preview
    source_snippet = Column(Text)
    match_snippet = Column(Text)
    
    # Match metadata
    match_type = Column(String(50))  # exact, paraphrase, structural
    confidence = Column(Float)  # Confidence level 0.0 to 1.0
    
    # Relationships
    analysis = relationship("Analysis", back_populates="similarity_matches")
    document = relationship("Document", back_populates="similarity_matches")
    corpus_document = relationship("CorpusDocument", back_populates="similarity_matches")
    
    def __repr__(self):
        return f"<SimilarityMatch(id={self.id}, score={self.similarity_score:.2f}%)>"