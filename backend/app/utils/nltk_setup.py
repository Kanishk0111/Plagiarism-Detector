import nltk

def ensure_nltk_data():
    nltk.download("punkt", quiet=True)
    nltk.download("punkt_tab", quiet=True)

    # Check for the base tokenizer, not PY3_tab
    nltk.data.find("tokenizers/punkt")
