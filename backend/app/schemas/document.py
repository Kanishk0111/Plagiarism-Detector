from pydantic import BaseModel
from datetime import datetime

class DocumentCreate(BaseModel):
    filename: str
    content: str
    plagiarism_score: float

class DocumentResponse(DocumentCreate):
    id: int
    created_at: datetime

    class Config:
        orm_mode = True

