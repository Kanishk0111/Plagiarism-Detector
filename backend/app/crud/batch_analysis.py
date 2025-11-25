# backend/app/crud/batch_analysis.py

from datetime import datetime
from typing import List
from sqlalchemy.orm import Session
from app.models.batch_analysis import BatchAnalysis
from app.crud.base import CRUDBase
from app.models.batch_analysis_result import BatchAnalysisResult
class CRUDBatchAnalysis(CRUDBase[BatchAnalysis, dict, dict]):
    """CRUD for batch analysis"""

    # <-- accept batch_id here
    def create_batch(self, db: Session, user_id: int, batch_id: str, document_ids: list) -> BatchAnalysis:
        batch = BatchAnalysis(
            batch_id=batch_id,
            user_id=user_id,
            name=f"Batch Analysis {datetime.utcnow().isoformat()}",
            document_ids=document_ids,
            status="pending",
            total_documents=len(document_ids)
        )
        db.add(batch)
        db.commit()
        db.refresh(batch)
        return batch
    def save_result(self, db: Session, batch_id: str, document_id: int, result_json: dict):
        """Save pairwise comparison result for one document."""
        result = BatchAnalysisResult(
            batch_id=batch_id,
            document_id=document_id,
            result_json=result_json
        )
        db.add(result)
        db.commit()
        db.refresh(result)
        return result

    def get_by_user(self, db: Session, user_id: int, skip: int = 0, limit: int = 100) -> List[BatchAnalysis]:
        return (
            db.query(BatchAnalysis)
            .filter(BatchAnalysis.user_id == user_id)
            .order_by(BatchAnalysis.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

batch_analysis_crud = CRUDBatchAnalysis(BatchAnalysis)
