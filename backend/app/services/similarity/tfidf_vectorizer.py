import numpy as np
from typing import List, Dict, Tuple, Optional
from collections import Counter
import math
import logging

logger = logging.getLogger(__name__)


class TFIDFVectorizer:
    """
    TF-IDF (Term Frequency-Inverse Document Frequency) Vectorizer
    
    Converts text documents into numerical vectors based on word importance.
    """
    
    def __init__(self, max_features: Optional[int] = None, min_df: int = 1, max_df: float = 1.0):
        """
        Initialize TF-IDF Vectorizer
        
        Args:
            max_features: Maximum number of features (words) to use
            min_df: Minimum document frequency (ignore words appearing less than this)
            max_df: Maximum document frequency (ignore words appearing more than this ratio)
        """
        self.max_features = max_features
        self.min_df = min_df
        self.max_df = max_df
        self.vocabulary_ = {}
        self.idf_values_ = {}
        self.feature_names_ = []
        
    def fit(self, documents: List[str]) -> 'TFIDFVectorizer':
        """
        Learn vocabulary and IDF from training documents
        
        Args:
            documents: List of text documents
            
        Returns:
            self: Fitted vectorizer
        """
        if not documents:
            raise ValueError("Cannot fit with empty document list")
        
        # Count document frequencies
        doc_frequencies = Counter()
        all_words = set()
        
        for doc in documents:
            words = set(doc.split())
            all_words.update(words)
            doc_frequencies.update(words)
        
        # Filter by document frequency
        n_docs = len(documents)
        min_count = self.min_df
        max_count = int(self.max_df * n_docs)
        
        filtered_words = {
            word for word, count in doc_frequencies.items()
            if min_count <= count <= max_count
        }
        
        # Limit features if specified
        if self.max_features and len(filtered_words) > self.max_features:
            # Keep words with highest document frequency
            top_words = sorted(
                filtered_words,
                key=lambda w: doc_frequencies[w],
                reverse=True
            )[:self.max_features]
            filtered_words = set(top_words)
        
        # Build vocabulary
        self.feature_names_ = sorted(filtered_words)
        self.vocabulary_ = {word: idx for idx, word in enumerate(self.feature_names_)}
        
        # Calculate IDF values
        for word in self.feature_names_:
            df = doc_frequencies[word]
            # IDF = log(N / df) where N is total documents
            self.idf_values_[word] = math.log(n_docs / df)
        
        logger.info(f"Fitted TF-IDF with {len(self.vocabulary_)} features")
        return self
    
    def transform(self, documents: List[str]) -> np.ndarray:
        """
        Transform documents to TF-IDF matrix
        
        Args:
            documents: List of text documents
            
        Returns:
            np.ndarray: TF-IDF matrix (n_documents x n_features)
        """
        if not self.vocabulary_:
            raise ValueError("Vectorizer not fitted. Call fit() first.")
        
        n_docs = len(documents)
        n_features = len(self.vocabulary_)
        tfidf_matrix = np.zeros((n_docs, n_features))
        
        for doc_idx, doc in enumerate(documents):
            # Calculate term frequencies
            words = doc.split()
            word_counts = Counter(words)
            total_words = len(words)
            
            # Calculate TF-IDF for each word
            for word, count in word_counts.items():
                if word in self.vocabulary_:
                    word_idx = self.vocabulary_[word]
                    # TF = word_count / total_words
                    tf = count / total_words if total_words > 0 else 0
                    # TF-IDF = TF * IDF
                    tfidf_matrix[doc_idx, word_idx] = tf * self.idf_values_[word]
        
        return tfidf_matrix
    
    def fit_transform(self, documents: List[str]) -> np.ndarray:
        """
        Fit and transform in one step
        
        Args:
            documents: List of text documents
            
        Returns:
            np.ndarray: TF-IDF matrix
        """
        self.fit(documents)
        return self.transform(documents)
    
    def get_feature_names(self) -> List[str]:
        """Get feature names (vocabulary words)"""
        return self.feature_names_