# backend/app/api/v1/endpoints/analysis.py
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel, Field
import logging
logger = logging.getLogger(__name__)
from app.database import get_db
from app.crud import document_crud, analysis_crud, similarity_match_crud
from app.models.analysis import AnalysisType, AnalysisStatus
from app.services.analysis_service import AnalysisService
from app.api.dependencies import get_current_active_user

router = APIRouter()
analysis_service = AnalysisService()


# Request/Response Schemas
class AnalysisCreateRequest(BaseModel):
    """Request schema for creating analysis"""
    source_document_id: int = Field(..., description="ID of document to analyze")
    target_document_ids: Optional[List[int]] = Field(None, description="Optional list of target document IDs")
    use_corpus: bool = Field(True, description="Compare against corpus documents")
    algorithm: str = Field("tfidf_cosine", description="Similarity algorithm (tfidf_cosine, ngram, hybrid)")
    threshold: float = Field(50.0, ge=0, le=100, description="Similarity threshold percentage")
    ngram_size: int = Field(3, ge=1, le=5, description="N-gram size (for ngram/hybrid algorithms)")
    analysis_name: Optional[str] = Field(None, description="Optional analysis name")


class AnalysisResponse(BaseModel):
    """Response schema for analysis"""
    id: int
    status: str
    source_document_id: int
    analysis_type: str
    algorithm: str
    threshold: float
    overall_similarity_score: float
    is_plagiarized: bool
    risk_level: Optional[str]
    created_at: str


class AnalysisDetailResponse(BaseModel):
    """Detailed analysis response"""
    analysis: dict
    matches: List[dict]
    statistics: dict


def run_analysis_background(analysis_id: int, target_document_ids: Optional[List[int]], use_corpus: bool):
    """Background task to run analysis"""
    from app.database import SessionLocal
    db = SessionLocal()
    
    try:
        analysis_service.run_analysis(
            db=db,
            analysis_id=analysis_id,
            target_document_ids=target_document_ids,
            use_corpus=use_corpus
        )
    except Exception as e:
        logger.error(f"Background analysis {analysis_id} failed: {e}")
    finally:
        db.close()


@router.post("/", response_model=AnalysisResponse, status_code=status.HTTP_201_CREATED)
async def create_analysis(
    request: AnalysisCreateRequest,
    background_tasks: BackgroundTasks,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Create and run plagiarism analysis
    
    **Parameters:**
    - **source_document_id**: Document to analyze (required)
    - **target_document_ids**: Specific documents to compare against (optional)
    - **use_corpus**: Compare against corpus documents (default: true)
    - **algorithm**: Similarity algorithm (tfidf_cosine, ngram, hybrid)
    - **threshold**: Similarity threshold percentage (0-100)
    - **ngram_size**: N-gram size for ngram/hybrid algorithms
    - **analysis_name**: Optional name for this analysis
    
    **Example:**
    ```json
    {
      "source_document_id": 1,
      "use_corpus": true,
      "algorithm": "hybrid",
      "threshold": 60.0,
      "ngram_size": 3
    }
    ```
    
    **Returns:**
    - Analysis information with status
    - Processing continues in background
    """
    # Verify source document exists and belongs to user
    source_doc = document_crud.get(db, request.source_document_id)
    
    if not source_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Source document not found"
        )
    
    if source_doc.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to analyze this document"
        )
    
    if source_doc.status.value != "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Source document must be processed before analysis. Current status: {source_doc.status.value}"
        )
    
    # Verify target documents if specified
    if request.target_document_ids:
        for doc_id in request.target_document_ids:
            doc = document_crud.get(db, doc_id)
            if not doc:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Target document {doc_id} not found"
                )
            if doc.status.value != "completed":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Target document {doc_id} must be processed"
                )
    
    # Determine analysis type
    if request.target_document_ids and not request.use_corpus:
        analysis_type = AnalysisType.DOCUMENT_TO_DOCUMENT
    else:
        analysis_type = AnalysisType.DOCUMENT_TO_CORPUS
    
    # Create analysis
    analysis = analysis_service.create_analysis(
        db=db,
        user_id=current_user.id,
        source_document_id=request.source_document_id,
        analysis_type=analysis_type,
        algorithm=request.algorithm,
        threshold=request.threshold,
        ngram_size=request.ngram_size,
        analysis_name=request.analysis_name
    )
    
    # Run analysis in background
    background_tasks.add_task(
        run_analysis_background,
        analysis.id,
        request.target_document_ids,
        request.use_corpus
    )
    
    return AnalysisResponse(
        id=analysis.id,
        status=analysis.status.value,
        source_document_id=analysis.source_document_id,
        analysis_type=analysis.analysis_type.value,
        algorithm=analysis.algorithm,
        threshold=analysis.threshold,
        overall_similarity_score=analysis.overall_similarity_score,
        is_plagiarized=analysis.is_plagiarized,
        risk_level=analysis.risk_level,
        created_at=analysis.created_at.isoformat()
    )


@router.get("/", response_model=List[AnalysisResponse])
async def get_analyses(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get user's analyses
    
    **Query Parameters:**
    - **skip**: Number to skip (pagination)
    - **limit**: Maximum number to return
    - **status**: Filter by status (pending, processing, completed, failed)
    """
    analyses = analysis_crud.get_by_user(db, current_user.id, skip, limit)
    
    # Filter by status if specified
    if status:
        try:
            status_enum = AnalysisStatus(status)
            analyses = [a for a in analyses if a.status == status_enum]
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status: {status}"
            )
    
    return [
        AnalysisResponse(
            id=analysis.id,
            status=analysis.status.value,
            source_document_id=analysis.source_document_id,
            analysis_type=analysis.analysis_type.value,
            algorithm=analysis.algorithm,
            threshold=analysis.threshold,
            overall_similarity_score=analysis.overall_similarity_score,
            is_plagiarized=analysis.is_plagiarized,
            risk_level=analysis.risk_level,
            created_at=analysis.created_at.isoformat()
        )
        for analysis in analyses
    ]


@router.get("/{analysis_id}")
async def get_analysis(
    analysis_id: int,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get detailed analysis results
    
    **Returns:**
    - Complete analysis information
    - Similarity scores and statistics
    - Top similarity matches
    - Classification and risk assessment
    """
    analysis = analysis_crud.get(db, analysis_id)
    
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found",
        )
    
    # Verify ownership
    if analysis.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this analysis"
        )
    
    # Get detailed summary
    summary = analysis_service.get_analysis_summary(db, analysis_id)
    
    return summary



@router.get("/{analysis_id}/matches")
async def get_analysis_matches(
    analysis_id: int,
    skip: int = 0,
    limit: int = 100,
    min_score: float = 0.0,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get similarity matches for an analysis
    
    **Query Parameters:**
    - **skip**: Number to skip
    - **limit**: Maximum matches to return
    - **min_score**: Minimum similarity score filter
    """
    analysis = analysis_crud.get(db, analysis_id)
    
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found",
        )
    
    # Verify ownership
    if analysis.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this analysis"
        )
    
    # Get matches
    matches = similarity_match_crud.get_by_analysis(db, analysis_id, skip, limit)
    
    # Filter by minimum score
    if min_score > 0:
        matches = [m for m in matches if m.similarity_score >= min_score]
    
    return {
        "analysis_id": analysis_id,
        "total_matches": len(matches),
        "matches": [
            {
                "id": match.id,
                "similarity_score": match.similarity_score,
                "match_percentage": match.match_percentage,
                "match_type": match.match_type.value,
                "source_snippet": match.source_snippet,
                "match_snippet": match.match_snippet,
                "confidence": match.confidence,
                "word_overlap": match.word_overlap,
                "segment_count": match.segment_count,
                "compared_document_id": match.compared_document_id,
                "corpus_document_id": match.corpus_document_id,
                "is_flagged": match.is_flagged
            }
            for match in matches
        ]
    }


@router.post("/{analysis_id}/rerun")
async def rerun_analysis(
    analysis_id: int,
    background_tasks: BackgroundTasks,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Rerun an existing analysis with same parameters
    """
    analysis = analysis_crud.get(db, analysis_id)
    
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found"
        )
    
    # Verify ownership
    if analysis.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to rerun this analysis"
        )
    
    # Reset analysis status
    analysis_crud.update_status(db, analysis, AnalysisStatus.PENDING)
    
    # Clear old matches
    old_matches = similarity_match_crud.get_by_analysis(db, analysis_id)
    for match in old_matches:
        db.delete(match)
    db.commit()
    
    # Rerun analysis
    background_tasks.add_task(
        run_analysis_background,
        analysis.id,
        None,  # Will use same parameters
        True   # Use corpus by default
    )
    
    return {
        "message": "Analysis rerun scheduled",
        "analysis_id": analysis_id
    }


@router.delete("/{analysis_id}")
async def delete_analysis(
    analysis_id: int,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete an analysis"""
    analysis = analysis_crud.get(db, analysis_id)
    
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found"
        )
    
    # Verify ownership
    if analysis.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this analysis"
        )
    
    # Delete analysis (will cascade to matches)
    db.delete(analysis)
    db.commit()
    
    return {
        "message": "Analysis deleted successfully",
        "analysis_id": analysis_id
    }


@router.post("/compare")
async def quick_compare(
    source_document_id: int,
    target_document_id: int,
    algorithm: str = "tfidf_cosine",
    threshold: float = 50.0,
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Quick comparison between two documents without saving analysis
    
    **Returns:**
    - Immediate similarity score
    - Does not create analysis record
    - Useful for on-demand comparisons
    """
    # Get documents
    source_doc = document_crud.get(db, source_document_id)
    target_doc = document_crud.get(db, target_document_id)
    
    if not source_doc or not target_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or both documents not found"
        )
    
    # Verify ownership
    if source_doc.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to compare these documents"
        )
    
    # Check if documents are processed
    if source_doc.status.value != "completed" or target_doc.status.value != "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Both documents must be processed before comparison"
        )
    
    # Perform quick comparison
    from app.services.similarity import SimilarityCalculator, SimilarityConfig
    
    config = SimilarityConfig(threshold=threshold, algorithm=algorithm)
    calculator = SimilarityCalculator(config)
    
    # Fit on both documents
    calculator.fit([source_doc.processed_text, target_doc.processed_text])
    
    # Calculate similarity
    result = calculator.calculate_similarity(
        source_doc.processed_text,
        target_doc.processed_text
    )
    
    return {
        "source_document_id": source_document_id,
        "target_document_id": target_document_id,
        "similarity_score": result.similarity_score,
        "is_plagiarized": result.is_plagiarized,
        "algorithm": result.algorithm_used,
        "threshold": threshold,
        "matching_segments": result.matching_segments[:10] if result.matching_segments else [],
        "details": result.details
    }