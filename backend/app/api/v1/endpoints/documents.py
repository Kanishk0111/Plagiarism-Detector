from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, BackgroundTasks, Form
from sqlalchemy.orm import Session
from typing import List, Optional
import os
from .batch_analysis import run_batch_analysis_background
from app.database import get_db
from app.crud import document_crud, user_crud
from app.models.document import DocumentType, DocumentStatus
from app.services.file_handler import FileHandler, FileValidationError, logger
from app.services.document_parser import DocumentParser, DocumentParserError
from app.services.text_preprocessor import TextPreprocessor
from app.api.dependencies import get_current_active_user
from app.core.config import settings

router = APIRouter()

# Initialize services
file_handler = FileHandler()
document_parser = DocumentParser(max_file_size=settings.MAX_FILE_SIZE)
text_preprocessor = TextPreprocessor()

def wait_until_documents_processed(document_ids):
    from time import sleep
    from app.database import SessionLocal
    db = SessionLocal()
    try:
        while True:
            docs = [document_crud.get(db, doc_id) for doc_id in document_ids]
            if all(doc and doc.status == DocumentStatus.COMPLETED for doc in docs):
                return True
            sleep(1)  # check every second
    finally:
        db.close()

def process_document_background(document_id: int, file_path: str):
    """
    Background task to process uploaded document
    
    Args:
        document_id: Document ID
        file_path: Path to uploaded file
    """
    from app.database import SessionLocal
    db = SessionLocal()
    
    try:
        # Get document
        document = document_crud.get(db, document_id)
        if not document:
            logger.error(f"Document {document_id} not found") #line 38
            return
        
        # Update status to processing
        document_crud.update_status(db, document, DocumentStatus.PROCESSING)
        
        # Parse document
        try:
            parse_result = document_parser.parse(file_path)
        except DocumentParserError as e:
            logger.error(f"Failed to parse document {document_id}: {e}")
            document_crud.update_status(
                db, 
                document, 
                DocumentStatus.FAILED,
                error_message=str(e)
            )
            return
        
        # Preprocess text
        try:
            processed_text = text_preprocessor.preprocess_for_similarity(
                parse_result['text']
            )
        except Exception as e:
            logger.error(f"Failed to preprocess document {document_id}: {e}")
            processed_text = parse_result['text']  # Use raw text as fallback
        
        # Update document with content
        document_crud.update_content(db, document, parse_result['text'], processed_text)
        
        # Update status to completed
        document_crud.update_status(db, document, DocumentStatus.COMPLETED)
        
        # Update user's document count
        user = user_crud.get(db, document.user_id)
        if user:
            user.increment_document_count()
            db.commit()
        
        logger.info(f"Document {document_id} processed successfully")
        
    except Exception as e:
        logger.error(f"Unexpected error processing document {document_id}: {e}")
        document = document_crud.get(db, document_id)
        if document:
            document_crud.update_status(
                db,
                document,
                DocumentStatus.FAILED,
                error_message=f"Processing error: {str(e)}"
            )
    finally:
        db.close()

def auto_process_batch_after_upload(batch_id, document_ids, user_id):
    from app.services.similarity import SimilarityConfig
    from app.database import SessionLocal
    import time

    # WAIT until all documents finish processing
    db = SessionLocal()
    try:
        while True:
            docs = [document_crud.get(db, doc_id) for doc_id in document_ids]
            if all(doc.status == DocumentStatus.COMPLETED for doc in docs):
                break
            time.sleep(1)
    finally:
        db.close()

    # Now run batch analysis
    config = SimilarityConfig(
        algorithm="tfidf_cosine",
        threshold=50.0,
        ngram_size=3
    )

    run_batch_analysis_background(
        batch_id,
        document_ids,
        config,
        user_id,
        4,      # max_workers
        True    # save_results
    )

@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    auto_analyze: bool = Form(False),
    background_tasks: BackgroundTasks = None,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Upload a document for plagiarism detection
    
    **File Requirements:**
    - Supported formats: TXT, PDF, DOCX, RTF
    - Maximum size: 10 MB (configurable)
    - Must have valid extension and MIME type
    
    **Parameters:**
    - **file**: Document file (required)
    - **title**: Document title (optional, defaults to filename)
    - **description**: Document description (optional)
    - **auto_analyze**: Start analysis automatically after upload (default: false)
    
    **Returns:**
    - Document information with upload status
    - Processing will continue in background
    
    **Example:**
    ```bash
    curl -X POST "http://localhost:8000/api/v1/documents/upload" \\
      -H "Authorization: Bearer YOUR_TOKEN" \\
      -F "file=@document.pdf" \\
      -F "title=My Research Paper" \\
      -F "description=PhD thesis draft" \\
      -F "auto_analyze=true"
    ```
    """
    try:
        # Validate and save file
        file_path, secure_filename, file_hash, file_size = file_handler.save_upload(
            file.file,
            file.filename
        )
        
    except FileValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"File upload failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to upload file. Please try again."
        )
    
    # Determine file type
    file_extension = os.path.splitext(file.filename)[1][1:].lower()
    
    try:
        # Create document record
        document = document_crud.create_document(
            db=db,
            user_id=current_user.id,
            filename=secure_filename,
            original_filename=file.filename,
            file_path=file_path,
            file_size=file_size,
            file_type=DocumentType(file_extension),
            title=title or file.filename,
            description=description
        )
        
        # Store file hash
        document.file_hash = file_hash
        db.commit()
        db.refresh(document)
        
        # Schedule background processing
        if background_tasks:
            background_tasks.add_task(
                process_document_background,
                document.id,
                file_path
            )
        
        return {
            "message": "Document uploaded successfully and is being processed",
            "document": {
                "id": document.id,
                "filename": document.original_filename,
                "secure_filename": document.filename,
                "status": document.status.value,
                "file_size": document.file_size,
                "file_type": document.file_type.value,
                "file_hash": document.file_hash,
                "title": document.title,
                "description": document.description,
                "created_at": document.created_at.isoformat(),
                "auto_analyze": auto_analyze
            }
        }
        
    except Exception as e:
        # Clean up file if database operation fails
        file_handler.delete_file(file_path)
        logger.error(f"Failed to create document record: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save document information"
        )


@router.post("/upload-multiple", status_code=status.HTTP_201_CREATED)
async def upload_multiple_documents(
    files: List[UploadFile] = File(...),
    background_tasks: BackgroundTasks = None,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Upload multiple documents and automatically start batch analysis.
    """

    if len(files) > 70:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum 70 files can be uploaded at once"
        )

    from app.services.similarity import SimilarityConfig
    from datetime import datetime
    from app.crud import document_crud

    results = []
    errors = []
    document_ids = []

    # STEP 1: Upload documents
    for file in files:
        try:
            file_path, secure_filename, file_hash, file_size = file_handler.save_upload(
                file.file,
                file.filename
            )

            file_ext = os.path.splitext(file.filename)[1][1:].lower()

            document = document_crud.create_document(
                db=db,
                user_id=current_user.id,
                filename=secure_filename,
                original_filename=file.filename,
                file_path=file_path,
                file_size=file_size,
                file_type=DocumentType(file_ext),
                title=file.filename
            )

            document.file_hash = file_hash
            db.commit()
            db.refresh(document)

            document_ids.append(document.id)

            if background_tasks:
                background_tasks.add_task(
                    process_document_background,
                    document.id,
                    file_path
                )

            results.append({
                "filename": file.filename,
                "document_id": document.id,
                "status": "uploaded"
            })

        except Exception as e:
            errors.append({"filename": file.filename, "error": str(e)})

    # STEP 2: Auto-create batch ID
    import uuid
    batch_id = str(uuid.uuid4())

    # Initialize batch status before starting analysis
    from app.api.v1.endpoints.batch_analysis import batch_status_store
    batch_status_store[batch_id] = {
        "status": "pending",
        "progress": 0,
        "total": len(document_ids),
        "completed": 0
    }

    # STEP 3: Build analysis config (same default values as your BatchAnalysisRequest)
    config = SimilarityConfig(
        algorithm="tfidf_cosine",
        threshold=50.0,
        ngram_size=3
    )

    # STEP 4: Start background batch analysis
    if background_tasks:
        background_tasks.add_task(
            auto_process_batch_after_upload,
            batch_id,
            document_ids,
            current_user.id
    )


    # STEP 5: Return response
    return {
        "message": "Files uploaded and batch analysis started",
        "batch_id": batch_id,
        "uploaded": results,
        "errors": errors,
        "total": len(files),
        "successful": len(results),
        "failed": len(errors)
    }


@router.get("/")
async def get_documents(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get user's documents
    
    **Query Parameters:**
    - **skip**: Number of documents to skip (pagination)
    - **limit**: Maximum number of documents to return
    - **status**: Filter by status (uploaded, processing, completed, failed)
    """
    # Get documents
    documents = document_crud.get_by_user(db, current_user.id, skip, limit)
    
    # Filter by status if specified
    if status:
        try:
            status_enum = DocumentStatus(status)
            documents = [d for d in documents if d.status == status_enum]
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status: {status}"
            )
    
    return {
        "documents": [
            {
                "id": doc.id,
                "filename": doc.original_filename,
                "title": doc.title,
                "description": doc.description,
                "file_size": doc.file_size,
                "file_type": doc.file_type.value,
                "status": doc.status.value,
                "word_count": doc.word_count,
                "created_at": doc.created_at.isoformat(),
                "updated_at": doc.updated_at.isoformat()
            }
            for doc in documents
        ],
        "total": len(documents),
        "skip": skip,
        "limit": limit
    }


@router.get("/{document_id}")
async def get_document(
    document_id: int,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get document details by ID"""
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
        "secure_filename": document.filename,
        "title": document.title,
        "description": document.description,
        "file_path": document.file_path,
        "file_size": document.file_size,
        "file_type": document.file_type.value,
        "file_hash": document.file_hash,
        "status": document.status.value,
        "processing_progress": document.processing_progress,
        "error_message": document.error_message,
        "word_count": document.word_count,
        "character_count": document.character_count,
        "sentence_count": document.sentence_count,
        "paragraph_count": document.paragraph_count,
        "preview_text": document.preview_text,
        "created_at": document.created_at.isoformat(),
        "updated_at": document.updated_at.isoformat()
    }


@router.delete("/{document_id}")
async def delete_document(
    document_id: int,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete document"""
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
            detail="Not authorized to delete this document"
        )
    
    # Delete physical file
    file_handler.delete_file(document.file_path)
    
    # Soft delete in database
    document_crud.soft_delete(db, document_id)
    
    return {
        "message": "Document deleted successfully",
        "document_id": document_id
    }


@router.get("/{document_id}/download")
async def download_document(
    document_id: int,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Download original document file"""
    from fastapi.responses import FileResponse
    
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
            detail="Not authorized to download this document"
        )
    
    # Check if file exists
    if not os.path.exists(document.file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document file not found on server"
        )
    
    return FileResponse(
        path=document.file_path,
        filename=document.original_filename,
        media_type='application/octet-stream'
    )


@router.post("/{document_id}/reprocess")
async def reprocess_document(
    document_id: int,
    background_tasks: BackgroundTasks,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Reprocess a document"""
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
    background_tasks.add_task(
        process_document_background,
        document.id,
        document.file_path
    )
    
    return {
        "message": "Document reprocessing scheduled",
        "document_id": document.id
    }
