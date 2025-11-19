import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

from app.crud import document_crud, corpus_crud, analysis_crud, similarity_match_crud
from app.models.analysis import Analysis, AnalysisType, AnalysisStatus
from app.models.similarity_match import MatchType
from app.services.similarity import SimilarityCalculator, SimilarityConfig
from app.services.text_preprocessor import TextPreprocessor

logger = logging.getLogger(__name__)


class BatchAnalysisService:
    """
    Service for batch plagiarism analysis
    
    Features:
    - Batch document-to-corpus comparison
    - Multi-document analysis
    - Parallel processing
    - Progress tracking
    - Optimized for large-scale analysis
    """
    
    def __init__(self):
        self.preprocessor = TextPreprocessor()
    
    
    def batch_compare_documents_to_corpus(
        self,
        db: Session,
        source_document_ids: List[int],
        config: SimilarityConfig,
        max_workers: int = 4,
        progress_callback: Optional[callable] = None
    ) -> Dict[int, Dict]:
        """
        Compare multiple documents against corpus in batch
        
        Args:
            db: Database session
            source_document_ids: List of document IDs to analyze
            config: Similarity configuration
            max_workers: Number of parallel workers
            progress_callback: Optional callback for progress updates
            
        Returns:
            dict: Results for each document {doc_id: result}
        """
        logger.info(f"Starting batch analysis for {len(source_document_ids)} documents")
        
        # Get corpus documents
        corpus_docs = corpus_crud.get_active(db, limit=10000)
        if not corpus_docs:
            logger.warning("No corpus documents found")
            return {}
        
        # Prepare corpus texts
        corpus_texts = [doc.processed_content for doc in corpus_docs if doc.processed_content]
        if not corpus_texts:
            logger.error("No processed corpus texts found")
            return {}
        
        logger.info(f"Loaded {len(corpus_texts)} corpus documents")
        
        # Initialize calculator and fit once
        calculator = SimilarityCalculator(config)
        calculator.fit(corpus_texts)
        
        # Get source documents
        source_docs = []
        for doc_id in source_document_ids:
            doc = document_crud.get(db, doc_id)
            if doc and doc.processed_text:
                source_docs.append(doc)
            else:
                logger.warning(f"Document {doc_id} not found or not processed")
        
        # Batch calculate similarity matrix
        logger.info("Calculating similarity matrix...")
        source_texts = [doc.processed_text for doc in source_docs]
        
        # Calculate similarity matrix (n_sources x n_corpus)
        similarity_matrix = calculator.batch_compare(source_texts, corpus_texts)
        
        # Process results for each document
        results = {}
        total = len(source_docs)
        
        for idx, doc in enumerate(source_docs):
            # Get similarities for this document
            doc_similarities = similarity_matrix[idx]
            
            # Find top matches
            top_indices = np.argsort(doc_similarities)[::-1][:10]  # Top 10
            top_matches = []
            
            for corpus_idx in top_indices:
                if doc_similarities[corpus_idx] >= config.threshold:
                    top_matches.append({
                        'corpus_document': corpus_docs[corpus_idx],
                        'similarity_score': float(doc_similarities[corpus_idx]),
                        'corpus_id': corpus_docs[corpus_idx].id
                    })
            
            # Calculate statistics
            all_scores = doc_similarities[doc_similarities > 0]
            
            results[doc.id] = {
                'document_id': doc.id,
                'document_title': doc.title or doc.original_filename,
                'overall_similarity': float(np.max(doc_similarities)),
                'average_similarity': float(np.mean(all_scores)) if len(all_scores) > 0 else 0.0,
                'max_similarity': float(np.max(doc_similarities)),
                'min_similarity': float(np.min(all_scores)) if len(all_scores) > 0 else 0.0,
                'flagged_count': int(np.sum(doc_similarities >= config.threshold)),
                'top_matches': top_matches,
                'is_plagiarized': float(np.max(doc_similarities)) >= config.threshold,
                'total_comparisons': len(corpus_texts)
            }
            
            # Progress callback
            if progress_callback:
                progress = ((idx + 1) / total) * 100
                progress_callback(progress, doc.id, results[doc.id])
        
        logger.info(f"Batch analysis completed for {len(results)} documents")
        return results
    
    def parallel_document_analysis(
        self,
        db: Session,
        source_document_ids: List[int],
        config: SimilarityConfig,
        max_workers: int = 4
    ) -> Dict[int, Dict]:
        """
        Analyze multiple documents in parallel
        
        Args:
            db: Database session
            source_document_ids: List of document IDs
            config: Similarity configuration
            max_workers: Number of parallel workers
            
        Returns:
            dict: Results for each document
        """
        logger.info(f"Starting parallel analysis with {max_workers} workers")
        
        # Get corpus once
        corpus_docs = corpus_crud.get_active(db, limit=10000)
        corpus_texts = [doc.processed_content for doc in corpus_docs if doc.processed_content]
        
        if not corpus_texts:
            return {}
        
        results = {}
        
        def analyze_single_document(doc_id):
            """Analyze a single document"""
            try:
                # Get document
                doc = document_crud.get(db, doc_id)
                if not doc or not doc.processed_text:
                    return None
                
                # Initialize calculator
                calculator = SimilarityCalculator(config)
                calculator.fit(corpus_texts)
                
                # Compare with corpus
                corpus_results = calculator.compare_with_corpus(
                    doc.processed_text,
                    corpus_texts,
                    top_k=10
                )
                
                # Extract results
                top_matches = []
                for corpus_idx, result in corpus_results:
                    top_matches.append({
                        'corpus_document': corpus_docs[corpus_idx],
                        'similarity_score': result.similarity_score,
                        'corpus_id': corpus_docs[corpus_idx].id
                    })
                
                return {
                    'document_id': doc.id,
                    'document_title': doc.title or doc.original_filename,
                    'overall_similarity': corpus_results[0][1].similarity_score if corpus_results else 0.0,
                    'top_matches': top_matches,
                    'is_plagiarized': corpus_results[0][1].is_plagiarized if corpus_results else False
                }
                
            except Exception as e:
                logger.error(f"Error analyzing document {doc_id}: {e}")
                return None
        
        # Execute in parallel
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_doc = {
                executor.submit(analyze_single_document, doc_id): doc_id
                for doc_id in source_document_ids
            }
            
            for future in as_completed(future_to_doc):
                doc_id = future_to_doc[future]
                try:
                    result = future.result()
                    if result:
                        results[doc_id] = result
                except Exception as e:
                    logger.error(f"Document {doc_id} generated exception: {e}")
        
        return results
    
    def create_batch_analysis_records(
        self,
        db: Session,
        user_id: int,
        batch_results: Dict[int, Dict],
        config: SimilarityConfig
    ) -> List[Analysis]:
        """
        Create analysis records for batch results
        
        Args:
            db: Database session
            user_id: User ID
            batch_results: Results from batch analysis
            config: Similarity configuration
            
        Returns:
            list: Created analysis records
        """
        analyses = []
        
        for doc_id, result in batch_results.items():
            try:
                # Create analysis record
                analysis = analysis_crud.create_analysis(
                    db=db,
                    user_id=user_id,
                    source_document_id=doc_id,
                    analysis_type=AnalysisType.DOCUMENT_TO_CORPUS,
                    algorithm=config.algorithm,
                    threshold=config.threshold
                )
                
                # Update with results
                analysis.overall_similarity_score = result['overall_similarity']
                analysis.max_similarity_score = result.get('max_similarity', result['overall_similarity'])
                analysis.avg_similarity_score = result.get('average_similarity', result['overall_similarity'])
                analysis.min_similarity_score = result.get('min_similarity', 0.0)
                analysis.total_comparisons = result.get('total_comparisons', 0)
                analysis.flagged_documents = result.get('flagged_count', 0)
                analysis.is_plagiarized = result['is_plagiarized']
                analysis.calculate_risk_level()
                
                # Update status
                analysis_crud.update_status(db, analysis, AnalysisStatus.COMPLETED)
                
                # Create similarity matches
                for match in result['top_matches']:
                    similarity_match_crud.create_match(
                        db=db,
                        analysis_id=analysis.id,
                        source_document_id=doc_id,
                        similarity_score=match['similarity_score'],
                        corpus_document_id=match['corpus_id'],
                        match_type=MatchType.EXACT if match['similarity_score'] >= 90 else MatchType.PARAPHRASE
                    )
                
                db.commit()
                db.refresh(analysis)
                analyses.append(analysis)
                
            except Exception as e:
                logger.error(f"Failed to create analysis for document {doc_id}: {e}")
                db.rollback()
        
        return analyses
    
    def generate_batch_report(
        self,
        batch_results: Dict[int, Dict]
    ) -> Dict:
        """
        Generate summary report for batch analysis
        
        Args:
            batch_results: Results from batch analysis
            
        Returns:
            dict: Summary report
        """
        if not batch_results:
            return {
                'total_documents': 0,
                'plagiarized_count': 0,
                'original_count': 0,
                'average_similarity': 0.0
            }
        
        total = len(batch_results)
        plagiarized = sum(1 for r in batch_results.values() if r['is_plagiarized'])
        original = total - plagiarized
        
        all_similarities = [r['overall_similarity'] for r in batch_results.values()]
        
        # Risk level distribution
        risk_levels = {'low': 0, 'medium': 0, 'high': 0, 'critical': 0}
        for result in batch_results.values():
            score = result['overall_similarity']
            if score >= 80:
                risk_levels['critical'] += 1
            elif score >= 60:
                risk_levels['high'] += 1
            elif score >= 40:
                risk_levels['medium'] += 1
            else:
                risk_levels['low'] += 1
        
        # Top plagiarized documents
        sorted_results = sorted(
            batch_results.items(),
            key=lambda x: x[1]['overall_similarity'],
            reverse=True
        )
        
        return {
            'total_documents': total,
            'plagiarized_count': plagiarized,
            'original_count': original,
            'plagiarism_rate': (plagiarized / total) * 100 if total > 0 else 0,
            'average_similarity': np.mean(all_similarities),
            'max_similarity': np.max(all_similarities),
            'min_similarity': np.min(all_similarities),
            'median_similarity': np.median(all_similarities),
            'risk_distribution': risk_levels,
            'top_10_plagiarized': [
                {
                    'document_id': doc_id,
                    'title': result['document_title'],
                    'similarity_score': result['overall_similarity'],
                    'flagged_count': result.get('flagged_count', 0)
                }
                for doc_id, result in sorted_results[:10]
            ]
        }
    def compare_documents_pairwise(
        self,
        db: Session,
        document_ids: List[int],
        config: SimilarityConfig,
        max_workers: int = 4,
        progress_callback=None
    ) -> Dict[int, Dict]:
        """
        Pairwise plagiarism detection among uploaded documents.
        """

        # Load documents
        docs = []
        for doc_id in document_ids:
            doc = document_crud.get(db, doc_id)
            if doc and doc.processed_text:
                docs.append(doc)
            else:
                logger.warning(f"Document {doc_id} missing or not processed")

        if len(docs) < 2:
            logger.warning("Not enough documents for pairwise comparison")
            return {}

        # Preprocess texts
        processed = {
            doc.id: doc.processed_text or doc.raw_text
            for doc in docs
        }

        # Total pairs
        pairs = []
        for i in range(len(docs)):
            for j in range(i + 1, len(docs)):
                pairs.append((docs[i], docs[j]))

        total_pairs = len(pairs)
        completed = 0

        calculator = SimilarityCalculator(config)

        # results structure
        results = {
            doc.id: {
                "document_id": doc.id,
                "document_title": doc.title or doc.original_filename,
                "matches": [],
                "overall_similarity": 0,
                "average_similarity": 0,
                "flagged_count": 0,
                "is_plagiarized": False,
            }
            for doc in docs
        }

        # Compute similarities
        for docA, docB in pairs:
            textA = processed[docA.id]
            textB = processed[docB.id]

            score = calculator.compute_similarity(textA, textB)

            # Update both directions
            results[docA.id]["matches"].append({
                "target_id": docB.id,
                "target_title": docB.title,
                "similarity_score": score
            })
            results[docB.id]["matches"].append({
                "target_id": docA.id,
                "target_title": docA.title,
                "similarity_score": score
            })

            completed += 1

            if progress_callback:
                progress_callback(
                    int((completed / total_pairs) * 100),
                    docA.id,
                    {}
                )

        # Finalize stats
        for doc_id, result in results.items():
            scores = [m["similarity_score"] for m in result["matches"]]

            if scores:
                result["overall_similarity"] = max(scores)
                result["average_similarity"] = float(np.mean(scores))
                result["flagged_count"] = sum(s >= config.threshold for s in scores)
                result["is_plagiarized"] = result["overall_similarity"] >= config.threshold
            else:
                result["overall_similarity"] = 0
                result["average_similarity"] = 0

        return results

