from sqlalchemy import Column, String, Integer, Text, Float, ForeignKey, Enum, Boolean, Index, DateTime
from sqlalchemy.orm import relationship
import enum
#from .base import BaseModel
from datetime import datetime
from app.models.base import Base, BaseModel

class DocumentStatus(str, enum.Enum):
    """Document processing status enumeration"""
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    PROCESSED = "processed"
    ANALYZING = "analyzing"
    COMPLETED = "completed"
    FAILED = "failed"
    DELETED = "deleted"

class DocumentType(str, enum.Enum):
    """Supported document file types"""
    TXT = "txt"
    DOCX = "docx"
    PDF = "pdf"
    RTF = "rtf"

class Document(BaseModel):
    """
    Document model for uploaded files
    
    Relationships:
    - Many documents belong to one user (many-to-one)
    - One document can be source for many analyses (one-to-many)
    - One document can have many similarity matches (one-to-many)
    """
    __tablename__ = "documents"
    __table_args__ = (
        Index('idx_document_user_status', 'user_id', 'status'),
        Index('idx_document_created', 'created_at'),
        {'extend_existing': True}, #👈 important fix
      )  
    
    # File information
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False, unique=True)
    file_size = Column(Integer, nullable=False)  # Size in bytes
    file_type = Column(Enum(DocumentType), nullable=False)
    file_hash = Column(String(64), index=True)  # SHA-256 hash for duplicate detection
    
    # Content fields
    raw_text = Column(Text)
    processed_text = Column(Text)  # Cleaned, normalized text
    preview_text = Column(Text)  # First 500 characters for preview
    
    # Text statistics
    word_count = Column(Integer, default=0)
    character_count = Column(Integer, default=0)
    sentence_count = Column(Integer, default=0)
    paragraph_count = Column(Integer, default=0)
    
    # Processing status
    status = Column(Enum(DocumentStatus), default=DocumentStatus.UPLOADED, nullable=False, index=True)
    processing_progress = Column(Float, default=0.0)  # 0.0 to 100.0
    error_message = Column(Text)
    
    # Document metadata
    title = Column(String(500))
    description = Column(Text)
    author = Column(String(200))
    language = Column(String(10), default="en")
    
    # Flags
    is_public = Column(Boolean, default=False)
    is_deleted = Column(Boolean, default=False)
    
    # Foreign key - Owner
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Relationships
    owner = relationship("User", back_populates="documents")
    
    analyses_as_source = relationship(
        "Analysis",
        foreign_keys="Analysis.source_document_id",
        back_populates="source_document",
        cascade="all, delete-orphan",
        lazy="dynamic"
    )
    
    similarity_matches = relationship(
        "SimilarityMatch",
        foreign_keys="SimilarityMatch.source_document_id",
        back_populates="source_document",
        cascade="all, delete-orphan",
        lazy="dynamic"
    )
    
    compared_matches = relationship(
        "SimilarityMatch",
        foreign_keys="SimilarityMatch.compared_document_id",
        back_populates="compared_document",
        cascade="all, delete-orphan",
        lazy="dynamic"
    )
    
    # Indexes for performance
    #__table_args__ = (
    #    Index('idx_document_user_status', 'user_id', 'status'),
    #    Index('idx_document_created', 'created_at'),
    #)
    
    def __repr__(self):
        return f"<Document(id={self.id}, filename='{self.filename}', status='{self.status.value}')>"
    
    def update_status(self, status: DocumentStatus, error_message: str = None):
        """Update document processing status"""
        self.status = status
        if error_message:
            self.error_message = error_message
    
    def calculate_statistics(self, text: str):
        """Calculate and store text statistics"""
        self.character_count = len(text)
        self.word_count = len(text.split())
        self.sentence_count = text.count('.') + text.count('!') + text.count('?')
        self.paragraph_count = text.count('\n\n') + 1


    