import re
import nltk
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# ===============================
# Ensure NLTK resources are available
# ===============================
nltk_packages = ["stopwords", "punkt", "punkt_tab"]
for pkg in nltk_packages:
    try:
        nltk.data.find(f"corpora/{pkg}") if pkg == "stopwords" else nltk.data.find(f"tokenizers/{pkg}")
    except LookupError:
        nltk.download(pkg, quiet=True)

from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize

STOPWORDS = set(stopwords.words("english"))

# ===============================
# Text Cleaning and Preprocessing
# ===============================
def clean_text(text: str) -> str:
    """Lowercase, remove punctuation and stopwords."""
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r"[^a-z\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    tokens = word_tokenize(text)
    filtered = [word for word in tokens if word.isalpha() and word not in STOPWORDS]

    return " ".join(filtered)

# ===============================
# TF-IDF Cosine Similarity
# ===============================
def compute_tfidf_similarity(text1: str, text2: str) -> dict:
    """
    Compute cosine similarity between two texts using TF-IDF.
    Returns similarity score (0.0–1.0) and metadata.
    """
    text1_clean = clean_text(text1)
    text2_clean = clean_text(text2)

    if not text1_clean or not text2_clean:
        return {"similarity_score": 0.0, "method": "tfidf_cosine"}

    vectorizer = TfidfVectorizer()
    tfidf_matrix = vectorizer.fit_transform([text1_clean, text2_clean])
    similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]

    return {
        "similarity_score": round(float(similarity), 4),
        "method": "tfidf_cosine"
    }

# ===============================
# Compare with Multiple Corpus Documents
# ===============================
def compare_with_corpus(source_text: str, corpus_texts: list) -> list:
    """
    Compare one source text against multiple corpus documents.
    Returns sorted list of similarity results.
    """
    results = []
    for idx, corpus_doc in enumerate(corpus_texts):
        result = compute_tfidf_similarity(source_text, corpus_doc)
        result["corpus_index"] = idx
        results.append(result)

    # Sort from highest to lowest similarity
    return sorted(results, key=lambda x: x["similarity_score"], reverse=True)
