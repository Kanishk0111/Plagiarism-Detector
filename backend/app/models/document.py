from sqlalchemy import Column, String, Integer, Text, Float, ForeignKey, Enum
from sqlalchemy.orm import relationship
import enum
from .base import BaseModel

class DocumentStatus(str, enum.Enum):
    """Document processing status"""
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class DocumentType(str, enum.Enum):
    """Supported document types"""
    TXT = "txt"
    DOCX = "docx"
    PDF = "pdf"

class Document(BaseModel):
    """Document model for uploaded files"""
    __tablename__ = "documents"
    
    # Basic information
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=False)  # Size in bytes
    file_type = Column(Enum(DocumentType), nullable=False)
    
    # Content
    raw_text = Column(Text)
    processed_text = Column(Text)
    word_count = Column(Integer, default=0)
    
    # Status
    status = Column(Enum(DocumentStatus), default=DocumentStatus.UPLOADED, nullable=False)
    error_message = Column(Text)
    
    # Metadata
    title = Column(String(500))
    description = Column(Text)
    
    # Foreign keys
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # Relationships
    owner = relationship("User", back_populates="documents")
    analyses_as_source = relationship(
        "Analysis", 
        foreign_keys="Analysis.source_document_id",
        back_populates="source_document",
        cascade="all, delete-orphan"
    )
    similarity_matches = relationship("SimilarityMatch", back_populates="document", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Document(id={self.id}, filename='{self.filename}', status='{self.status}')>"