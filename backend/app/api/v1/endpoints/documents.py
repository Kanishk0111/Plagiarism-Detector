from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
import os
import shutil
from pathlib import Path
import uuid

from app.database import get_db
from app.crud import document_crud
from app.models.document import DocumentType, DocumentStatus
from app.services.document_parser import DocumentParser, DocumentParserError
from app.services.text_preprocessor import TextPreprocessor
from app.api.dependencies import get_current_active_user
from app.core.config import settings

router = APIRouter()

# Initialize services
document_parser = DocumentParser(max_file_size=settings.MAX_FILE_SIZE)
text_preprocessor = TextPreprocessor()

# Ensure upload directory exists
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

def process_document_background(document_id: int, file_path: str, db: Session):
    """
    Background task to process document
    
    Args:
        document_id: Document ID
        file_path: Path to uploaded file
        db: Database session
    """
    try:
        # Get document
        document = document_crud.get(db, document_id)
        if not document:
            return
        
        # Update status to processing
        document_crud.update_status(db, document, DocumentStatus.PROCESSING)
        
        # Parse document
        parse_result = document_parser.parse(file_path)
        
        # Preprocess text
        processed_text = text_preprocessor.preprocess_for_similarity(parse_result['text'])
        
        # Update document with content
        document_crud.update_content(db, document, parse_result['text'], processed_text)
        
        # Update status to completed
        document_crud.update_status(db, document, DocumentStatus.COMPLETED)
        
    except DocumentParserError as e:
        # Update status to failed with error message
        document_crud.update_status(
            db, 
            document, 
            DocumentStatus.FAILED, 
            error_message=str(e)
        )
    except Exception as e:
        # Unexpected error
        document_crud.update_status(
            db,
            document,
            DocumentStatus.FAILED,
            error_message=f"Unexpected error: {str(e)}"
        )

@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    title: str = None,
    description: str = None,
    background_tasks: BackgroundTasks = None,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Upload and parse document
    
    Supports: TXT, PDF, DOCX, RTF
    Maximum file size: 10MB (configurable)
    
    The document will be processed in the background.
    Check the document status endpoint to see when processing is complete.
    """
    # Validate file type
    file_extension = Path(file.filename).suffix.lower()
    if file_extension[1:] not in settings.ALLOWED_FILE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type: {file_extension}. "
                   f"Supported types: {', '.join(settings.ALLOWED_FILE_TYPES)}"
        )
    
    # Generate unique filename
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)
    
    try:
        # Save uploaded file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Get file size
        file_size = os.path.getsize(file_path)
        
        # Validate file size
        if file_size > settings.MAX_FILE_SIZE:
            os.remove(file_path)
            max_mb = settings.MAX_FILE_SIZE / (1024 * 1024)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File size exceeds maximum allowed size of {max_mb}MB"
            )
        
        # Create document record
        document = document_crud.create_document(
            db=db,
            user_id=current_user.id,
            filename=unique_filename,
            original_filename=file.filename,
            file_path=file_path,
            file_size=file_size,
            file_type=DocumentType(file_extension[1:]),
            title=title or file.filename,
            description=description
        )
        
        # Schedule background processing
        if background_tasks:
            # Create new session for background task
            from app.database import SessionLocal
            bg_db = SessionLocal()
            background_tasks.add_task(
                process_document_background,
                document.id,
                file_path,
                bg_db
            )
        
        return {
            "message": "Document uploaded successfully and is being processed",
            "document": {
                "id": document.id,
                "filename": document.filename,
                "original_filename": document.original_filename,
                "status": document.status,
                "file_size": document.file_size,
                "file_type": document.file_type
            }
        }
        
    except HTTPException:
        # Clean up file if validation fails
        if os.path.exists(file_path):
            os.remove(file_path)
        raise
    except Exception as e:
        # Clean up file if error occurs
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload document: {str(e)}"
        )

@router.get("/{document_id}/status")
async def get_document_status(
    document_id: int,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get document processing status
    
    Returns current status and any error messages if processing failed
    """
    document = document_crud.get(db, document_id)
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Verify ownership
    if document.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this document"
        )
    
    return {
        "id": document.id,
        "filename": document.original_filename,
        "status": document.status,
        "processing_progress": document.processing_progress,
        "error_message": document.error_message,
        "word_count": document.word_count,
        "created_at": document.created_at
    }

@router.get("/{document_id}/content")
async def get_document_content(
    document_id: int,
    include_processed: bool = True,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get document content (raw and/or processed text)
    
    Args:
        include_processed: Include preprocessed text (default: True)
    """
    document = document_crud.get(db, document_id)
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Verify ownership
    if document.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this document"
        )
    
    # Check if document is processed
    if document.status != DocumentStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Document is not yet processed. Current status: {document.status}"
        )
    
    response = {
        "id": document.id,
        "filename": document.original_filename,
        "raw_text": document.raw_text,
        "preview_text": document.preview_text,
        "word_count": document.word_count,
        "statistics": {
            "word_count": document.word_count,
            "character_count": document.character_count,
            "sentence_count": document.sentence_count,
            "paragraph_count": document.paragraph_count
        }
    }
    
    if include_processed:
        response["processed_text"] = document.processed_text
    
    return response

@router.post("/{document_id}/reprocess")
async def reprocess_document(
    document_id: int,
    background_tasks: BackgroundTasks,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Reprocess a document
    
    Useful if processing failed or you want to update with new preprocessing settings
    """
    document = document_crud.get(db, document_id)
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Verify ownership
    if document.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to reprocess this document"
        )
    
    # Reset status
    document_crud.update_status(db, document, DocumentStatus.UPLOADED)
    
    # Schedule reprocessing
    from app.database import SessionLocal
    bg_db = SessionLocal()
    background_tasks.add_task(
        process_document_background,
        document.id,
        document.file_path,
        bg_db
    )
    
    return {
        "message": "Document reprocessing scheduled",
        "document_id": document.id
    }
"""from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.crud import document_crud
from app.models.document import DocumentType, DocumentStatus
from app.crud import document_crud

import os
import shutil

#router = APIRouter()
router = APIRouter(prefix="/documents", tags=["Documents"])

UPLOAD_DIR = os.path.join(os.getcwd(), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    user_id: int = 1,  # TODO: Get from authenticated user
    title: str = None,
    description: str = None,
    db: Session = Depends(get_db)
):
    # Upload a new document
    
    """Upload a new document"""
    # Validate file type
    file_extension = file.filename.split(".")[-1].lower()
    if file_extension not in ["txt", "docx", "pdf"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type"
        )
    
    # TODO: Save file to disk
    #file_path = f"/uploads/{file.filename}"
    #file_size = 0  # TODO: Get actual file size
    #2. Save file to disk
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        file_size = os.path.getsize(file_path)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"File save failed: {str(e)}"
        )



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
        "document": {
            "id": document.id,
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
    #Get all documents for current user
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
    #Get document by ID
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
    #Delete document
    document = document_crud.soft_delete(db, document_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    return {"message": "Document deleted successfully"}
"""