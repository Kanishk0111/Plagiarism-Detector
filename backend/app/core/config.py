from pydantic_settings import BaseSettings
from typing import List
import os

class Settings(BaseSettings):
    """Application settings"""
    
    # Project Info
    PROJECT_NAME: str = "Plagiarism Detection System"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    
    # API Settings
    API_V1_STR: str = "/api/v1"
    
    # Security
    SECRET_KEY: str = os.getenv(
        "SECRET_KEY", 
        "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30  # 30 days
    
    # Password Requirements
    MIN_PASSWORD_LENGTH: int = 8
    REQUIRE_UPPERCASE: bool = True
    REQUIRE_LOWERCASE: bool = True
    REQUIRE_DIGIT: bool = True
    REQUIRE_SPECIAL_CHAR: bool = False
    
    # =====================================================
    # CORS CONFIGURATION
    # =====================================================
    # Allowed origins for frontend apps
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",       # Local React app
        "http://127.0.0.1:3000",       # Alternate local dev
        "http://localhost:8000",       # Local FastAPI testing
        "http://localhost:3001",      # ← ADD THIS
        "http://127.0.0.1:3001",
        # Add production domain when deployed, e.g.:
        # "https://yourfrontenddomain.com",
    ]

    # Hosts allowed to connect (optional)
    ALLOWED_HOSTS: List[str] = ["localhost", "127.0.0.1"]

    @property
    def cors_origins(self) -> List[str]:
        """Return sanitized list of allowed CORS origins"""
        return [origin.strip() for origin in self.BACKEND_CORS_ORIGINS if origin.strip()]

    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql://plagiarism_user:plagiarism_pass@localhost:5432/plagiarism_db"
    )
    
    # Redis
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    # File Upload
    UPLOAD_DIR: str = "uploads"
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10 MB
    ALLOWED_FILE_TYPES: List[str] = ["txt", "docx", "pdf"]
    
    class Config:
        case_sensitive = True

settings = Settings()
