from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.crud import analysis_crud

router = APIRouter()

@router.get("/{analysis_id}/summary")
async def get_analysis_summary(analysis_id: int, db: Session = Depends(get_db)):
    """Get analysis summary report"""
    analysis = analysis_crud.get(db, analysis_id)
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found"
        )
    
    return {
        "analysis_id": analysis.id,
        "overall_score": analysis.overall_similarity_score,
        "risk_level": analysis.risk_level,
        "is_plagiarized": analysis.is_plagiarized,
        "total_comparisons": analysis.total_comparisons,
        "flagged_documents": analysis.flagged_documents,
        "processing_time": analysis.processing_time
    }

@router.get("/{analysis_id}/detailed")
async def get_detailed_report(analysis_id: int, db: Session = Depends(get_db)):
    """Get detailed analysis report"""
    analysis = analysis_crud.get(db, analysis_id)
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found"
        )
    
    matches = analysis.similarity_matches.all()
    
    return {
        "analysis_id": analysis.id,
        "document_id": analysis.source_document_id,
        "scores": {
            "overall": analysis.overall_similarity_score,
            "max": analysis.max_similarity_score,
            "min": analysis.min_similarity_score,
            "average": analysis.avg_similarity_score,
            "median": analysis.median_similarity_score
        },
        "statistics": {
            "total_comparisons": analysis.total_comparisons,
            "flagged_documents": analysis.flagged_documents,
            "matched_segments": analysis.matched_segments_count,
            "unique_sources": analysis.unique_sources_count
        },
        "classification": {
            "is_plagiarized": analysis.is_plagiarized,
            "risk_level": analysis.risk_level,
            "plagiarism_percentage": analysis.plagiarism_percentage,
            "original_percentage": analysis.original_percentage
        },
        "matches": [
            {
                "score": match.similarity_score,
                "type": match.match_type,
                "snippet": match.source_snippet
            }
            for match in matches[:10]  # Top 10 matches
        ],
        "metadata": {
            "algorithm": analysis.algorithm,
            "threshold": analysis.threshold,
            "processing_time": analysis.processing_time,
            "created_at": analysis.created_at
        }
    }

@router.post("/{analysis_id}/export")
async def export_report(
    analysis_id: int,
    format: str = "pdf",  # pdf, html, json
    db: Session = Depends(get_db)
):
    """Export analysis report"""
    analysis = analysis_crud.get(db, analysis_id)
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found"
        )
    
    # TODO: Implement report generation
    return {
        "message": f"Report export in {format} format initiated",
        "analysis_id": analysis.id
    }
