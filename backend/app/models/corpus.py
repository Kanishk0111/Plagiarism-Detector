from sqlalchemy import Column, String, Integer, Text, Float, Boolean, Index, JSON
from sqlalchemy.orm import relationship
from .base import BaseModel

class CorpusDocument(BaseModel):
    """
    Corpus document model for reference documents
    
    Relationships:
    - One corpus document can have many similarity matches (one-to-many)
    """
    __tablename__ = "corpus_documents"
    
    # Document information
    title = Column(String(500), nullable=False, index=True)
    author = Column(String(200))
    source = Column(String(500))  # URL, book name, journal, etc.
    source_type = Column(String(50))  # web, academic, book, journal, etc.
    publication_date = Column(String(100))
    isbn_doi = Column(String(100))  # ISBN or DOI
    
    # Content
    content = Column(Text, nullable=False)
    processed_content = Column(Text)  # Cleaned and normalized
    summary = Column(Text)  # Brief summary
    
    # Text statistics
    word_count = Column(Integer, default=0)
    character_count = Column(Integer, default=0)
    
    # Categorization
    category = Column(String(100), index=True)  # academic, web, literature, technical
    subject = Column(String(100))  # Computer Science, Biology, etc.
    language = Column(String(10), default="en")
    tags = Column(JSON)  # Array of tags for better categorization
    
    # Vectorization for fast comparison
    tfidf_vector = Column(JSON)  # Cached TF-IDF vector
    vector_hash = Column(String(64), index=True)  # Hash for quick lookup
    embedding_vector = Column(JSON)  # For semantic similarity (optional)
    
    # Status and metadata
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    is_indexed = Column(Boolean, default=False)
    is_verified = Column(Boolean, default=False)  # Human verified content
    quality_score = Column(Float, default=0.0)  # Content quality 0-100
    
    # Usage tracking
    usage_count = Column(Integer, default=0)  # Times used in comparisons
    match_count = Column(Integer, default=0)  # Times it had significant matches
    last_used = Column(String(50))  # ISO timestamp
    
    # Import metadata
    import_source = Column(String(200))  # Where this document was imported from
    import_date = Column(String(50))
    
    # Relationships
    similarity_matches = relationship(
        "SimilarityMatch",
        back_populates="corpus_document",
        lazy="dynamic"
    )
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_corpus_category_active', 'category', 'is_active'),
        Index('idx_corpus_title', 'title'),
        Index('idx_corpus_subject', 'subject'),
        Index('idx_corpus_usage', 'usage_count'),
    )
    
    def __repr__(self):
        return f"<CorpusDocument(id={self.id}, title='{self.title[:50]}...', category='{self.category}')>"
    
    def increment_usage(self):
        """Increment usage count"""
        self.usage_count += 1
        from datetime import datetime
        self.last_used = datetime.utcnow().isoformat()
    
    def increment_matches(self):
        """Increment match count"""
        self.match_count += 1