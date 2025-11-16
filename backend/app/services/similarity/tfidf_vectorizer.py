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
        self.fitted = False

        
    def fit(self, documents: List[str]) -> 'TFIDFVectorizer':
        """
        Learn vocabulary and IDF from training documents.

        Args:
            documents: List of text documents

        Returns:
            self: Fitted vectorizer
        """

        if not documents:
            raise ValueError("Cannot fit TF-IDF: document list is empty.")

        # Clean documents: strip & remove empty ones
        cleaned_docs = [doc.strip() for doc in documents if doc and doc.strip()]
        if not cleaned_docs:
            raise ValueError("Cannot fit TF-IDF: all documents are empty after preprocessing.")

        # Count DOCUMENT FREQUENCY — number of documents containing each word
        doc_frequencies = Counter()
        n_docs = len(cleaned_docs)

        for doc in cleaned_docs:
            words = set(doc.split())  # set ensures correct DOCUMENT frequency
            for w in words:
                doc_frequencies[w] += 1

        # Special case: if only 1 document, skip DF filtering
        if n_docs == 1:
            filtered_words = set(doc_frequencies.keys())
        else:
            # Apply DF thresholds
            min_count = max(1, self.min_df)
            max_count = max(1, int(self.max_df * n_docs))

            filtered_words = {
                word for word, count in doc_frequencies.items()
                if min_count <= count <= max_count
            }


        # If no features remain, raise a meaningful error
        if not filtered_words:
            raise ValueError(
                f"TF-IDF vocabulary is empty after filtering. "
                f"Documents={n_docs}, min_df={self.min_df}, max_df={self.max_df}."
            )

        # Limit features (max_features)
        if self.max_features and len(filtered_words) > self.max_features:
            filtered_words = set(
                sorted(
                    filtered_words,
                    key=lambda w: doc_frequencies[w],
                    reverse=True
                )[:self.max_features]
            )

        # Build vocabulary
        self.feature_names_ = sorted(filtered_words)
        self.vocabulary_ = {word: idx for idx, word in enumerate(self.feature_names_)}

        # Compute IDF for each word
        self.idf_values_.clear()
        for word in self.feature_names_:
            df = doc_frequencies[word]
            # Safe IDF: avoid division-by-zero
            self.idf_values_[word] = math.log((n_docs + 1) / (df + 1)) + 1.0

        # Mark as fitted
        self.fitted = True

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

    @property
    def num_features(self) -> int:
        """
        Number of features (vocabulary size).
        """
        if self.vocabulary_:
            return len(self.vocabulary_)
        if self.max_features:
            return self.max_features
        return 0
