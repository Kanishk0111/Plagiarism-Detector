import asyncio
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel, Field
import logging
logger = logging.getLogger(__name__)
from app.database import get_db
from app.services.batch_analysis_service import BatchAnalysisService
from app.services.similarity import SimilarityConfig
from app.api.dependencies import get_current_active_user
from app.crud.batch_analysis import batch_analysis_crud

router = APIRouter()
batch_service = BatchAnalysisService()


# Request/Response Schemas
class BatchAnalysisRequest(BaseModel):
    """Request schema for batch analysis"""
    document_ids: List[int] = Field(..., min_items=1, max_items=100, description="List of document IDs (max 100)")
    algorithm: str = Field("tfidf_cosine", description="Similarity algorithm")
    threshold: float = Field(50.0, ge=0, le=100, description="Similarity threshold")
    ngram_size: int = Field(3, ge=1, le=5, description="N-gram size")
    max_workers: int = Field(4, ge=1, le=8, description="Number of parallel workers")
    save_results: bool = Field(True, description="Save analysis results to database")


class BatchAnalysisResponse(BaseModel):
    """Response schema for batch analysis"""
    batch_id: str
    total_documents: int
    status: str
    message: str
    skipped_documents: List[str] = []


class BatchResultResponse(BaseModel):
    """Response schema for batch results"""
    document_id: int
    document_title: str
    overall_similarity: float
    is_plagiarized: bool
    flagged_count: int
    matches: List[dict]


# Background task storage (in production, use Redis or database)
batch_results_store = {}
batch_status_store = {}


def run_batch_analysis_background(
    batch_id: str,
    document_ids: List[int],
    config: SimilarityConfig,
    user_id: int,
    max_workers: int,
    save_results: bool
):
    """Background task for batch analysis"""
    from app.database import SessionLocal
    db = SessionLocal()


    try:
        # Update status
        batch_status_store[batch_id] = {
            'status': 'processing',
            'progress': 0,
            'total': len(document_ids),
            'completed': 0
        }
        
        # Progress callback
        def progress_callback(progress, doc_id, result):
            batch_status_store[batch_id]['progress'] = progress
            batch_status_store[batch_id]['completed'] += 1
        
        # Run batch analysis
        results = batch_service.compare_documents_pairwise(
            db=db,
            document_ids=document_ids,
            config=config,
            max_workers=max_workers,
            progress_callback=progress_callback
        )
        # ⬇️ SAVE PAIRWISE RESULTS INTO DATABASE ⬇️
        for doc_id, result in results.items():
            batch_analysis_crud.save_result(
                db=db,
                batch_id=batch_id,
                document_id=doc_id,
                result_json=result
            )

        # Generate report
        report = batch_service.generate_batch_report(results)
        
        # Save to database if requested
        analyses = []
        analysis_ids = []
        if save_results:
            analyses, analysis_ids = batch_service.create_batch_analysis_records(
                db=db,
                user_id=user_id,
                batch_results=results,
                config=config
            )
        
        # Store results
        batch_results_store[batch_id] = {
            'results': results,
            'report': report,
            'analysis_ids': [a.id for a in analyses]
        }
        
        # Update status
        batch_status_store[batch_id]['status'] = 'completed'
        batch_status_store[batch_id]['progress'] = 100
        
        logger.info(f"Batch analysis {batch_id} completed")
        
    except Exception as e:
        logger.error(f"Batch analysis {batch_id} failed: {e}")
        batch_status_store[batch_id]['status'] = 'failed'
        batch_status_store[batch_id]['error'] = str(e)
    finally:
        db.close()


@router.post("/", response_model=BatchAnalysisResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_batch_analysis(
    request: BatchAnalysisRequest,
    background_tasks: BackgroundTasks,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Start batch analysis for multiple documents
    
    **Parameters:**
    - **document_ids**: List of document IDs to analyze (max 100)
    - **algorithm**: Similarity algorithm (tfidf_cosine, ngram, hybrid)
    - **threshold**: Similarity threshold (0-100%)
    - **ngram_size**: N-gram size (1-5)
    - **max_workers**: Number of parallel workers (1-8)
    - **save_results**: Save analysis results to database
    
    **Returns:**
    - Batch ID for tracking progress
    - Processing continues in background
    
    **Example:**
    ```json
    {
      "document_ids": [1, 2, 3, 4, 5],
      "algorithm": "hybrid",
      "threshold": 60.0,
      "max_workers": 4,
      "save_results": true
    }
    ```
    """
    # Validate documents exist and belong to user
    valid_ids = []
    skipped = []
    from app.crud import document_crud
    
    for doc_id in request.document_ids:
        doc = document_crud.get(db, doc_id)
        if not doc:
            skipped.append(f"{doc_id} (not found)")
            continue

        if doc.status == "failed":
            skipped.append(f"{doc_id} (failed to parse - image PDF)")
            continue

        if doc.status != "completed":
            skipped.append(f"{doc_id} (still processing)")
            continue

        valid_ids.append(doc_id)

    # Replace original document list
    request.document_ids = valid_ids

    if len(valid_ids) == 0:
        raise HTTPException(
            status_code=400,
            detail=f"No usable documents. Skipped: {skipped}"
        )

    
    # Generate batch ID
    import uuid
    batch_id = str(uuid.uuid4())
    # ⬇️ SAVE BATCH RECORD IN DATABASE HERE ⬇️
    batch = batch_analysis_crud.create_batch(
        db=db,
        user_id=current_user.id,
        batch_id=batch_id,
        document_ids=request.document_ids,
        #status="pending",
    )

    # Initialize status
    batch_status_store[batch_id] = {
        'status': 'pending',
        'progress': 0,
        'total': len(request.document_ids),
        'completed': 0
    }
    
    # Create similarity config
    config = SimilarityConfig(
        algorithm=request.algorithm,
        threshold=request.threshold,
        ngram_size=request.ngram_size
    )
    
    # Start background task
    background_tasks.add_task(
        run_batch_analysis_background,
        batch_id,
        request.document_ids,
        config,
        current_user.id,
        request.max_workers,
        request.save_results
    )
    
    return BatchAnalysisResponse(
        batch_id=batch_id,
        total_documents=len(request.document_ids),
        status="pending",
        skipped_documents=skipped,

        message="Batch analysis started. Use batch_id to check progress."
    )


@router.get("/{batch_id}/status")
async def get_batch_status(
    batch_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """
    Get batch analysis status
    
    **Returns:**
    - Current status (pending, processing, completed, failed)
    - Progress percentage
    - Number of completed documents
    """
    if batch_id not in batch_status_store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Batch analysis not found"
        )
    
    status_info = batch_status_store[batch_id]
    
    return {
        "batch_id": batch_id,
        "status": status_info['status'],
        "progress": status_info['progress'],
        "total_documents": status_info['total'],
        "completed_documents": status_info['completed'],
        "error": status_info.get('error')
    }


@router.get("/{batch_id}/results")
async def get_batch_results(
    batch_id: str,
    include_details: bool = True,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """
    Get batch analysis results
    
    **Query Parameters:**
    - **include_details**: Include detailed match information
    
    **Returns:**
    - Analysis results for all documents
    - Summary report
    """
    if batch_id not in batch_results_store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Batch results not found. Analysis may still be in progress."
        )
    
    batch_data = batch_results_store[batch_id]
    results = batch_data['results']
    report = batch_data['report']
    
    # Format results
    formatted_results = []
    for doc_id, result in results.items():
        doc_result = {
            'document_id': result['document_id'],
            'document_title': result['document_title'],
            'overall_similarity': result['overall_similarity'],
            'is_plagiarized': result['is_plagiarized'],
            'flagged_count': result.get('flagged_count', 0)
        }
        
        if include_details:
            doc_result['matches'] = [
                {
                    "document_id": match["target_id"],
                    "document_title": match.get("target_title", "Unknown"),
                    "similarity_score": match["similarity_score"]
                }

                for match in result.get('matches', [])[:5]
            ]
        
        formatted_results.append(doc_result)
    
    return {
        "batch_id": batch_id,
        "results": formatted_results,
        "summary": report,
        "analysis_ids": batch_data.get('analysis_ids', [])
    }


@router.get("/{batch_id}/report")
async def get_batch_report(
    batch_id: str,
    current_user = Depends(get_current_active_user)
):
    """
    Get batch analysis summary report
    
    **Returns:**
    - Overall statistics
    - Risk distribution
    - Top plagiarized documents
    """
    if batch_id not in batch_results_store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Batch results not found"
        )
    
    report = batch_results_store[batch_id]['report']
    
    return {
        "batch_id": batch_id,
        "report": report
    }


@router.delete("/{batch_id}")
async def delete_batch_results(
    batch_id: str,
    current_user = Depends(get_current_active_user)
):
    """
    Delete batch analysis results from cache
    
    Note: This only removes from cache, not database records
    """
    if batch_id in batch_results_store:
        del batch_results_store[batch_id]
    if batch_id in batch_status_store:
        del batch_status_store[batch_id]
    
    return {
        "message": "Batch results deleted",
        "batch_id": batch_id
    }


@router.post("/quick")
async def quick_batch_compare(
    document_ids: List[int],
    algorithm: str = "tfidf_cosine",
    threshold: float = 50.0,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Quick synchronous batch comparison (max 10 documents)
    
    **Parameters:**
    - **document_ids**: List of document IDs (max 10)
    - **algorithm**: Similarity algorithm
    - **threshold**: Similarity threshold
    
    **Returns:**
    - Immediate results (no background processing)
    - Summary statistics
    """
    if len(document_ids) > 70:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Quick batch limited to 70 documents. Use /batch/ for larger batches."
        )
    
    # Create config
    config = SimilarityConfig(algorithm=algorithm, threshold=threshold)
    
    # Run analysis
    results = batch_service.compare_documents_pairwise(
        db=db,
        source_document_ids=document_ids,
        config=config,
        max_workers=2,
        save_results=True
    )
    
    # Generate report
    report = batch_service.generate_batch_report(results)
    
    return {
        "results": [
            {
                'document_id': r['document_id'],
                'document_title': r['document_title'],
                'overall_similarity': r['overall_similarity'],
                'is_plagiarized': r['is_plagiarized']
            }
            for r in results.values()
        ],
        "summary": report
    }
@router.get("/history")
async def get_batch_history(
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Return list of all user batch runs."""

    batches = batch_analysis_crud.get_by_user(db, current_user.id)

    return {
        "batches": [
            {
                "batch_id": b["batch_id"],
                "status": b["status"],
                "total_documents": len(b["document_ids"]),
                "created_at": b["created_at"],
            }
            for b in batches
        ]
    }
@router.get("/list")
def list_batches(
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    batches = batch_analysis_crud.get_by_user(db, current_user.id)

    return [
        {
            "batch_id": b.batch_id,
            "created_at": b.created_at,
            "status": b.status,
            "total_documents": b.total_documents,
        }
        for b in batches
    ]
