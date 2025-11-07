from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.crud import analysis_crud, document_crud
from app.models.analysis import AnalysisType
from app.crud.analysis_runner import run_analysis_process  # ✅ Import the runner
from app.core.analysis_runner import process_analysis



router = APIRouter(prefix="/analysis", tags=["Analysis"])
#router = APIRouter()

@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_analysis(
    source_document_id: int,
    analysis_type: str = "document_to_corpus",
    threshold: float = 50.0,
    user_id: int = 1,  # TODO: Get from authenticated user
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db)
):
    """Create a new plagiarism analysis"""
    # Verify document exists
    document = document_crud.get(db, source_document_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Create analysis
    analysis = analysis_crud.create_analysis(
        db=db,
        user_id=user_id,
        source_document_id=source_document_id,
        analysis_type=AnalysisType(analysis_type),
        threshold=threshold
    )

     # ✅ Run analysis in the background
    background_tasks.add_task(process_analysis, db, analysis.id)
    
    
    
    # TODO: Add background task to process analysis
    # background_tasks.add_task(process_analysis, analysis.id)
    #Step 3: Add background task to process analysis
    if background_tasks:
        background_tasks.add_task(run_analysis_process, db, analysis.id)
        message = "Analysis created and scheduled for processing"
    else:
        # fallback (e.g., in testing mode)
        run_analysis_process(db, analysis.id)
        message = "Analysis created and processed immediately"

    
    return {
        "message": "Analysis created successfully",
        "analysis": {
            "id": analysis.id,
            "status": analysis.status,
            "analysis_type": analysis.analysis_type,
            "threshold": analysis.threshold
        }
    }

@router.get("/", response_model=List[dict])
async def get_analyses(
    user_id: int = 1,  # TODO: Get from authenticated user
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
            "created_at": analysis.created_at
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
            detail="Analysis not found"
        )
    
    # Get similarity matches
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
        "created_at": analysis.created_at
    }

@router.get("/{analysis_id}/matches")
async def get_analysis_matches(
    analysis_id: int,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get similarity matches for an analysis"""
    analysis = analysis_crud.get(db, analysis_id)
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found"
        )
    
    matches = analysis.similarity_matches.offset(skip).limit(limit).all()

    
    

    return [
        {
            "id": match.id,
            "similarity_score": match.similarity_score,
            "match_type": match.match_type,
            "source_snippet": match.source_snippet,
            "match_snippet": match.match_snippet,
            "confidence": match.confidence
        }
        for match in matches
    ]