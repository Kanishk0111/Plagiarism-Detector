# backend/app/models/schemas.py (Pydantic schemas for API)
from pydantic import BaseModel, EmailStr, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum

# User Schemas
class UserBase(BaseModel):
    email: EmailStr
    username: str
    full_name: Optional[str] = None

class UserCreate(UserBase):
    password: str
    
    @validator('password')
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        return v

class UserResponse(UserBase):
    id: int
    is_active: bool
    is_admin: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

class UserLogin(BaseModel):
    username: str
    password: str

# Document Schemas
class DocumentBase(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None

class DocumentCreate(DocumentBase):
    pass

class DocumentResponse(DocumentBase):
    id: int
    filename: str
    original_filename: str
    file_size: int
    file_type: str
    status: str
    word_count: int
    created_at: datetime
    user_id: int
    
    class Config:
        from_attributes = True

# Analysis Schemas
class AnalysisCreate(BaseModel):
    source_document_id: int
    analysis_type: str = "similarity"
    algorithm: str = "tfidf_cosine"
    threshold: float = 50.0

class SimilarityMatchResponse(BaseModel):
    id: int
    similarity_score: float
    match_percentage: Optional[float]
    source_snippet: Optional[str]
    match_snippet: Optional[str]
    match_type: Optional[str]
    
    class Config:
        from_attributes = True

class AnalysisResponse(BaseModel):
    id: int
    analysis_type: str
    status: str
    overall_similarity_score: float
    max_similarity_score: float
    total_comparisons: int
    flagged_documents: int
    is_plagiarized: bool
    processing_time: Optional[float]
    created_at: datetime
    similarity_matches: List[SimilarityMatchResponse] = []
    
    class Config:
        from_attributes = True

# Corpus Schemas
class CorpusDocumentCreate(BaseModel):
    title: str
    content: str
    author: Optional[str] = None
    source: Optional[str] = None
    category: Optional[str] = None

class CorpusDocumentResponse(BaseModel):
    id: int
    title: str
    author: Optional[str]
    category: Optional[str]
    word_count: int
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True