from sqlalchemy import Column, String, Integer, Text, Float, Boolean, Index
from sqlalchemy.orm import relationship
from .base import BaseModel

class CorpusDocument(BaseModel):
    """Corpus document model for reference documents"""
    __tablename__ = "corpus_documents"
    
    # Document information
    title = Column(String(500), nullable=False, index=True)
    author = Column(String(200))
    source = Column(String(500))  # URL, book name, etc.
    publication_date = Column(String(100))
    
    # Content
    content = Column(Text, nullable=False)
    processed_content = Column(Text)
    word_count = Column(Integer, default=0)
    
    # Metadata
    category = Column(String(100), index=True)  # academic, web, book, etc.
    language = Column(String(10), default="en")
    
    # Vectorization cache
    tfidf_vector = Column(JSON)  # Cached TF-IDF vector for performance
    vector_hash = Column(String(64), index=True)  # Hash for quick lookup
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    is_indexed = Column(Boolean, default=False)
    
    # Statistics
    usage_count = Column(Integer, default=0)  # How many times used in comparisons
    
    # Relationships
    similarity_matches = relationship("SimilarityMatch", back_populates="corpus_document")
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_corpus_category_active', 'category', 'is_active'),
        Index('idx_corpus_title', 'title'),
    )
    
    def __repr__(self):
        return f"<CorpusDocument(id={self.id}, title='{self.title}', category='{self.category}')>"