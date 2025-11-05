# app/services/plagiarism_service.py
import re
from typing import List, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def _clean_text(text: str) -> str:
    """Lightweight cleaning: lowercase, collapse whitespace, remove non-printables."""
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r'\s+', ' ', text)
    text = text.strip()
    return text

def compute_tfidf_similarities(query_text: str, corpus_texts: List[str]) -> List[float]:
    """
    Compute cosine similarity scores between a single query_text and a list of corpus_texts.
    Returns list of floats (same order as corpus_texts) in range [0.0, 1.0].
    """
    query = _clean_text(query_text)
    corpus = [_clean_text(t) for t in corpus_texts]

    # In case a corpus doc is empty, replace with a blank string
    # Build TF-IDF vectors; fit on all documents (query + corpus)
    docs = [query] + corpus
    vectorizer = TfidfVectorizer(stop_words='english', max_features=50000)
    tfidf = vectorizer.fit_transform(docs)  # shape: (1 + N, features)

    # Cosine similarity between query vector (row 0) and each corpus row (1..N)
    sims = cosine_similarity(tfidf[0:1], tfidf[1:]).flatten()
    # Convert to float for JSON / storage
    return [float(s) for s in sims]

def get_top_k_results(query_text: str, corpus_texts: List[str], top_k: int = 5) -> List[Tuple[int, float]]:
    """
    Returns a list of (corpus_index, similarity_score) sorted desc, limited to top_k.
    corpus_index is the index into corpus_texts.
    """
    if not corpus_texts:
        return []
    sims = compute_tfidf_similarities(query_text, corpus_texts)
    indexed = list(enumerate(sims))
    indexed.sort(key=lambda x: x[1], reverse=True)
    return indexed[:top_k]
