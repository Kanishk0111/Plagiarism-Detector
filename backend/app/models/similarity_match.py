from sqlalchemy import Column, String, Integer, Float, ForeignKey, JSON, Text, Boolean, Index, Enum
from sqlalchemy.orm import relationship
import enum
from .base import BaseModel

class MatchType(str, enum.Enum):
    """Type of similarity match detected"""
    EXACT = "exact"
    PARAPHRASE = "paraphrase"
    STRUCTURAL = "structural"
    SEMANTIC = "semantic"
    PARTIAL = "partial"

class SimilarityMatch(BaseModel):
    """
    Individual similarity match between documents
    
    Relationships:
    - Many matches belong to one analysis (many-to-one)
    - Many matches reference one source document (many-to-one)
    - Many matches reference one compared document (many-to-one)
    - Many matches may reference one corpus document (many-to-one, optional)
    """
    __tablename__ = "similarity_matches"
    
    # Analysis reference
    analysis_id = Column(Integer, ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Source document (the document being checked)
    source_document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Compared document (the document it's being compared against)
    compared_document_id = Column(Integer, ForeignKey("documents.id", ondelete="SET NULL"))
    
    # Corpus document reference (if comparing against corpus)
    corpus_document_id = Column(Integer, ForeignKey("corpus_documents.id", ondelete="SET NULL"))
    
    # Similarity metrics
    similarity_score = Column(Float, nullable=False, index=True)  # 0.0 to 100.0
    match_percentage = Column(Float)  # Percentage of source content that matches
    word_overlap = Column(Integer, default=0)
    
    # Match classification
    match_type = Column(Enum(MatchType), default=MatchType.PARTIAL)
    confidence = Column(Float, default=0.0)  # Confidence level 0.0 to 1.0
    
    # Matched text segments
    matched_segments = Column(JSON)  # [{source_start, source_end, match_start, match_end, score}]
    segment_count = Column(Integer, default=0)
    
    # Text snippets for display
    source_snippet = Column(Text)  # Text from source document
    match_snippet = Column(Text)  # Text from compared document
    context_before = Column(Text)  # Context before match
    context_after = Column(Text)  # Context after match
    
    # Position information
    source_start_position = Column(Integer)
    source_end_position = Column(Integer)
    match_start_position = Column(Integer)
    match_end_position = Column(Integer)
    
    # Match metadata
    algorithm_used = Column(String(50))
    matched_words = Column(JSON)  # List of specific words that matched
    
    # Flags
    is_flagged = Column(Boolean, default=False)  # Manually flagged by user
    is_ignored = Column(Boolean, default=False)  # User wants to ignore this match
    is_citation = Column(Boolean, default=False)  # Identified as proper citation
    
    # Notes
    user_notes = Column(Text)
    
    # Relationships
    analysis = relationship("Analysis", back_populates="similarity_matches")
    
    source_document = relationship(
        "Document",
        foreign_keys=[source_document_id],
        back_populates="similarity_matches"
    )
    
    compared_document = relationship(
        "Document",
        foreign_keys=[compared_document_id],
        back_populates="compared_matches"
    )
    
    corpus_document = relationship("CorpusDocument", back_populates="similarity_matches")
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_match_analysis_score', 'analysis_id', 'similarity_score'),
        Index('idx_match_documents', 'source_document_id', 'compared_document_id'),
        Index('idx_match_corpus', 'corpus_document_id'),
    )
    
    def __repr__(self):
        return f"<SimilarityMatch(id={self.id}, score={self.similarity_score:.2f}%, type='{self.match_type.value}')>"
    
    def is_significant(self, threshold: float = 50.0) -> bool:
        """Check if match is significant based on threshold"""
        return self.similarity_score >= threshold
    
    def get_match_summary(self) -> dict:
        """Get a summary of the match"""
        return {
            'id': self.id,
            'score': self.similarity_score,
            'type': self.match_type.value,
            'confidence': self.confidence,
            'word_overlap': self.word_overlap,
            'is_flagged': self.is_flagged
        }