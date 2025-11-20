import numpy as np
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import logging

from .tfidf_vectorizer import TFIDFVectorizer
from .cosine_similarity import CosineSimilarity
from .ngram_similarity import NGramSimilarity

logger = logging.getLogger(__name__)


@dataclass
class SimilarityConfig:
    """Configuration for similarity calculation"""
    threshold: float = 50.0  # Similarity threshold percentage (0-100)
    algorithm: str = "tfidf_cosine"  # tfidf_cosine, ngram, hybrid
    ngram_size: int = 3  # N-gram size for n-gram analysis
    min_doc_frequency: int = 1  # Minimum document frequency for TF-IDF
    max_doc_frequency: float = 0.95  # Maximum document frequency for TF-IDF
    use_stemming: bool = True  # Apply stemming in preprocessing
    remove_stopwords: bool = True  # Remove stop words
    ngram_weight: float = 0.3  # Weight for n-gram in hybrid mode (0-1)
    
    def validate(self):
        """Validate configuration parameters"""
        if not 0 <= self.threshold <= 100:
            raise ValueError("Threshold must be between 0 and 100")
        if self.ngram_size < 1:
            raise ValueError("N-gram size must be at least 1")
        if not 0 <= self.ngram_weight <= 1:
            raise ValueError("N-gram weight must be between 0 and 1")
        if self.algorithm not in ["tfidf_cosine", "ngram", "hybrid"]:
            raise ValueError(f"Unknown algorithm: {self.algorithm}")


@dataclass
class SimilarityResult:
    """Result of similarity calculation"""
    similarity_score: float  # 0-100 percentage
    is_plagiarized: bool  # Above threshold
    algorithm_used: str
    matching_segments: List[str] = None
    details: Dict = None
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            'similarity_score': round(self.similarity_score, 2),
            'is_plagiarized': self.is_plagiarized,
            'algorithm_used': self.algorithm_used,
            'matching_segments': self.matching_segments or [],
            'details': self.details or {}
        }


class SimilarityCalculator:
    """
    Advanced similarity calculator with multiple algorithms
    
    Features:
    - TF-IDF + Cosine Similarity
    - N-gram Analysis
    - Hybrid Approach
    - Configurable Thresholds
    - Batch Processing
    """
    
    def __init__(self, config: Optional[SimilarityConfig] = None):
        """
        Initialize similarity calculator
        
        Args:
            config: Similarity configuration
        """
        self.config = config or SimilarityConfig()
        self.config.validate()
        
        # Initialize components
        self.tfidf_vectorizer = TFIDFVectorizer(
            min_df=self.config.min_doc_frequency,
            max_df=self.config.max_doc_frequency
        )
        self.cosine_similarity = CosineSimilarity()
        self.ngram_similarity = NGramSimilarity(n=self.config.ngram_size)
        
        self.is_fitted = False
        logger.info(f"Initialized SimilarityCalculator with {self.config.algorithm} algorithm")
    
    def fit(self, corpus_documents: List[str]) -> 'SimilarityCalculator':
        """
        Fit calculator on corpus documents
        
        Args:
            corpus_documents: List of preprocessed corpus texts
            
        Returns:
            self: Fitted calculator
        """
        if not corpus_documents:
            raise ValueError("Corpus cannot be empty")
        
        logger.info(f"Fitting on {len(corpus_documents)} corpus documents")
        
        # Fit TF-IDF vectorizer
        self.tfidf_vectorizer.fit(corpus_documents)
        self.is_fitted = True
        
        logger.info("Fitting completed successfully")
        return self
    
    def calculate_similarity(
        self,
        source_text: str,
        target_text: str
    ) -> SimilarityResult:
        """
        Calculate similarity between two texts
        
        Args:
            source_text: Source document text (preprocessed)
            target_text: Target document text (preprocessed)
            
        Returns:
            SimilarityResult: Similarity result with score and details
        """
        if self.config.algorithm == "tfidf_cosine":
            return self._calculate_tfidf_similarity(source_text, target_text)
        elif self.config.algorithm == "ngram":
            return self._calculate_ngram_similarity(source_text, target_text)
        elif self.config.algorithm == "hybrid":
            return self._calculate_hybrid_similarity(source_text, target_text)
        else:
            raise ValueError(f"Unknown algorithm: {self.config.algorithm}")
    
    def _calculate_tfidf_similarity(
        self,
        source_text: str,
        target_text: str
    ) -> SimilarityResult:
        """Calculate TF-IDF + Cosine similarity"""
         # 🔥 Fix #1: Ensure TF-IDF is fitted before using it
        if not self.tfidf_vectorizer.fitted:
            logger.warning("TF-IDF vectorizer was not fitted — fitting now on source+target text.")
            self.tfidf_vectorizer.fit([source_text, target_text])

        # 🔥 Fix #2: If vocabulary is empty, raise meaningful error
        if self.tfidf_vectorizer.num_features == 0:
            logger.warning("Empty TF-IDF vocabulary — falling back to n-gram similarity.")
            return self._calculate_ngram_similarity(source_text, target_text)

        # Vectorize texts
        vectors = self.tfidf_vectorizer.transform([source_text, target_text])
            
        # Calculate cosine similarity
        similarity = self.cosine_similarity.calculate(vectors[0], vectors[1])
        
        # Convert to percentage
        similarity_percentage = similarity * 100
        
        # Check threshold
        is_plagiarized = similarity_percentage >= self.config.threshold
        
        return SimilarityResult(
            similarity_score=similarity_percentage,
            is_plagiarized=is_plagiarized,
            algorithm_used="tfidf_cosine",
            details={
                'raw_similarity': similarity,
                'threshold': self.config.threshold,
                'vector_dimensions': len(vectors[0])
            }
        )
    
    def _calculate_ngram_similarity(
        self,
        source_text: str,
        target_text: str
    ) -> SimilarityResult:
        """Calculate N-gram similarity"""
        # Calculate n-gram similarity
        similarity, matching = self.ngram_similarity.calculate_similarity(
            source_text, target_text
        )
        
        # Convert to percentage
        similarity_percentage = similarity * 100
        
        # Check threshold
        is_plagiarized = similarity_percentage >= self.config.threshold
        
        return SimilarityResult(
            similarity_score=similarity_percentage,
            is_plagiarized=is_plagiarized,
            algorithm_used="ngram",
            matching_segments=matching[:10],  # Top 10 matches
            details={
                'ngram_size': self.config.ngram_size,
                'total_matches': len(matching),
                'threshold': self.config.threshold
            }
        )
    
    def _calculate_hybrid_similarity(
        self,
        source_text: str,
        target_text: str
    ) -> SimilarityResult:
        """Calculate hybrid similarity (TF-IDF + N-gram)"""
        # Calculate both similarities
        tfidf_result = self._calculate_tfidf_similarity(source_text, target_text)
        ngram_result = self._calculate_ngram_similarity(source_text, target_text)
        
        # Weighted average
        tfidf_weight = 1.0 - self.config.ngram_weight
        combined_score = (
            tfidf_result.similarity_score * tfidf_weight +
            ngram_result.similarity_score * self.config.ngram_weight
        )
        
        # Check threshold
        is_plagiarized = combined_score >= self.config.threshold
        
        return SimilarityResult(
            similarity_score=combined_score,
            is_plagiarized=is_plagiarized,
            algorithm_used="hybrid",
            matching_segments=ngram_result.matching_segments,
            details={
                'tfidf_score': tfidf_result.similarity_score,
                'ngram_score': ngram_result.similarity_score,
                'tfidf_weight': tfidf_weight,
                'ngram_weight': self.config.ngram_weight,
                'threshold': self.config.threshold
            }
        )
    
    def compare_with_corpus(
        self,
        source_text: str,
        corpus_documents: List[str],
        top_k: int = 10
    ) -> List[Tuple[int, SimilarityResult]]:
        """
        Compare source document with corpus documents
        
        Args:
            source_text: Source document text
            corpus_documents: List of corpus document texts
            top_k: Number of top matches to return
            
        Returns:
            list: List of (corpus_index, SimilarityResult) tuples, sorted by score
        """
        results = []
        
        logger.info(f"Comparing with {len(corpus_documents)} corpus documents")
        
        for idx, corpus_text in enumerate(corpus_documents):
            try:
                result = self.calculate_similarity(source_text, corpus_text)
                results.append((idx, result))
            except Exception as e:
                logger.warning(f"Failed to compare with corpus doc {idx}: {e}")
        
        # Sort by similarity score (descending)
        results.sort(key=lambda x: x[1].similarity_score, reverse=True)
        
        # Return top K
        return results[:top_k]
    
    def batch_compare(
        self,
        source_texts: List[str],
        target_texts: List[str]
    ) -> np.ndarray:
        """
        Batch comparison of multiple documents
        
        Args:
            source_texts: List of source texts
            target_texts: List of target texts
            
        Returns:
            np.ndarray: Similarity matrix (n_sources x n_targets)
        """
        if self.config.algorithm != "tfidf_cosine":
            raise NotImplementedError("Batch comparison only supports tfidf_cosine")
        
        # Vectorize all documents
        all_texts = source_texts + target_texts
        all_vectors = self.tfidf_vectorizer.transform(all_texts)
        
        # Split vectors
        n_sources = len(source_texts)
        source_vectors = all_vectors[:n_sources]
        target_vectors = all_vectors[n_sources:]
        
        # Calculate similarity matrix
        similarity_matrix = np.zeros((n_sources, len(target_texts)))
        
        for i, source_vec in enumerate(source_vectors):
            for j, target_vec in enumerate(target_vectors):
                similarity = self.cosine_similarity.calculate(source_vec, target_vec)
                similarity_matrix[i, j] = similarity * 100  # Convert to percentage
        
        return similarity_matrix
    
    def get_similarity_statistics(
        self,
        similarity_scores: List[float]
    ) -> Dict[str, float]:
        """
        Calculate statistics for similarity scores
        
        Args:
            similarity_scores: List of similarity scores
            
        Returns:
            dict: Statistics (min, max, mean, median, std)
        """
        if not similarity_scores:
            return {}
        
        scores_array = np.array(similarity_scores)
        
        return {
            'min': float(np.min(scores_array)),
            'max': float(np.max(scores_array)),
            'mean': float(np.mean(scores_array)),
            'median': float(np.median(scores_array)),
            'std': float(np.std(scores_array)),
            'count': len(similarity_scores),
            'above_threshold': int(np.sum(scores_array >= self.config.threshold))
        }