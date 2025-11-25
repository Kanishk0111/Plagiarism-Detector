from sqlalchemy import ARRAY, Column, Integer, String, Float, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime

from app.models.base import Base

class BatchAnalysis(Base):
    __tablename__ = "batch_analysis"

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(String, unique=True, index=True, nullable=False)  
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    document_ids = Column(ARRAY(Integer), nullable=False)   # <—— ADD THIS
    status = Column(String, default="pending")               # pending, processing, completed
    total_documents = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    results = relationship(
        "BatchAnalysisResult",
        back_populates="batch",
        cascade="all, delete-orphan",
        primaryjoin="BatchAnalysis.batch_id == foreign(BatchAnalysisResult.batch_id)"
    )
