# backend/app/models/user.py
from sqlalchemy import Column, String, Boolean, Integer
from sqlalchemy.orm import relationship
from .base import BaseModel
#from app.models.base import Base
class User(BaseModel):
    """
    User model for authentication and document ownership
    
    Relationships:
    - One user can have many documents (one-to-many)
    - One user can have many analyses (one-to-many)
    """
    __tablename__ = "users"
    __table_args__ = {'extend_existing': True}
    
    # Authentication fields
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    
    # Profile information
    full_name = Column(String(200))
    organization = Column(String(200))
    
    # Status and permissions
    is_active = Column(Boolean, default=True, nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    is_verified = Column(Boolean, default=False)
    
    # Usage statistics
    document_count = Column(Integer, default=0)
    analysis_count = Column(Integer, default=0)
    
    # Relationships
    documents = relationship(
        "Document",
        back_populates="owner",
        cascade="all, delete-orphan",
        lazy="dynamic"
    )
    
    analyses = relationship(
        "Analysis",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic"
    )
    
    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', email='{self.email}')>"
    
    def increment_document_count(self):
        """Increment user's document count"""
        self.document_count += 1
    
    def increment_analysis_count(self):
        """Increment user's analysis count"""
        self.analysis_count += 1
