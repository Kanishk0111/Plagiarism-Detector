from sqlalchemy import Column, Integer, String, Float, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.models.base import Base

class BatchAnalysisResult(Base):
    __tablename__ = "batch_analysis_result"

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(String, ForeignKey("batch_analysis.batch_id", ondelete="CASCADE"), nullable=False)
    document_id = Column(Integer, nullable=False)
    similarity = Column(Float, nullable=True)

    # IMPORTANT: JSON column
    result_json = Column(JSON, nullable=False)

    batch = relationship("BatchAnalysis", back_populates="results")
