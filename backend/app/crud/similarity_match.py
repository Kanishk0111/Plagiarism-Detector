from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.similarity_match import SimilarityMatch, MatchType
from app.crud.base import CRUDBase

class CRUDSimilarityMatch(CRUDBase[SimilarityMatch, dict, dict]):
    """CRUD operations for SimilarityMatch model"""
    
    def get_by_analysis(self, db: Session, analysis_id: int, skip: int = 0, limit: int = 100) -> List[SimilarityMatch]:
        """Get all matches for an analysis"""
        return db.query(SimilarityMatch).filter(
            SimilarityMatch.analysis_id == analysis_id
        ).order_by(SimilarityMatch.similarity_score.desc()).offset(skip).limit(limit).all()
    
    def get_top_matches(self, db: Session, analysis_id: int, limit: int = 10) -> List[SimilarityMatch]:
        """Get top N matches by score"""
        return db.query(SimilarityMatch).filter(
            SimilarityMatch.analysis_id == analysis_id
        ).order_by(SimilarityMatch.similarity_score.desc()).limit(limit).all()
    
    def get_flagged_matches(self, db: Session, analysis_id: int) -> List[SimilarityMatch]:
        """Get all flagged matches"""
        return db.query(SimilarityMatch).filter(
            SimilarityMatch.analysis_id == analysis_id,
            SimilarityMatch.is_flagged == True
        ).all()
    
    def create_match(
        self,
        db: Session,
        analysis_id: int,
        source_document_id: int,
        similarity_score: float,
        compared_document_id: Optional[int] = None,
        corpus_document_id: Optional[int] = None,
        match_type: MatchType = MatchType.PARTIAL,
        source_snippet: Optional[str] = None,
        match_snippet: Optional[str] = None
    ) -> SimilarityMatch:
        """Create a new similarity match"""
        db_match = SimilarityMatch(
            analysis_id=analysis_id,
            source_document_id=source_document_id,
            compared_document_id=compared_document_id,
            corpus_document_id=corpus_document_id,
            similarity_score=similarity_score,
            match_type=match_type,
            source_snippet=source_snippet,
            match_snippet=match_snippet
        )
        db.add(db_match)
        db.commit()
        db.refresh(db_match)
        return db_match
    
    def flag_match(self, db: Session, match_id: int, is_flagged: bool = True) -> Optional[SimilarityMatch]:
        """Flag or unflag a match"""
        match = self.get(db, match_id)
        if match:
            match.is_flagged = is_flagged
            db.add(match)
            db.commit()
            db.refresh(match)
        return match

similarity_match_crud = CRUDSimilarityMatch(SimilarityMatch)

# --------------------------------------------
# 🔍 Text Similarity Utility (TF-IDF + Cosine)
# --------------------------------------------
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def compute_tfidf_similarity(text_a: str, text_b: str) -> float:
    """
    Compute cosine similarity between two texts using TF-IDF.
    Returns a score between 0 and 1.
    """
    if not text_a.strip() or not text_b.strip():
        return 0.0

    vectorizer = TfidfVectorizer(stop_words="english")
    tfidf_matrix = vectorizer.fit_transform([text_a, text_b])
    similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])
    return float(similarity[0][0])
