import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models.base import Base
from app.models.user import User
from app.models.document import Document, DocumentType, DocumentStatus
from app.models.analysis import Analysis, AnalysisType, AnalysisStatus
from app.models.similarity_match import SimilarityMatch, MatchType
from app.models.corpus import CorpusDocument
from app.crud import user_crud, document_crud, analysis_crud, similarity_match_crud, corpus_crud
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="function")
def db():
    """Create test database"""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)