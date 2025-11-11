from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.crud import document_crud
from app.models.document import DocumentType, DocumentStatus

router = APIRouter()

@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    user_id: int = 1,  # TODO: Get from authenticated user
    title: str = None,
    description: str = None,
    db: Session = Depends(get_db)
):
    """Upload a new document"""
    # Validate file type
    file_extension = file.filename.split(".")[-1].lower()
    if file_extension not in ["txt", "docx", "pdf"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type"
        )
    
    # TODO: Save file to disk
    file_path = f"/uploads/{file.filename}"
    file_size = 0  # TODO: Get actual file size
    
    # Create document record
    document = document_crud.create_document(
        db=db,
        user_id=user_id,
        filename=file.filename,
        original_filename=file.filename,
        file_path=file_path,
        file_size=file_size,
        file_type=DocumentType(file_extension),
        title=title,
        description=description
    )
    
    return {
        "message": "Document uploaded successfully",
        "document_id": document.id,  # ✅ add this
        "document": {
            
            "filename": document.filename,
            "status": document.status
        }
    }

@router.get("/", response_model=List[dict])
async def get_documents(
    user_id: int = 1,  # TODO: Get from authenticated user
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get all documents for current user"""
    documents = document_crud.get_by_user(db, user_id, skip, limit)
    return [
        {
            "id": doc.id,
            "filename": doc.filename,
            "title": doc.title,
            "file_size": doc.file_size,
            "word_count": doc.word_count,
            "status": doc.status,
            "created_at": doc.created_at
        }
        for doc in documents
    ]

@router.get("/{document_id}")
async def get_document(document_id: int, db: Session = Depends(get_db)):
    """Get document by ID"""
    document = document_crud.get(db, document_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    return {
        "id": document.id,
        "filename": document.filename,
        "title": document.title,
        "description": document.description,
        "file_size": document.file_size,
        "word_count": document.word_count,
        "status": document.status,
        "preview_text": document.preview_text,
        "created_at": document.created_at
    }

@router.delete("/{document_id}")
async def delete_document(document_id: int, db: Session = Depends(get_db)):
    """Delete document"""
    document = document_crud.soft_delete(db, document_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    return {"message": "Document deleted successfully"}