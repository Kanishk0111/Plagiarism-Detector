import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session

from app.crud import document_crud, analysis_crud, similarity_match_crud, corpus_crud
from app.models.analysis import Analysis, AnalysisStatus, AnalysisType
from app.models.similarity_match import SimilarityMatch, MatchType
from app.services.similarity import SimilarityCalculator, SimilarityConfig, SimilarityResult
from app.services.text_preprocessor import TextPreprocessor

logger = logging.getLogger(__name__)


class AnalysisService:
    """
    Service for performing plagiarism analysis
    
    Features:
    - Document-to-document comparison
    - Document-to-corpus comparison
    - Batch analysis
    - Detailed similarity reports
    """
    
    def __init__(self):
        self.preprocessor = TextPreprocessor()
    
    def create_analysis(
        self,
        db: Session,
        user_id: int,
        source_document_id: int,
        analysis_type: AnalysisType = AnalysisType.DOCUMENT_TO_CORPUS,
        algorithm: str = "tfidf_cosine",
        threshold: float = 50.0,
        ngram_size: int = 3,
        analysis_name: Optional[str] = None
    ) -> Analysis:
        """
        Create a new analysis record
        
        Args:
            db: Database session
            user_id: User ID
            source_document_id: Source document ID
            analysis_type: Type of analysis
            algorithm: Similarity algorithm
            threshold: Similarity threshold
            ngram_size: N-gram size
            analysis_name: Optional analysis name
            
        Returns:
            Analysis: Created analysis record
        """
        analysis = analysis_crud.create_analysis(
            db=db,
            user_id=user_id,
            source_document_id=source_document_id,
            analysis_type=analysis_type,
            algorithm=algorithm,
            threshold=threshold,
            analysis_name=analysis_name
        )
        
        analysis.ngram_size = ngram_size
        db.commit()
        db.refresh(analysis)
        
        logger.info(f"Created analysis {analysis.id} for document {source_document_id}")
        return analysis
    
    def run_analysis(
        self,
        db: Session,
        analysis_id: int,
        target_document_ids: Optional[List[int]] = None,
        use_corpus: bool = True
    ) -> Analysis:
        """
        Run plagiarism analysis
        
        Args:
            db: Database session
            analysis_id: Analysis ID
            target_document_ids: Optional list of target document IDs
            use_corpus: Whether to compare against corpus
            
        Returns:
            Analysis: Updated analysis with results
        """
        start_time = datetime.utcnow()
        
        try:
            # Get analysis
            analysis = analysis_crud.get(db, analysis_id)
            if not analysis:
                raise ValueError(f"Analysis {analysis_id} not found")
            
            # Update status
            analysis_crud.update_status(db, analysis, AnalysisStatus.PROCESSING)
            
            # Get source document
            source_doc = document_crud.get(db, analysis.source_document_id)
            if not source_doc or not source_doc.processed_text:
                raise ValueError("Source document not found or not processed")
            
            # Initialize similarity calculator
            config = SimilarityConfig(
                threshold=analysis.threshold,
                algorithm=analysis.algorithm,
                ngram_size=analysis.ngram_size
            )
            calculator = SimilarityCalculator(config)
            
            # Prepare corpus for fitting
            corpus_texts = []
            
            # Add corpus documents if requested
            if use_corpus:
                corpus_docs = corpus_crud.get_active(db, limit=1000)
                corpus_texts.extend([doc.processed_content for doc in corpus_docs if doc.processed_content])
            
            # Add target documents if specified
            target_docs = []
            if target_document_ids:
                for doc_id in target_document_ids:
                    doc = document_crud.get(db, doc_id)
                    if doc and doc.processed_text:
                        target_docs.append(doc)
                        corpus_texts.append(doc.processed_text)
            
            # Fit calculator
            if not corpus_texts:
                corpus_texts = [source_doc.processed_text]  # Fallback to self
            
            calculator.fit(corpus_texts)
            
            # Perform comparisons
            similarity_scores = []
            
            # Compare with corpus documents
            if use_corpus:
                corpus_docs = corpus_crud.get_active(db, limit=1000)
                for corpus_doc in corpus_docs:
                    if not corpus_doc.processed_content:
                        continue
                    
                    result = calculator.calculate_similarity(
                        source_doc.processed_text,
                        corpus_doc.processed_content
                    )
                    
                    similarity_scores.append(result.similarity_score)
                    
                    # Create similarity match if above threshold
                    if result.is_plagiarized:
                        self._create_similarity_match(
                            db,
                            analysis,
                            source_doc,
                            result,
                            corpus_document=corpus_doc
                        )
                    
                    # Increment corpus usage
                    corpus_doc.increment_usage()
            
            # Compare with target documents
            for target_doc in target_docs:
                result = calculator.calculate_similarity(
                    source_doc.processed_text,
                    target_doc.processed_text
                )
                
                similarity_scores.append(result.similarity_score)
                
                # Create similarity match
                self._create_similarity_match(
                    db,
                    analysis,
                    source_doc,
                    result,
                    target_document=target_doc
                )
            
            # Update analysis with results
            if similarity_scores:
                analysis.update_scores(similarity_scores)
            
            analysis.total_comparisons = len(similarity_scores)
            analysis.processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            # Calculate plagiarism percentage
            if similarity_scores:
                analysis.plagiarism_percentage = analysis.overall_similarity_score
                analysis.original_percentage = 100 - analysis.plagiarism_percentage
            
            # Update status to completed
            analysis_crud.update_status(db, analysis, AnalysisStatus.COMPLETED)
            
            db.commit()
            db.refresh(analysis)
            
            logger.info(f"Analysis {analysis_id} completed: {analysis.overall_similarity_score:.2f}%")
            return analysis
            
        except Exception as e:
            logger.error(f"Analysis {analysis_id} failed: {e}")
            analysis = analysis_crud.get(db, analysis_id)
            if analysis:
                analysis_crud.update_status(
                    db,
                    analysis,
                    AnalysisStatus.FAILED,
                    error_message=str(e)
                )
            raise
    
    def _create_similarity_match(
        self,
        db: Session,
        analysis: Analysis,
        source_doc,
        result: SimilarityResult,
        target_document=None,
        corpus_document=None
    ) -> SimilarityMatch:
        """Create similarity match record"""
        # Determine match type
        if result.similarity_score >= 90:
            match_type = MatchType.EXACT
        elif result.similarity_score >= 70:
            match_type = MatchType.PARAPHRASE
        else:
            match_type = MatchType.PARTIAL
        
        # Get snippets
        source_snippet = source_doc.preview_text or source_doc.processed_text[:500]
        match_snippet = None
        
        if target_document:
            match_snippet = target_document.preview_text or target_document.processed_text[:500]
        elif corpus_document:
            match_snippet = corpus_document.processed_content[:500]
        
        # Create match
        match = similarity_match_crud.create_match(
            db=db,
            analysis_id=analysis.id,
            source_document_id=source_doc.id,
            similarity_score=result.similarity_score,
            compared_document_id=target_document.id if target_document else None,
            corpus_document_id=corpus_document.id if corpus_document else None,
            match_type=match_type,
            source_snippet=source_snippet,
            match_snippet=match_snippet
        )
        
        # Store matching segments if available
        if result.matching_segments:
            match.matched_segments = result.matching_segments[:100]  # Limit to 100
            match.segment_count = len(result.matching_segments)
        
        match.confidence = min(result.similarity_score / 100, 1.0)
        
        db.commit()
        return match
    
    def get_analysis_summary(
        self,
        db: Session,
        analysis_id: int
    ) -> Dict:
        """
        Get analysis summary with statistics
        
        Args:
            db: Database session
            analysis_id: Analysis ID
            
        Returns:
            dict: Analysis summary
        """
        analysis = analysis_crud.get(db, analysis_id)
        if not analysis:
            return None
        
        # Get top matches
        top_matches = similarity_match_crud.get_top_matches(db, analysis_id, limit=10)
        
        return {
            "analysis_id": analysis.id,
            "status": analysis.status.value,
            "source_document_id": analysis.source_document_id,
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
            "configuration": {
                "algorithm": analysis.algorithm,
                "threshold": analysis.threshold,
                "ngram_size": analysis.ngram_size
            },
            "performance": {
                "processing_time": analysis.processing_time,
                "created_at": analysis.created_at.isoformat()
            },
            "top_matches": [
                {
                    "id": match.id,
                    "similarity_score": match.similarity_score,
                    "match_type": match.match_type.value,
                    "document_id": match.compared_document_id,
                    "corpus_document_id": match.corpus_document_id
                }
                for match in top_matches
            ]
        }
