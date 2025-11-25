import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    # Database
    DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@localhost:5432/plagiarism_db")
    
    # Security
    SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-here")
    ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = 30
    
    # File Storage
    UPLOAD_DIRECTORY = "uploads"
    CORPUS_DIRECTORY = "corpus"
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
    ALLOWED_EXTENSIONS = {".txt", ".docx", ".pdf"}
    
    # Text Processing
    MIN_SIMILARITY_THRESHOLD = 0.1
    DEFAULT_SIMILARITY_THRESHOLD = 0.5
    MAX_DOCUMENT_SIZE = 1000000  # 1MB text
    
    # Redis (for caching and task queue)
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    # CORS
    ALLOWED_ORIGINS = [
        "http://localhost:3000",  # React dev server
        "http://localhost:3001",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3001",
    ]

settings = Settings()