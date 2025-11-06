import numpy as np
from typing import Union, Tuple


class CosineSimilarity:
    """
    Cosine Similarity Calculator
    
    Measures similarity between vectors using cosine of angle between them.
    Range: -1 (opposite) to 1 (identical), typically 0 to 1 for text.
    """
    
    @staticmethod
    def calculate(vector1: np.ndarray, vector2: np.ndarray) -> float:
        """
        Calculate cosine similarity between two vectors
        
        Args:
            vector1: First vector
            vector2: Second vector
            
        Returns:
            float: Similarity score (0-1)
        """
        # Handle empty vectors
        if len(vector1) == 0 or len(vector2) == 0:
            return 0.0
        
        # Ensure vectors are 1-dimensional
        vector1 = vector1.flatten()
        vector2 = vector2.flatten()
        
        # Calculate dot product
        dot_product = np.dot(vector1, vector2)
        
        # Calculate magnitudes
        magnitude1 = np.linalg.norm(vector1)
        magnitude2 = np.linalg.norm(vector2)
        
        # Avoid division by zero
        if magnitude1 == 0 or magnitude2 == 0:
            return 0.0
        
        # Calculate cosine similarity
        similarity = dot_product / (magnitude1 * magnitude2)
        
        # Ensure result is in [0, 1] range
        similarity = max(0.0, min(1.0, similarity))
        
        return float(similarity)
    
    @staticmethod
    def calculate_matrix(vectors: np.ndarray) -> np.ndarray:
        """
        Calculate pairwise cosine similarity for all vectors
        
        Args:
            vectors: Matrix of vectors (n_samples x n_features)
            
        Returns:
            np.ndarray: Similarity matrix (n_samples x n_samples)
        """
        # Normalize vectors
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        norms[norms == 0] = 1  # Avoid division by zero
        normalized = vectors / norms
        
        # Calculate similarity matrix using matrix multiplication
        similarity_matrix = np.dot(normalized, normalized.T)
        
        # Ensure values are in [0, 1] range
        similarity_matrix = np.clip(similarity_matrix, 0, 1)
        
        return similarity_matrix