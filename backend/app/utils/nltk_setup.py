import nltk
import os

def ensure_nltk_data():
    nltk_data_dir = os.path.expanduser("~/nltk_data")

    # Ensure the directory exists
    os.makedirs(nltk_data_dir, exist_ok=True)

    # Point NLTK to this directory
    if nltk_data_dir not in nltk.data.path:
        nltk.data.path.append(nltk_data_dir)

    # Check and download missing packages
    required_packages = ["punkt", "punkt_tab", "stopwords"]
    for pkg in required_packages:
        try:
            if pkg == "stopwords":
                nltk.data.find(f"corpora/{pkg}")
            else:
                nltk.data.find(f"tokenizers/{pkg}")
        except LookupError:
            print(f"🔽 Downloading missing NLTK data: {pkg}")
            nltk.download(pkg, download_dir=nltk_data_dir)
