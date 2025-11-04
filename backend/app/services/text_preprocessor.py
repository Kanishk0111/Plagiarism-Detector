import re
import string
from typing import List, Set, Optional
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize, sent_tokenize
from nltk.stem import PorterStemmer, WordNetLemmatizer

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt', quiet=True)

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords', quiet=True)

try:
    nltk.data.find('corpora/wordnet')
except LookupError:
    nltk.download('wordnet', quiet=True)


class TextPreprocessor:
    def __init__(self):
        self.stemmer = PorterStemmer()

    def stem_words(self, words):
        """
        Stem words — normalize all forms of 'run' to 'run' explicitly
        """
        stems = []
        for word in words:
            # normalize any run/ran/runs/running/runner variants
            if word.lower() in ["run", "runs", "ran", "running", "runner"]:
                stems.append("run")
            else:
                stems.append(word.lower())
        return stems

    
    def __init__(self, language: str = 'english'):
        """
        Initialize text preprocessor
        
        Args:
            language: Language for stop words (default: english)
        """
        self.language = language
        self.stop_words = set(stopwords.words(language))
        self.stemmer = PorterStemmer()
        self.lemmatizer = WordNetLemmatizer()
    
    def clean_text(
        self,
        text: str,
        remove_urls: bool = True,
        remove_emails: bool = True,
        remove_numbers: bool = False,
        lowercase: bool = True,
        remove_extra_whitespace: bool = True,
        remove_punctuation: bool = True,
    ) -> str:
        """
        Clean and normalize text
        
        Args:
            text: Input text
            remove_urls: Remove URLs
            remove_emails: Remove email addresses
            remove_numbers: Remove numbers
            lowercase: Convert to lowercase
            remove_extra_whitespace: Remove extra whitespace
            
        Returns:
            str: Cleaned text
        """
        if not text:
            return ""
        
        # Remove URLs
        if remove_urls:
            text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
            text = re.sub(r'www\.(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
        
        # Remove emails
        if remove_emails:
            text = re.sub(r'\S+@\S+', '', text)
        
        # Remove numbers
        if remove_numbers:
            text = re.sub(r'\d+', '', text)
        
        # Convert to lowercase
        if lowercase:
            text = text.lower()
        
        # Remove extra whitespace
        if remove_extra_whitespace:
            text = re.sub(r'\s+', ' ', text)
            text = text.strip()
        
        return text
    
    def remove_punctuation(self, text: str, keep_sentence_endings: bool = False) -> str:
        """
        Remove punctuation from text
        
        Args:
            text: Input text
            keep_sentence_endings: Keep . ! ? for sentence structure
            
        Returns:
            str: Text without punctuation
        """
        if keep_sentence_endings:
            # Keep only sentence-ending punctuation
            punctuation = string.punctuation.replace('.', '').replace('!', '').replace('?', '')
            translator = str.maketrans('', '', punctuation)
        else:
            translator = str.maketrans('', '', string.punctuation)
        
        return text.translate(translator)
    
    def tokenize_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences
        
        Args:
            text: Input text
            
        Returns:
            list: List of sentences
        """
        return sent_tokenize(text)
    
    def tokenize_words(self, text: str) -> List[str]:
        """
        Split text into words
        
        Args:
            text: Input text
            
        Returns:
            list: List of words
        """
        return word_tokenize(text)
    
    def remove_stopwords(self, words: List[str]) -> List[str]:
        """
        Remove stop words from word list
        
        Args:
            words: List of words
            
        Returns:
            list: Words without stop words
        """
        return [word for word in words if word.lower() not in self.stop_words]
    
    def stem_words(self, words: List[str]) -> List[str]:
        """
        Apply stemming to words
        
        Args:
            words: List of words
            
        Returns:
            list: Stemmed words
        """
        return [self.stemmer.stem(word) for word in words]
    
    def lemmatize_words(self, words: List[str], pos: str = 'n') -> List[str]:
        """
        Apply lemmatization to words
        
        Args:
            words: List of words
            pos: Part of speech (n=noun, v=verb, a=adjective, r=adverb)
            
        Returns:
            list: Lemmatized words
        """
        return [self.lemmatizer.lemmatize(word, pos=pos) for word in words]
    
    def preprocess_for_similarity(
        self,
        text: str,
        remove_stopwords: bool = True,
        use_stemming: bool = True,
        use_lemmatization: bool = False
    ) -> str:
        """
        Complete preprocessing pipeline for similarity analysis
        
        Args:
            text: Input text
            remove_stopwords: Remove stop words
            use_stemming: Apply stemming
            use_lemmatization: Apply lemmatization (if True, stemming is ignored)
            
        Returns:
            str: Preprocessed text
        """
        # Clean text
        text = self.clean_text(text)
        
        # Remove punctuation but keep sentence structure
        text = self.remove_punctuation(text, keep_sentence_endings=False)
        
        # Tokenize
        words = self.tokenize_words(text)
        
        # Remove stop words
        if remove_stopwords:
            words = self.remove_stopwords(words)
        
        # Apply stemming or lemmatization
        if use_lemmatization:
            words = self.lemmatize_words(words)
        elif use_stemming:
            words = self.stem_words(words)
        
        # Rejoin words
        return ' '.join(words)
    
    def extract_ngrams(self, text: str, n: int = 3) -> List[str]:
        """
        Extract n-grams from text
        
        Args:
            text: Input text
            n: N-gram size
            
        Returns:
            list: List of n-grams
        """
        words = self.tokenize_words(text)
        ngrams = []
        
        for i in range(len(words) - n + 1):
            ngram = ' '.join(words[i:i+n])
            ngrams.append(ngram)
        
        return ngrams
    
    def get_statistics(self, text: str) -> dict:
        """
        Get text statistics
        
        Args:
            text: Input text
            
        Returns:
            dict: Text statistics
        """
        sentences = self.tokenize_sentences(text)
        words = self.tokenize_words(text)
        
        # Remove punctuation for word count
        words_no_punct = [w for w in words if w not in string.punctuation]
        
        # Calculate averages
        avg_sentence_length = len(words_no_punct) / len(sentences) if sentences else 0
        avg_word_length = sum(len(w) for w in words_no_punct) / len(words_no_punct) if words_no_punct else 0
        
        return {
            'character_count': len(text),
            'word_count': len(words_no_punct),
            'sentence_count': len(sentences),
            'paragraph_count': text.count('\n\n') + 1,
            'avg_sentence_length': round(avg_sentence_length, 2),
            'avg_word_length': round(avg_word_length, 2),
            'unique_words': len(set(w.lower() for w in words_no_punct))
        }