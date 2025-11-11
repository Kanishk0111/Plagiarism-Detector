import pytest
import numpy as np
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from app.services.similarity import (
    SimilarityCalculator,
    SimilarityConfig,
    SimilarityResult,
    TFIDFVectorizer,
    CosineSimilarity,
    NGramSimilarity
)

# Test fixtures
@pytest.fixture
def sample_texts():
    """Sample texts for testing"""
    return {
        'original': "The quick brown fox jumps over the lazy dog",
        'identical': "The quick brown fox jumps over the lazy dog",
        'similar': "The fast brown fox leaps over the sleepy dog",
        'different': "Python is a programming language used for data science",
        'paraphrase': "A brown fox that is quick jumps over a dog that is lazy"
    }

@pytest.fixture
def corpus_texts():
    """Corpus documents for testing"""
    return [
        "Machine learning is a subset of artificial intelligence",
        "Natural language processing deals with text analysis",
        "The quick brown fox jumps over the lazy dog is a pangram",
        "Data science involves statistics and programming",
        "Neural networks are inspired by biological neurons"
    ]

@pytest.fixture
def calculator():
    """Similarity calculator with default config"""
    config = SimilarityConfig(threshold=50.0, algorithm="tfidf_cosine")
    return SimilarityCalculator(config)

# ===============================
# TF-IDF VECTORIZER TESTS
# ===============================

def test_tfidf_fit_transform():
    """Test TF-IDF fitting and transformation"""
    docs = [
        "the cat sat on the mat",
        "the dog sat on the log",
        "cats and dogs are pets"
    ]
    
    vectorizer = TFIDFVectorizer()
    vectors = vectorizer.fit_transform(docs)
    
    assert vectors.shape[0] == 3  # 3 documents
    assert vectors.shape[1] > 0  # Has features
    assert len(vectorizer.get_feature_names()) > 0
    print("✅ TF-IDF fit_transform test passed")

def test_tfidf_vocabulary():
    """Test TF-IDF vocabulary building"""
    docs = ["hello world", "world peace", "hello peace"]
    
    vectorizer = TFIDFVectorizer()
    vectorizer.fit(docs)
    
    vocab = vectorizer.get_feature_names()
    assert "hello" in vocab
    assert "world" in vocab
    assert "peace" in vocab
    print("✅ TF-IDF vocabulary test passed")

def test_tfidf_max_features():
    """Test TF-IDF with max features limit"""
    docs = ["word1 word2 word3", "word2 word3 word4", "word3 word4 word5"]
    
    vectorizer = TFIDFVectorizer(max_features=2)
    vectorizer.fit(docs)
    
    assert len(vectorizer.get_feature_names()) == 2
    print("✅ TF-IDF max features test passed")

def test_tfidf_empty_documents():
    """Test TF-IDF with empty document list"""
    vectorizer = TFIDFVectorizer()
    
    with pytest.raises(ValueError):
        vectorizer.fit([])
    print("✅ TF-IDF empty documents test passed")

# ===============================
# COSINE SIMILARITY TESTS
# ===============================

def test_cosine_similarity_identical():
    """Test cosine similarity with identical vectors"""
    vector = np.array([1, 2, 3, 4, 5])
    similarity = CosineSimilarity.calculate(vector, vector)
    
    assert abs(similarity - 1.0) < 0.001  # Should be 1.0
    print("✅ Cosine similarity identical test passed")

def test_cosine_similarity_orthogonal():
    """Test cosine similarity with orthogonal vectors"""
    vector1 = np.array([1, 0, 0])
    vector2 = np.array([0, 1, 0])
    similarity = CosineSimilarity.calculate(vector1, vector2)
    
    assert abs(similarity - 0.0) < 0.001  # Should be 0.0
    print("✅ Cosine similarity orthogonal test passed")

def test_cosine_similarity_matrix():
    """Test pairwise cosine similarity matrix"""
    vectors = np.array([
        [1, 0, 0],
        [1, 0, 0],
        [0, 1, 0]
    ])
    
    matrix = CosineSimilarity.calculate_matrix(vectors)
    
    assert matrix.shape == (3, 3)
    assert abs(matrix[0, 1] - 1.0) < 0.001  # Identical vectors
    assert abs(matrix[0, 2] - 0.0) < 0.001  # Orthogonal vectors
    print("✅ Cosine similarity matrix test passed")

def test_cosine_similarity_zero_vectors():
    """Test cosine similarity with zero vectors"""
    vector1 = np.array([0, 0, 0])
    vector2 = np.array([1, 2, 3])
    similarity = CosineSimilarity.calculate(vector1, vector2)
    
    assert similarity == 0.0
    print("✅ Cosine similarity zero vector test passed")

# ===============================
# N-GRAM SIMILARITY TESTS
# ===============================

def test_ngram_extraction():
    """Test n-gram extraction"""
    ngram = NGramSimilarity(n=3)
    text = "the quick brown fox"
    trigrams = ngram.extract_ngrams(text)
    
    assert len(trigrams) == 2
    assert "the quick brown" in trigrams
    assert "quick brown fox" in trigrams
    print("✅ N-gram extraction test passed")

def test_ngram_similarity_identical():
    """Test n-gram similarity with identical texts"""
    ngram = NGramSimilarity(n=3)
    text = "the quick brown fox jumps"
    
    similarity, matches = ngram.calculate_similarity(text, text)
    
    assert similarity == 1.0
    assert len(matches) > 0
    print("✅ N-gram identical similarity test passed")

def test_ngram_similarity_different():
    """Test n-gram similarity with different texts"""
    ngram = NGramSimilarity(n=3)
    text1 = "the quick brown fox"
    text2 = "python programming language"
    
    similarity, matches = ngram.calculate_similarity(text1, text2)
    
    assert similarity == 0.0
    assert len(matches) == 0
    print("✅ N-gram different similarity test passed")

def test_ngram_overlap_ratio():
    """Test n-gram overlap ratio"""
    ngram = NGramSimilarity(n=2)
    text1 = "hello world"
    text2 = "hello python world"
    
    ratio = ngram.overlap_ratio(text1, text2)
    
    assert 0 <= ratio <= 1
    print("✅ N-gram overlap ratio test passed")

# ===============================
# SIMILARITY CONFIG TESTS
# ===============================

def test_similarity_config_default():
    """Test default similarity configuration"""
    config = SimilarityConfig()
    config.validate()
    
    assert config.threshold == 50.0
    assert config.algorithm == "tfidf_cosine"
    assert config.ngram_size == 3
    print("✅ Similarity config default test passed")

def test_similarity_config_validation():
    """Test similarity configuration validation"""
    # Invalid threshold
    with pytest.raises(ValueError):
        config = SimilarityConfig(threshold=150.0)
        config.validate()
    
    # Invalid algorithm
    with pytest.raises(ValueError):
        config = SimilarityConfig(algorithm="unknown")
        config.validate()
    
    print("✅ Similarity config validation test passed")

def test_similarity_config_custom():
    """Test custom similarity configuration"""
    config = SimilarityConfig(
        threshold=75.0,
        algorithm="hybrid",
        ngram_size=4,
        ngram_weight=0.4
    )
    config.validate()
    
    assert config.threshold == 75.0
    assert config.algorithm == "hybrid"
    assert config.ngram_size == 4
    assert config.ngram_weight == 0.4
    print("✅ Similarity config custom test passed")

# ===============================
# SIMILARITY CALCULATOR TESTS
# ===============================

def test_calculator_initialization():
    """Test similarity calculator initialization"""
    config = SimilarityConfig(threshold=60.0)
    calc = SimilarityCalculator(config)
    
    assert calc.config.threshold == 60.0
    assert not calc.is_fitted
    print("✅ Calculator initialization test passed")

def test_calculator_fit(calculator, corpus_texts):
    """Test calculator fitting"""
    calculator.fit(corpus_texts)
    
    assert calculator.is_fitted
    assert len(calculator.tfidf_vectorizer.vocabulary_) > 0
    print("✅ Calculator fit test passed")

def test_tfidf_similarity_identical(calculator, sample_texts, corpus_texts):
    """Test TF-IDF similarity with identical texts"""
    calculator.fit(corpus_texts)
    
    result = calculator.calculate_similarity(
        sample_texts['original'],
        sample_texts['identical']
    )
    
    assert result.similarity_score > 95.0
    assert result.is_plagiarized
    assert result.algorithm_used == "tfidf_cosine"
    print("✅ TF-IDF identical similarity test passed")

def test_tfidf_similarity_different(calculator, sample_texts, corpus_texts):
    """Test TF-IDF similarity with different texts"""
    calculator.fit(corpus_texts)
    
    result = calculator.calculate_similarity(
        sample_texts['original'],
        sample_texts['different']
    )
    
    assert result.similarity_score < 50.0
    assert not result.is_plagiarized
    print("✅ TF-IDF different similarity test passed")

def test_tfidf_similarity_similar(calculator, sample_texts, corpus_texts):
    """Test TF-IDF similarity with similar texts"""
    calculator.fit(corpus_texts)
    
    result = calculator.calculate_similarity(
        sample_texts['original'],
        sample_texts['similar']
    )
    
    assert result.similarity_score > 30.0
    assert result.similarity_score < 90.0
    print("✅ TF-IDF similar similarity test passed")

def test_ngram_similarity_calculation(sample_texts, corpus_texts):
    """Test N-gram similarity calculation"""
    config = SimilarityConfig(algorithm="ngram", threshold=40.0)
    calc = SimilarityCalculator(config)
    calc.fit(corpus_texts)
    
    result = calc.calculate_similarity(
        sample_texts['original'],
        sample_texts['similar']
    )
    
    assert result.algorithm_used == "ngram"
    assert isinstance(result.matching_segments, list)
    print("✅ N-gram similarity calculation test passed")

def test_hybrid_similarity(sample_texts, corpus_texts):
    """Test hybrid similarity algorithm"""
    config = SimilarityConfig(
        algorithm="hybrid",
        threshold=50.0,
        ngram_weight=0.3
    )
    calc = SimilarityCalculator(config)
    calc.fit(corpus_texts)
    
    result = calc.calculate_similarity(
        sample_texts['original'],
        sample_texts['similar']
    )
    
    assert result.algorithm_used == "hybrid"
    assert 'tfidf_score' in result.details
    assert 'ngram_score' in result.details
    print("✅ Hybrid similarity test passed")

def test_compare_with_corpus(calculator, sample_texts, corpus_texts):
    """Test comparison with corpus documents"""
    calculator.fit(corpus_texts)
    
    results = calculator.compare_with_corpus(
        sample_texts['original'],
        corpus_texts,
        top_k=3
    )
    
    assert len(results) <= 3
    assert all(isinstance(r[1], SimilarityResult) for r in results)
    
    # Results should be sorted by score (descending)
    scores = [r[1].similarity_score for r in results]
    assert scores == sorted(scores, reverse=True)
    
    print("✅ Compare with corpus test passed")

def test_batch_compare(calculator):
    """Test batch comparison"""
    source_texts = ["hello world", "python programming"]
    target_texts = ["hello python", "world programming", "data science"]
    
    calculator.fit(source_texts + target_texts)
    
    matrix = calculator.batch_compare(source_texts, target_texts)
    
    assert matrix.shape == (2, 3)  # 2 sources x 3 targets
    assert np.all(matrix >= 0)
    assert np.all(matrix <= 100)
    print("✅ Batch compare test passed")

def test_similarity_statistics(calculator):
    """Test similarity statistics calculation"""
    scores = [25.5, 45.8, 67.2, 89.3, 12.1, 55.0]
    
    stats = calculator.get_similarity_statistics(scores)
    
    assert stats['min'] == 12.1
    assert stats['max'] == 89.3
    assert stats['count'] == 6
    assert 'mean' in stats
    assert 'median' in stats
    assert 'std' in stats
    print("✅ Similarity statistics test passed")

def test_threshold_behavior():
    """Test threshold behavior"""
    config = SimilarityConfig(threshold=70.0)
    calc = SimilarityCalculator(config)
    
    docs = ["test document one", "test document two"]
    calc.fit(docs)
    
    result = calc.calculate_similarity(docs[0], docs[1])
    
    # Check if plagiarism flag matches threshold
    if result.similarity_score >= 70.0:
        assert result.is_plagiarized
    else:
        assert not result.is_plagiarized
    
    print("✅ Threshold behavior test passed")

# ===============================
# INTEGRATION TESTS
# ===============================

def test_full_similarity_pipeline(sample_texts, corpus_texts):
    """Test complete similarity calculation pipeline"""
    # Initialize calculator
    config = SimilarityConfig(
        threshold=60.0,
        algorithm="hybrid",
        ngram_size=3,
        ngram_weight=0.3
    )
    calc = SimilarityCalculator(config)
    
    # Fit on corpus
    calc.fit(corpus_texts)
    
    # Calculate similarity
    result = calc.calculate_similarity(
        sample_texts['original'],
        sample_texts['similar']
    )
    
    # Verify result structure
    assert isinstance(result, SimilarityResult)
    assert 0 <= result.similarity_score <= 100
    assert isinstance(result.is_plagiarized, bool)
    assert result.algorithm_used == "hybrid"
    assert result.details is not None
    
    # Convert to dict
    result_dict = result.to_dict()
    assert 'similarity_score' in result_dict
    assert 'is_plagiarized' in result_dict
    
    print("✅ Full similarity pipeline test passed")

def test_real_world_scenario():
    """Test real-world plagiarism detection scenario"""
    # Original text
    original = """
    Machine learning is a subset of artificial intelligence that focuses
    on developing algorithms that can learn from and make predictions on data.
    It uses statistical techniques to give computers the ability to learn
    without being explicitly programmed.
    """
    
    # Paraphrased version (high similarity)
    paraphrased = """
    Machine learning represents a branch of AI that concentrates on creating
    algorithms capable of learning from data and making predictions.
    Statistical methods are employed to enable computers to learn
    without explicit programming.
    """
    
    # Different text (low similarity)
    different = """
    Python is a high-level programming language known for its simplicity
    and readability. It supports multiple programming paradigms including
    procedural, object-oriented, and functional programming.
    """
    
    corpus = [original, different]
    
    # Test with TF-IDF
    config = SimilarityConfig(threshold=50.0, algorithm="tfidf_cosine")
    calc = SimilarityCalculator(config)
    calc.fit(corpus)
    
    # Original vs Paraphrased (should be high)
    result1 = calc.calculate_similarity(original, paraphrased)
    assert result1.similarity_score > 30.0  # Should detect similarity
    
    # Original vs Different (should be low)
    result2 = calc.calculate_similarity(original, different)
    assert result2.similarity_score < 50.0  # Should be different
    
    print("✅ Real-world scenario test passed")

# ===============================
# PERFORMANCE TESTS
# ===============================

def test_large_corpus_performance():
    """Test performance with large corpus"""
    # Generate large corpus
    corpus = [f"document number {i} with some content" for i in range(100)]
    
    config = SimilarityConfig(algorithm="tfidf_cosine")
    calc = SimilarityCalculator(config)
    
    # Should fit without errors
    calc.fit(corpus)
    
    # Should compare quickly
    test_doc = "document number test with content"
    results = calc.compare_with_corpus(test_doc, corpus, top_k=10)
    
    assert len(results) == 10
    print("✅ Large corpus performance test passed")

# ===============================
# Run all tests
# ===============================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])