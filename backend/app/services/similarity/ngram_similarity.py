from typing import List, Set, Tuple
from collections import Counter


class NGramSimilarity:
    """
    N-gram based similarity calculator
    
    Compares documents based on sequences of N consecutive words.
    Useful for detecting paraphrasing and structural similarity.
    """
    
    def __init__(self, n: int = 3):
        """
        Initialize N-gram similarity calculator
        
        Args:
            n: Size of n-grams (default: 3 for trigrams)
        """
        self.n = n
    
    def extract_ngrams(self, text: str) -> List[str]:
        """
        Extract n-grams from text
        
        Args:
            text: Input text
            
        Returns:
            list: List of n-grams
        """
        words = text.split()
        ngrams = []
        
        for i in range(len(words) - self.n + 1):
            ngram = ' '.join(words[i:i + self.n])
            ngrams.append(ngram)
        
        return ngrams
    
    def calculate_similarity(self, text1: str, text2: str) -> Tuple[float, List[str]]:
        """
        Calculate n-gram similarity between two texts
        
        Args:
            text1: First text
            text2: Second text
            
        Returns:
            tuple: (similarity_score, matching_ngrams)
        """
        # Extract n-grams
        ngrams1 = set(self.extract_ngrams(text1))
        ngrams2 = set(self.extract_ngrams(text2))
        
        # Handle empty sets
        if not ngrams1 or not ngrams2:
            return 0.0, []
        
        # Find matching n-grams
        matching = ngrams1.intersection(ngrams2)
        
        # Calculate Jaccard similarity
        union = ngrams1.union(ngrams2)
        similarity = len(matching) / len(union) if union else 0.0
        
        return similarity, list(matching)
    
    def overlap_ratio(self, text1: str, text2: str) -> float:
        """
        Calculate overlap coefficient (focus on smaller document)
        
        Args:
            text1: First text
            text2: Second text
            
        Returns:
            float: Overlap ratio (0-1)
        """
        ngrams1 = set(self.extract_ngrams(text1))
        ngrams2 = set(self.extract_ngrams(text2))
        
        if not ngrams1 or not ngrams2:
            return 0.0
        
        matching = len(ngrams1.intersection(ngrams2))
        min_size = min(len(ngrams1), len(ngrams2))
        
        return matching / min_size if min_size > 0 else 0.0