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
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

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

# ===============================
# USER CRUD TESTS
# ===============================

def test_create_user(db):
    """Test creating a user"""
    user = user_crud.create_user(
        db=db,
        email="test@example.com",
        username="testuser",
        hashed_password="hashed_password_123",
        full_name="Test User"
    )
    assert user.id is not None
    assert user.email == "test@example.com"
    assert user.username == "testuser"
    assert user.is_active == True
    print("✅ User creation test passed")

def test_get_user(db):
    """Test getting a user by ID"""
    user = user_crud.create_user(db, "test@example.com", "testuser", "hashed_pass")
    retrieved_user = user_crud.get(db, user.id)
    assert retrieved_user is not None
    assert retrieved_user.id == user.id
    assert retrieved_user.email == user.email
    print("✅ User retrieval test passed")

def test_get_user_by_email(db):
    """Test getting a user by email"""
    user = user_crud.create_user(db, "test@example.com", "testuser", "hashed_pass")
    retrieved_user = user_crud.get_by_email(db, "test@example.com")
    assert retrieved_user is not None
    assert retrieved_user.id == user.id
    print("✅ User by email test passed")

def test_get_user_by_username(db):
    """Test getting a user by username"""
    user = user_crud.create_user(db, "test@example.com", "testuser", "hashed_pass")
    retrieved_user = user_crud.get_by_username(db, "testuser")
    assert retrieved_user is not None
    assert retrieved_user.id == user.id
    print("✅ User by username test passed")

def test_update_user(db):
    """Test updating a user"""
    user = user_crud.create_user(db, "test@example.com", "testuser", "hashed_pass")
    updated_user = user_crud.update_user(db, user, email="newemail@example.com", full_name="New Name")
    assert updated_user.email == "newemail@example.com"
    assert updated_user.full_name == "New Name"
    print("✅ User update test passed")

def test_delete_user(db):
    """Test deleting a user"""
    user = user_crud.create_user(db, "test@example.com", "testuser", "hashed_pass")
    user_id = user.id
    deleted_user = user_crud.delete(db, user_id)
    assert deleted_user is not None
    retrieved_user = user_crud.get(db, user_id)
    assert retrieved_user is None
    print("✅ User deletion test passed")

# ===============================
# DOCUMENT CRUD TESTS
# ===============================

def test_create_document(db):
    """Test creating a document"""
    user = user_crud.create_user(db, "test@example.com", "testuser", "hashed_pass")
    document = document_crud.create_document(
        db=db,
        user_id=user.id,
        filename="test_doc_123.txt",
        original_filename="test.txt",
        file_path="/uploads/test_doc_123.txt",
        file_size=1024,
        file_type=DocumentType.TXT,
        title="Test Document"
    )
    assert document.id is not None
    assert document.filename == "test_doc_123.txt"
    assert document.user_id == user.id
    assert document.status == DocumentStatus.UPLOADED
    print("✅ Document creation test passed")

def test_get_documents_by_user(db):
    """Test getting all documents for a user"""
    user = user_crud.create_user(db, "test@example.com", "testuser", "hashed_pass")
    doc1 = document_crud.create_document(db, user.id, "doc1.txt", "doc1.txt", "/path1", 100, DocumentType.TXT)
    doc2 = document_crud.create_document(db, user.id, "doc2.txt", "doc2.txt", "/path2", 200, DocumentType.TXT)
    
    user_docs = document_crud.get_by_user(db, user.id)
    assert len(user_docs) == 2
    print("✅ Get documents by user test passed")

def test_update_document_status(db):
    """Test updating document status"""
    user = user_crud.create_user(db, "test@example.com", "testuser", "hashed_pass")
    document = document_crud.create_document(db, user.id, "test.txt", "test.txt", "/path", 100, DocumentType.TXT)
    
    updated_doc = document_crud.update_status(db, document, DocumentStatus.PROCESSING)
    assert updated_doc.status == DocumentStatus.PROCESSING
    print("✅ Document status update test passed")

def test_update_document_content(db):
    """Test updating document content"""
    user = user_crud.create_user(db, "test@example.com", "testuser", "hashed_pass")
    document = document_crud.create_document(db, user.id, "test.txt", "test.txt", "/path", 100, DocumentType.TXT)
    
    raw_text = "This is a test document with some content."
    processed_text = "this is a test document with some content"
    
    updated_doc = document_crud.update_content(db, document, raw_text, processed_text)
    assert updated_doc.raw_text == raw_text
    assert updated_doc.word_count > 0
    print("✅ Document content update test passed")

def test_soft_delete_document(db):
    """Test soft deleting a document"""
    user = user_crud.create_user(db, "test@example.com", "testuser", "hashed_pass")
    document = document_crud.create_document(db, user.id, "test.txt", "test.txt", "/path", 100, DocumentType.TXT)
    
    deleted_doc = document_crud.soft_delete(db, document.id)
    assert deleted_doc.is_deleted == True
    assert deleted_doc.status == DocumentStatus.DELETED
    print("✅ Document soft delete test passed")

# ===============================
# ANALYSIS CRUD TESTS
# ===============================

def test_create_analysis(db):
    """Test creating an analysis"""
    user = user_crud.create_user(db, "test@example.com", "testuser", "hashed_pass")
    document = document_crud.create_document(db, user.id, "test.txt", "test.txt", "/path", 100, DocumentType.TXT)
    
    analysis = analysis_crud.create_analysis(
        db=db,
        user_id=user.id,
        source_document_id=document.id,
        analysis_type=AnalysisType.DOCUMENT_TO_CORPUS,
        threshold=50.0
    )
    assert analysis.id is not None
    assert analysis.user_id == user.id
    assert analysis.source_document_id == document.id
    assert analysis.status == AnalysisStatus.PENDING
    print("✅ Analysis creation test passed")

def test_get_analyses_by_user(db):
    """Test getting all analyses for a user"""
    user = user_crud.create_user(db, "test@example.com", "testuser", "hashed_pass")
    document = document_crud.create_document(db, user.id, "test.txt", "test.txt", "/path", 100, DocumentType.TXT)
    
    analysis1 = analysis_crud.create_analysis(db, user.id, document.id)
    analysis2 = analysis_crud.create_analysis(db, user.id, document.id)
    
    user_analyses = analysis_crud.get_by_user(db, user.id)
    assert len(user_analyses) == 2
    print("✅ Get analyses by user test passed")

def test_update_analysis_status(db):
    """Test updating analysis status"""
    user = user_crud.create_user(db, "test@example.com", "testuser", "hashed_pass")
    document = document_crud.create_document(db, user.id, "test.txt", "test.txt", "/path", 100, DocumentType.TXT)
    analysis = analysis_crud.create_analysis(db, user.id, document.id)
    
    updated_analysis = analysis_crud.update_status(db, analysis, AnalysisStatus.PROCESSING)
    assert updated_analysis.status == AnalysisStatus.PROCESSING
    assert updated_analysis.started_at is not None
    print("✅ Analysis status update test passed")

def test_update_analysis_results(db):
    """Test updating analysis results"""
    user = user_crud.create_user(db, "test@example.com", "testuser", "hashed_pass")
    document = document_crud.create_document(db, user.id, "test.txt", "test.txt", "/path", 100, DocumentType.TXT)
    analysis = analysis_crud.create_analysis(db, user.id, document.id)
    
    updated_analysis = analysis_crud.update_results(
        db, analysis,
        overall_score=75.5,
        max_score=90.0,
        min_score=60.0,
        avg_score=75.5,
        total_comparisons=10,
        processing_time=2.5
    )
    assert updated_analysis.overall_similarity_score == 75.5
    assert updated_analysis.risk_level == "high"
    print("✅ Analysis results update test passed")

# ===============================
# SIMILARITY MATCH CRUD TESTS
# ===============================

def test_create_similarity_match(db):
    """Test creating a similarity match"""
    user = user_crud.create_user(db, "test@example.com", "testuser", "hashed_pass")
    document = document_crud.create_document(db, user.id, "test.txt", "test.txt", "/path", 100, DocumentType.TXT)
    analysis = analysis_crud.create_analysis(db, user.id, document.id)
    
    match = similarity_match_crud.create_match(
        db=db,
        analysis_id=analysis.id,
        source_document_id=document.id,
        similarity_score=85.5,
        match_type=MatchType.EXACT,
        source_snippet="Test snippet from source",
        match_snippet="Test snippet from match"
    )
    assert match.id is not None
    assert match.similarity_score == 85.5
    assert match.match_type == MatchType.EXACT
    print("✅ Similarity match creation test passed")

def test_get_matches_by_analysis(db):
    """Test getting all matches for an analysis"""
    user = user_crud.create_user(db, "test@example.com", "testuser", "hashed_pass")
    document = document_crud.create_document(db, user.id, "test.txt", "test.txt", "/path", 100, DocumentType.TXT)
    analysis = analysis_crud.create_analysis(db, user.id, document.id)
    
    match1 = similarity_match_crud.create_match(db, analysis.id, document.id, 85.0)
    match2 = similarity_match_crud.create_match(db, analysis.id, document.id, 90.0)
    match3 = similarity_match_crud.create_match(db, analysis.id, document.id, 75.0)
    
    matches = similarity_match_crud.get_by_analysis(db, analysis.id)
    assert len(matches) == 3
    # Should be ordered by score descending
    assert matches[0].similarity_score == 90.0
    print("✅ Get matches by analysis test passed")

def test_get_top_matches(db):
    """Test getting top N matches"""
    user = user_crud.create_user(db, "test@example.com", "testuser", "hashed_pass")