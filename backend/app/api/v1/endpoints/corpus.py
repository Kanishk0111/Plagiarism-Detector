from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel, Field
import io
import logging
logger = logging.getLogger(__name__)
from app.database import get_db
from app.crud import corpus_crud
from app.services.corpus_service import CorpusService
from app.services.document_parser import DocumentParser
from app.api.dependencies import get_current_active_user, get_current_admin_user

router = APIRouter()
corpus_service = CorpusService()
document_parser = DocumentParser()


# Request/Response Schemas
class CorpusDocumentCreate(BaseModel):
    """Request schema for creating corpus document"""
    title: str = Field(..., min_length=1, max_length=500)
    content: str = Field(..., min_length=1)
    author: Optional[str] = Field(None, max_length=200)
    source: Optional[str] = Field(None, max_length=500)
    category: Optional[str] = Field(None, max_length=100)
    publication_date: Optional[str] = Field(None, max_length=100)
    tags: Optional[List[str]] = None


class CorpusDocumentUpdate(BaseModel):
    """Request schema for updating corpus document"""
    title: Optional[str] = None
    content: Optional[str] = None
    author: Optional[str] = None
    category: Optional[str] = None
    tags: Optional[List[str]] = None


class CorpusDocumentResponse(BaseModel):
    """Response schema for corpus document"""
    id: int
    title: str
    author: Optional[str]
    source: Optional[str]
    category: Optional[str]
    word_count: int
    is_active: bool
    is_indexed: bool
    usage_count: int
    created_at: str


class BulkUploadRequest(BaseModel):
    """Request schema for bulk upload"""
    documents: List[CorpusDocumentCreate]


@router.post("/", response_model=CorpusDocumentResponse, status_code=status.HTTP_201_CREATED)
async def create_corpus_document(
    request: CorpusDocumentCreate,
    current_user = Depends(get_current_admin_user),  # Only admins can add corpus
    db: Session = Depends(get_db)
):
    """
    Add document to corpus
    
    **Requires admin privileges**
    
    **Parameters:**
    - **title**: Document title (required)
    - **content**: Document content (required)
    - **author**: Author name (optional)
    - **source**: Source URL or reference (optional)
    - **category**: Category (academic, web, literature, technical, etc.)
    - **publication_date**: Publication date (optional)
    - **tags**: List of tags (optional)
    
    **Example:**
    ```json
    {
      "title": "Introduction to Machine Learning",
      "content": "Machine learning is a subset of AI...",
      "author": "John Doe",
      "source": "https://example.com/article",
      "category": "academic",
      "publication_date": "2024-01-15",
      "tags": ["machine learning", "AI", "tutorial"]
    }
    ```
    """
    corpus_doc = corpus_service.add_document(
        db=db,
        title=request.title,
        content=request.content,
        author=request.author,
        source=request.source,
        category=request.category,
        publication_date=request.publication_date,
        tags=request.tags
    )
    
    return CorpusDocumentResponse(
        id=corpus_doc.id,
        title=corpus_doc.title,
        author=corpus_doc.author,
        source=corpus_doc.source,
        category=corpus_doc.category,
        word_count=corpus_doc.word_count,
        is_active=corpus_doc.is_active,
        is_indexed=corpus_doc.is_indexed,
        usage_count=corpus_doc.usage_count,
        created_at=corpus_doc.created_at.isoformat()
    )


@router.post("/upload-file", status_code=status.HTTP_201_CREATED)
async def upload_corpus_file(
    file: UploadFile = File(...),
    title: Optional[str] = None,
    author: Optional[str] = None,
    category: Optional[str] = None,
    current_user = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Upload file to corpus (PDF, DOCX, TXT)
    
    **Requires admin privileges**
    """
    try:
        # Save file temporarily
        content = await file.read()
        temp_path = f"/tmp/{file.filename}"
        
        with open(temp_path, "wb") as f:
            f.write(content)
        
        # Parse document
        parse_result = document_parser.parse(temp_path)
        
        # Add to corpus
        corpus_doc = corpus_service.add_document(
            db=db,
            title=title or file.filename,
            content=parse_result['text'],
            author=author,
            source=file.filename,
            category=category
        )
        
        # Clean up
        import os
        os.remove(temp_path)
        
        return {
            "message": "File uploaded to corpus successfully",
            "corpus_document": {
                "id": corpus_doc.id,
                "title": corpus_doc.title,
                "word_count": corpus_doc.word_count
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to upload file: {str(e)}"
        )


@router.post("/bulk", status_code=status.HTTP_201_CREATED)
async def bulk_add_corpus_documents(
    request: BulkUploadRequest,
    current_user = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Bulk add documents to corpus
    
    **Requires admin privileges**
    
    **Parameters:**
    - **documents**: List of corpus documents
    
    **Example:**
    ```json
    {
      "documents": [
        {
          "title": "Document 1",
          "content": "Content 1...",
          "category": "academic"
        },
        {
          "title": "Document 2",
          "content": "Content 2...",
          "category": "web"
        }
      ]
    }
    ```
    """
    documents = [doc.dict() for doc in request.documents]
    
    result = corpus_service.bulk_add_documents(db, documents)
    
    return {
        "message": f"Bulk upload completed",
        "statistics": result
    }


@router.get("/", response_model=List[CorpusDocumentResponse])
async def get_corpus_documents(
    skip: int = 0,
    limit: int = 100,
    category: Optional[str] = None,
    search: Optional[str] = None,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get corpus documents
    
    **Query Parameters:**
    - **skip**: Pagination offset
    - **limit**: Maximum results
    - **category**: Filter by category
    - **search**: Search in title and content
    """
    if category:
        documents = corpus_crud.get_by_category(db, category, skip, limit)
    else:
        documents = corpus_crud.get_active(db, skip, limit)
    
    # Filter by search term if provided
    if search:
        search_lower = search.lower()
        documents = [
            doc for doc in documents
            if search_lower in doc.title.lower() or
               (doc.content and search_lower in doc.content.lower())
        ]
    
    return [
        CorpusDocumentResponse(
            id=doc.id,
            title=doc.title,
            author=doc.author,
            source=doc.source,
            category=doc.category,
            word_count=doc.word_count,
            is_active=doc.is_active,
            is_indexed=doc.is_indexed,
            usage_count=doc.usage_count,
            created_at=doc.created_at.isoformat()
        )
        for doc in documents
    ]


@router.get("/{corpus_id}")
async def get_corpus_document(
    corpus_id: int,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get corpus document details"""
    corpus_doc = corpus_crud.get(db, corpus_id)
    
    if not corpus_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Corpus document not found"
        )
    
    return {
        "id": corpus_doc.id,
        "title": corpus_doc.title,
        "content": corpus_doc.content,
        "author": corpus_doc.author,
        "source": corpus_doc.source,
        "category": corpus_doc.category,
        "publication_date": corpus_doc.publication_date,
        "tags": corpus_doc.tags,
        "word_count": corpus_doc.word_count,
        "character_count": corpus_doc.character_count,
        "is_active": corpus_doc.is_active,
        "is_indexed": corpus_doc.is_indexed,
        "usage_count": corpus_doc.usage_count,
        "created_at": corpus_doc.created_at.isoformat()
    }


@router.put("/{corpus_id}")
async def update_corpus_document(
    corpus_id: int,
    request: CorpusDocumentUpdate,
    current_user = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Update corpus document
    
    **Requires admin privileges**
    """
    corpus_doc = corpus_service.update_document(
        db=db,
        corpus_id=corpus_id,
        title=request.title,
        content=request.content,
        author=request.author,
        category=request.category,
        tags=request.tags
    )
    
    if not corpus_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Corpus document not found"
        )
    
    return {
        "message": "Corpus document updated successfully",
        "corpus_document": {
            "id": corpus_doc.id,
            "title": corpus_doc.title
        }
    }


@router.delete("/{corpus_id}")
async def delete_corpus_document(
    corpus_id: int,
    current_user = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Delete (deactivate) corpus document
    
    **Requires admin privileges**
    """
    success = corpus_service.delete_document(db, corpus_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Corpus document not found"
        )
    
    return {
        "message": "Corpus document deleted successfully",
        "corpus_id": corpus_id
    }


@router.post("/index")
async def index_corpus(
    corpus_ids: Optional[List[int]] = None,
    force: bool = False,
    background_tasks: BackgroundTasks = None,
    current_user = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    Index corpus documents with TF-IDF vectors
    
    **Requires admin privileges**
    
    **Parameters:**
    - **corpus_ids**: Optional list of specific documents to index
    - **force**: Force re-indexing of already indexed documents
    """
    # Run indexing in background for large corpora
    def run_indexing():
        from app.database import SessionLocal
        db_bg = SessionLocal()
        try:
            result = corpus_service.index_corpus(db_bg, corpus_ids, force)
            logger.info(f"Indexing completed: {result}")
        finally:
            db_bg.close()
    
    if background_tasks:
        background_tasks.add_task(run_indexing)
        return {
            "message": "Indexing started in background",
            "corpus_ids": corpus_ids
        }
    else:
        result = corpus_service.index_corpus(db, corpus_ids, force)
        return {
            "message": "Indexing completed",
            "statistics": result
        }


@router.get("/search/similarity")
async def search_corpus(
    query: str,
    category: Optional[str] = None,
    limit: int = 10,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Search corpus by similarity to query
    
    **Parameters:**
    - **query**: Search query text
    - **category**: Filter by category
    - **limit**: Maximum results
    """
    results = corpus_service.search_corpus(
        db=db,
        query=query,
        category=category,
        limit=limit
    )
    
    return {
        "query": query,
        "total_results": len(results),
        "results": [
            {
                "id": doc.id,
                "title": doc.title,
                "author": doc.author,
                "category": doc.category,
                "similarity_score": score,
                "word_count": doc.word_count
            }
            for doc, score in results
        ]
    }


@router.get("/statistics/overview")
async def get_corpus_statistics(
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get corpus statistics and overview"""
    stats = corpus_service.get_statistics(db)
    
    return stats