from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel

from app.database import get_db
from app.crud import corpus_crud

router = APIRouter()

# ✅ Define a request body model for POST
class CorpusCreateRequest(BaseModel):
    title: str
    content: str
    author: Optional[str] = None
    source: Optional[str] = None
    category: Optional[str] = None


@router.post("/", status_code=status.HTTP_201_CREATED)
async def add_corpus_document(
    request: CorpusCreateRequest,  # 👈 Accept JSON body
    db: Session = Depends(get_db)
):
    """Add a new document to corpus"""
    corpus_doc = corpus_crud.create_corpus_document(
        db=db,
        title=request.title,
        content=request.content,
        author=request.author,
        source=request.source,
        category=request.category
    )
    
    return {
        "message": "Corpus document added successfully",
        "document": {
            "id": corpus_doc.id,
            "title": corpus_doc.title,
            "word_count": corpus_doc.word_count
        }
    }


@router.get("/", response_model=List[dict])
async def get_corpus_documents(
    skip: int = 0,
    limit: int = 100,
    category: str | None = None,
    db: Session = Depends(get_db)
):
    """Get corpus documents"""
    if category:
        documents = corpus_crud.get_by_category(db, category, skip, limit)
    else:
        documents = corpus_crud.get_active(db, skip, limit)
    
    return [
        {
            "id": doc.id,
            "title": doc.title,
            "author": doc.author,
            "category": doc.category,
            "word_count": doc.word_count,
            "usage_count": doc.usage_count,
        }
        for doc in documents
    ]


@router.get("/{corpus_id}")
async def get_corpus_document(corpus_id: int, db: Session = Depends(get_db)):
    """Get corpus document by ID"""
    corpus_doc = corpus_crud.get(db, corpus_id)
    if not corpus_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Corpus document not found"
        )
    return corpus_doc


@router.delete("/{corpus_id}")
async def delete_corpus_document(corpus_id: int, db: Session = Depends(get_db)):
    """Deactivate corpus document"""
    corpus_doc = corpus_crud.deactivate(db, corpus_id)
    if not corpus_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Corpus document not found"
        )
    return {"message": "Corpus document deactivated"}
