from sqlalchemy.orm import Session
from app.models.plagiarism_result import PlagiarismResult

def create_result(db: Session, filename: str, score: float, status: str, user_id: int = None):
    result = PlagiarismResult(
        filename=filename,
        score=score,
        status=status,
        user_id=user_id
    )
    db.add(result)
    db.commit()
    db.refresh(result)
    return result

def get_all_results(db: Session):
    return db.query(PlagiarismResult).order_by(PlagiarismResult.created_at.desc()).all()
