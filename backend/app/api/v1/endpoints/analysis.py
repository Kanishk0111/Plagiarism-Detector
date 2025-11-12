from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import List
from fastapi.responses import JSONResponse
from app.core.analysis_runner import process_analysis
from app.database import get_db
from app.crud import analysis_crud, document_crud
from app.models.analysis import AnalysisType

router = APIRouter()

class AnalysisCreateRequest(BaseModel):
    source_document_id: int
    analysis_type: str = "document_to_corpus"
    threshold: float = 50.0


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_analysis(
    request: AnalysisCreateRequest,
    background_tasks: BackgroundTasks,
    user_id: int = 1,  # TODO: replace with authenticated user later
    db: Session = Depends(get_db)
):
    """Create a new plagiarism analysis"""

    # ✅ Verify document exists
    document = document_crud.get(db, request.source_document_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    # ✅ Create analysis entry
    analysis = analysis_crud.create_analysis(
        db=db,
        user_id=user_id,
        source_document_id=request.source_document_id,
        analysis_type=AnalysisType(request.analysis_type),
        threshold=request.threshold
    )

    # TODO: Background processing
    background_tasks.add_task(process_analysis, db, analysis.id)

    return JSONResponse(
        status_code=status.HTTP_201_CREATED,
        content={
            "message": "Analysis created successfully",
            "analysis": {
                "id": analysis.id,
                "status": analysis.status,
                "analysis_type": analysis.analysis_type,
            },
        },
    )


@router.get("/", response_model=List[dict])
async def get_analyses(
    user_id: int = 1,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get all analyses for current user"""
    analyses = analysis_crud.get_by_user(db, user_id, skip, limit)
    return [
        {
            "id": analysis.id,
            "analysis_type": analysis.analysis_type,
            "status": analysis.status,
            "overall_similarity_score": analysis.overall_similarity_score,
            "is_plagiarized": analysis.is_plagiarized,
            "risk_level": analysis.risk_level,
            "created_at": analysis.created_at,
        }
        for analysis in analyses
    ]


@router.get("/{analysis_id}")
async def get_analysis(analysis_id: int, db: Session = Depends(get_db)):
    """Get analysis by ID with detailed results"""
    analysis = analysis_crud.get(db, analysis_id)
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found",
        )

    matches = analysis.similarity_matches.all()

    return {
        "id": analysis.id,
        "status": analysis.status,
        "overall_similarity_score": analysis.overall_similarity_score,
        "max_similarity_score": analysis.max_similarity_score,
        "avg_similarity_score": analysis.avg_similarity_score,
        "total_comparisons": analysis.total_comparisons,
        "flagged_documents": analysis.flagged_documents,
        "is_plagiarized": analysis.is_plagiarized,
        "risk_level": analysis.risk_level,
        "processing_time": analysis.processing_time,
        "matches_count": len(matches),
        "created_at": analysis.created_at,
    }


@router.get("/{analysis_id}/matches")
async def get_analysis_matches(
    analysis_id: int,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """Get similarity matches for an analysis"""
    analysis = analysis_crud.get(db, analysis_id)
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found",
        )

    matches = analysis.similarity_matches.offset(skip).limit(limit).all()

    return [
        {
            "id": match.id,
            "similarity_score": match.similarity_score,
            "match_type": match.match_type,
            "source_snippet": match.source_snippet,
            "match_snippet": match.match_snippet,
            "confidence": match.confidence,
        }
        for match in matches
    ]
