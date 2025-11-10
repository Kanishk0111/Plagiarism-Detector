from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.corpus import CorpusDocument
from app.crud.base import CRUDBase
from datetime import datetime

class CRUDCorpus(CRUDBase[CorpusDocument, dict, dict]):
    """CRUD operations for CorpusDocument model"""
    
    def get_active(self, db: Session, skip: int = 0, limit: int = 100) -> List[CorpusDocument]:
        """Get all active corpus documents"""
        return db.query(CorpusDocument).filter(
            CorpusDocument.is_active == True
        ).offset(skip).limit(limit).all()
    
    def get_by_category(self, db: Session, category: str, skip: int = 0, limit: int = 100) -> List[CorpusDocument]:
        """Get corpus documents by category"""
        return db.query(CorpusDocument).filter(
            CorpusDocument.category == category,
            CorpusDocument.is_active == True
        ).offset(skip).limit(limit).all()
    
    def create_corpus_document(
        self,
        db: Session,
        title: str,
        content: str,
        author: Optional[str] = None,
        source: Optional[str] = None,
        category: Optional[str] = None
    ) -> CorpusDocument:
        """Create a new corpus document"""
        db_corpus = CorpusDocument(
            title=title,
            content=content,
            author=author,
            source=source,
            category=category,
            word_count=len(content.split())
        )
        db.add(db_corpus)
        db.commit()
        db.refresh(db_corpus)
        return db_corpus
    
    def increment_usage(self, db: Session, corpus_id: int) -> Optional[CorpusDocument]:
        """Increment usage count"""
        corpus = self.get(db, corpus_id)
        if corpus:
            corpus.increment_usage()
            db.add(corpus)
            db.commit()
            db.refresh(corpus)
        return corpus
    
    def deactivate(self, db: Session, corpus_id: int) -> Optional[CorpusDocument]:
        """Deactivate a corpus document"""
        corpus = self.get(db, corpus_id)
        if corpus:
            corpus.is_active = False
            db.add(corpus)
            db.commit()
            db.refresh(corpus)
        return corpus

corpus_crud = CRUDCorpus(CorpusDocument)