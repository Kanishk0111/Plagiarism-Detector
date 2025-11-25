from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.analysis import Analysis, AnalysisStatus, AnalysisType
from app.crud.base import CRUDBase

class CRUDAnalysis(CRUDBase[Analysis, dict, dict]):
    """CRUD operations for Analysis model"""
    
    def get_by_user(self, db: Session, user_id: int, skip: int = 0, limit: int = 100) -> List[Analysis]:
        """Get all analyses for a user"""
        return db.query(Analysis).filter(Analysis.user_id == user_id).offset(skip).limit(limit).all()
    
    def get_by_document(self, db: Session, document_id: int, skip: int = 0, limit: int = 100) -> List[Analysis]:
        """Get all analyses for a document"""
        return db.query(Analysis).filter(
            Analysis.source_document_id == document_id
        ).offset(skip).limit(limit).all()
    
    def get_by_status(self, db: Session, status: AnalysisStatus, skip: int = 0, limit: int = 100) -> List[Analysis]:
        """Get analyses by status"""
        return db.query(Analysis).filter(Analysis.status == status).offset(skip).limit(limit).all()
    
    def create_analysis(
        self,
        db: Session,
        user_id: int,
        source_document_id: int,
        analysis_type: AnalysisType = AnalysisType.DOCUMENT_TO_CORPUS,
        algorithm: str = "tfidf_cosine",
        threshold: float = 50.0,
        analysis_name: Optional[str] = None
    ) -> Analysis:
        """Create a new analysis"""
        db_analysis = Analysis(
            user_id=user_id,
            source_document_id=source_document_id,
            analysis_type=analysis_type,
            algorithm=algorithm,
            threshold=threshold,
            analysis_name=analysis_name,
            status=AnalysisStatus.PENDING
        )
        db.add(db_analysis)
        db.commit()
        db.refresh(db_analysis)
        return db_analysis
    
    def update_status(
        self,
        db: Session,
        analysis: Analysis,
        status: AnalysisStatus,
        error_message: Optional[str] = None
    ) -> Analysis:
        """Update analysis status"""
        analysis.update_status(status, error_message)
        db.add(analysis)
        db.commit()
        db.refresh(analysis)
        return analysis
    
    def update_results(
        self,
        db: Session,
        analysis: Analysis,
        overall_score: float,
        max_score: float,
        min_score: float,
        avg_score: float,
        total_comparisons: int,
        processing_time: float
    ) -> Analysis:
        """Update analysis results"""
        analysis.overall_similarity_score = overall_score
        analysis.max_similarity_score = max_score
        analysis.min_similarity_score = min_score
        analysis.avg_similarity_score = avg_score
        analysis.total_comparisons = total_comparisons
        analysis.processing_time = processing_time
        analysis.calculate_risk_level()
        db.add(analysis)
        db.commit()
        db.refresh(analysis)
        return analysis
    def get_user_batches(self, db: Session, user_id: int):
        """Return unique batch runs for this user based on analysis_name="BATCH:<id>" convention"""
        batch_analyses = db.query(Analysis).filter(
            Analysis.user_id == user_id,
            Analysis.analysis_name.like("BATCH:%")
        ).all()

        batches = {}
        for a in batch_analyses:
            batch_id = a.analysis_name.replace("BATCH:", "")
            if batch_id not in batches:
                batches[batch_id] = {
                    "batch_id": batch_id,
                    "status": a.status.value,
                    "created_at": a.created_at,
                    "document_ids": []
                }
            batches[batch_id]["document_ids"].append(a.source_document_id)

        return list(batches.values())

analysis_crud = CRUDAnalysis(Analysis)