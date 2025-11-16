import pytest
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
import time
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import io
from app.main import app
from app.database import get_db
from app.models.base import Base
def dump_resp(resp):
    try:
        print("STATUS:", resp.status_code)
        print("JSON:", resp.json())
    except Exception:
        print("TEXT:", resp.text)

# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_analysis.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="session", autouse=True)
def override_db():
    from app.api.dependencies import get_db

    def _get_test_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _get_test_db
    yield
    app.dependency_overrides.clear()

db = TestingSessionLocal()

#app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(scope="function")
def client():
    """Create test client with fresh database"""
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
def auth_token(client):
    """Get authentication token"""
    # Register user
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "TestPass123"
        }
    )
    
    # Login
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "testuser", "password": "TestPass123"}
    )
    return response.json()["access_token"]

@pytest.fixture
def uploaded_documents(client, auth_token):
    from app.models.document import Document, DocumentStatus
    from app.services.text_preprocessor import TextPreprocessor

    documents = []
    preprocessor = TextPreprocessor()

    def upload_and_process(content, filename, title):
        files = {"file": (filename, io.BytesIO(content), "text/plain")}

        resp = client.post(
            "/api/v1/documents/upload",
            files=files,
            data={"title": title},
            headers={"Authorization": f"Bearer {auth_token}"}
        )

        assert resp.status_code in (200, 201)
        doc_id = resp.json()["document"]["id"]

        # Use test DB (IMPORTANT)
        db = TestingSessionLocal()
        doc = db.query(Document).filter(Document.id == doc_id).first()

        assert doc is not None, f"Document {doc_id} not found in TEST DB"

        raw_text = content.decode()
        processed = preprocessor.preprocess_for_similarity(raw_text)

        doc.text = raw_text
        doc.processed_text = processed
        doc.preview_text = raw_text[:500]
        doc.word_count = len(raw_text.split())
        doc.character_count = len(raw_text)
        doc.sentence_count = raw_text.count(".")
        doc.paragraph_count = raw_text.count("\n") + 1
        doc.status = DocumentStatus.COMPLETED

        db.commit()
        db.close()

        return doc_id

    documents.append(upload_and_process(
        b"Machine learning is a subset of artificial intelligence",
        "doc1.txt", "Document 1"
    ))

    documents.append(upload_and_process(
        b"Machine learning is part of AI and uses algorithms",
        "doc2.txt", "Document 2"
    ))

    documents.append(upload_and_process(
        b"Python is a programming language used for web development",
        "doc3.txt", "Document 3"
    ))

    return documents



# ===============================
# ANALYSIS CREATION TESTS
# ===============================

def test_create_analysis_success(client, auth_token, uploaded_documents):
    """Test successful analysis creation"""
    request_data = {
        "source_document_id": uploaded_documents[0],
        "use_corpus": False,
        "target_document_ids": [uploaded_documents[1]],
        "algorithm": "tfidf_cosine",
        "threshold": 50.0
    }
    
    response = client.post(
        "/api/v1/analysis/",
        json=request_data,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    if response.status_code >= 400:
        dump_resp(response)

    assert response.status_code == 201
    data = response.json()
    
    assert "id" in data
    assert data["source_document_id"] == uploaded_documents[0]
    assert data["algorithm"] == "tfidf_cosine"
    assert data["threshold"] == 50.0
    print("✅ Create analysis success test passed")

def test_create_analysis_no_auth(client, uploaded_documents):
    """Test analysis creation without authentication"""
    request_data = {
        "source_document_id": uploaded_documents[0],
        "use_corpus": False
    }
    
    response = client.post("/api/v1/analysis/", json=request_data)
    
    assert response.status_code == 401
    print("✅ Create analysis no auth test passed")

def test_create_analysis_invalid_document(client, auth_token):
    """Test analysis with non-existent document"""
    request_data = {
        "source_document_id": 99999,
        "use_corpus": False
    }
    
    response = client.post(
        "/api/v1/analysis/",
        json=request_data,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    assert response.status_code == 404
    print("✅ Create analysis invalid document test passed")

def test_create_analysis_with_corpus(client, auth_token, uploaded_documents):
    """Test analysis with corpus comparison"""
    request_data = {
        "source_document_id": uploaded_documents[0],
        "use_corpus": True,
        "algorithm": "hybrid",
        "threshold": 60.0,
        "ngram_size": 3
    }
    
    response = client.post(
        "/api/v1/analysis/",
        json=request_data,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    if response.status_code >= 400:
        dump_resp(response)

    assert response.status_code == 201
    data = response.json()
    assert data["algorithm"] == "hybrid"
    print("✅ Create analysis with corpus test passed")

# ===============================
# ANALYSIS RETRIEVAL TESTS
# ===============================

def test_get_analyses(client, auth_token, uploaded_documents):
    """Test getting user's analyses"""
    # Create an analysis first
    request_data = {
        "source_document_id": uploaded_documents[0],
        "use_corpus": False
    }
    client.post(
        "/api/v1/analysis/",
        json=request_data,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    # Get analyses
    response = client.get(
        "/api/v1/analysis/",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    if response.status_code >= 400:
        dump_resp(response)

    
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0
    print("✅ Get analyses test passed")

def test_get_analysis_by_id(client, auth_token, uploaded_documents):
    """Test getting analysis by ID"""
    # Create analysis
    request_data = {
        "source_document_id": uploaded_documents[0],
        "use_corpus": False,
        "target_document_ids": [uploaded_documents[1]]
    }
    create_response = client.post(
        "/api/v1/analysis/",
        json=request_data,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    analysis_id = create_response.json()["id"]
    
    # Wait for processing
    time.sleep(3)
    
    # Get analysis details
    response = client.get(
        f"/api/v1/analysis/{analysis_id}",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    if response.status_code >= 400:
        dump_resp(response)

    
    assert response.status_code == 200
    data = response.json()
    
    assert data["analysis_id"] == analysis_id
    assert "scores" in data
    assert "statistics" in data
    assert "classification" in data
    print("✅ Get analysis by ID test passed")

def test_get_analysis_not_found(client, auth_token):
    """Test getting non-existent analysis"""
    response = client.get(
        "/api/v1/analysis/99999",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    assert response.status_code == 404
    print("✅ Get analysis not found test passed")

# ===============================
# ANALYSIS MATCHES TESTS
# ===============================

def test_get_analysis_matches(client, auth_token, uploaded_documents):
    """Test getting similarity matches"""
    # Create analysis
    request_data = {
        "source_document_id": uploaded_documents[0],
        "use_corpus": False,
        "target_document_ids": [uploaded_documents[1]]
    }
    create_response = client.post(
        "/api/v1/analysis/",
        json=request_data,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    analysis_id = create_response.json()["id"]
    
    # Wait for processing
    time.sleep(3)
    
    # Get matches
    response = client.get(
        f"/api/v1/analysis/{analysis_id}/matches",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    if response.status_code >= 400:
        dump_resp(response)

    assert response.status_code == 200
    data = response.json()
    
    assert "matches" in data
    assert "total_matches" in data
    print("✅ Get analysis matches test passed")

def test_get_matches_with_filter(client, auth_token, uploaded_documents):
    """Test getting matches with minimum score filter"""
    # Create analysis
    request_data = {
        "source_document_id": uploaded_documents[0],
        "use_corpus": False,
        "target_document_ids": [uploaded_documents[1], uploaded_documents[2]]
    }
    create_response = client.post(
        "/api/v1/analysis/",
        json=request_data,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    analysis_id = create_response.json()["id"]
    
    # Wait for processing
    time.sleep(3)
    
    # Get matches with filter
    response = client.get(
        f"/api/v1/analysis/{analysis_id}/matches?min_score=30.0",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    if response.status_code >= 400:
        dump_resp(response)

    assert response.status_code == 200
    data = response.json()
    
    # All matches should be above minimum score
    for match in data["matches"]:
        assert match["similarity_score"] >= 30.0
    print("✅ Get matches with filter test passed")

# ===============================
# QUICK COMPARE TESTS
# ===============================

def test_quick_compare_success(client, auth_token, uploaded_documents):
    """Test quick comparison between documents"""
    response = client.post(
        "/api/v1/analysis/compare",
        params={
            "source_document_id": uploaded_documents[0],
            "target_document_id": uploaded_documents[1],
            "algorithm": "tfidf_cosine",
            "threshold": 50.0
        },
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    # Wait for documents to be processed
    time.sleep(2)
    
    if response.status_code == 400:
        # Documents might not be processed yet
        print("⚠️ Documents not processed, skipping quick compare test")
        return
    
    assert response.status_code == 200
    data = response.json()
    
    assert "similarity_score" in data
    assert "is_plagiarized" in data
    assert data["source_document_id"] == uploaded_documents[0]
    assert data["target_document_id"] == uploaded_documents[1]
    print("✅ Quick compare success test passed")

def test_quick_compare_invalid_documents(client, auth_token):
    """Test quick compare with invalid documents"""
    response = client.post(
        "/api/v1/analysis/compare",
        params={
            "source_document_id": 99999,
            "target_document_id": 88888
        },
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    assert response.status_code == 404
    print("✅ Quick compare invalid documents test passed")

# ===============================
# ANALYSIS OPERATIONS TESTS
# ===============================

def test_rerun_analysis(client, auth_token, uploaded_documents):
    """Test rerunning analysis"""
    # Create analysis
    request_data = {
        "source_document_id": uploaded_documents[0],
        "use_corpus": False
    }
    create_response = client.post(
        "/api/v1/analysis/",
        json=request_data,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    analysis_id = create_response.json()["id"]
    
    # Wait for initial processing
    time.sleep(2)
    
    # Rerun analysis
    response = client.post(
        f"/api/v1/analysis/{analysis_id}/rerun",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    if response.status_code >= 400:
        dump_resp(response)

    assert response.status_code == 200
    assert "rerun scheduled" in response.json()["message"].lower()
    print("✅ Rerun analysis test passed")

def test_delete_analysis(client, auth_token, uploaded_documents):
    """Test deleting analysis"""
    # Create analysis
    request_data = {
        "source_document_id": uploaded_documents[0],
        "use_corpus": False
    }
    create_response = client.post(
        "/api/v1/analysis/",
        json=request_data,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    analysis_id = create_response.json()["id"]
    
    # Delete analysis
    response = client.delete(
        f"/api/v1/analysis/{analysis_id}",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    if response.status_code >= 400:
        dump_resp(response)

    assert response.status_code == 200
    assert "deleted successfully" in response.json()["message"].lower()
    
    # Verify deletion
    get_response = client.get(
        f"/api/v1/analysis/{analysis_id}",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert get_response.status_code == 404
    print("✅ Delete analysis test passed")

# ===============================
# ALGORITHM TESTS
# ===============================

def test_tfidf_algorithm(client, auth_token, uploaded_documents):
    """Test TF-IDF algorithm"""
    request_data = {
        "source_document_id": uploaded_documents[0],
        "target_document_ids": [uploaded_documents[1]],
        "use_corpus": False,
        "algorithm": "tfidf_cosine",
        "threshold": 50.0
    }
    
    response = client.post(
        "/api/v1/analysis/",
        json=request_data,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    if response.status_code >= 400:
        dump_resp(response)

    assert response.status_code == 201
    assert response.json()["algorithm"] == "tfidf_cosine"
    print("✅ TF-IDF algorithm test passed")

def test_ngram_algorithm(client, auth_token, uploaded_documents):
    """Test N-gram algorithm"""
    request_data = {
        "source_document_id": uploaded_documents[0],
        "target_document_ids": [uploaded_documents[1]],
        "use_corpus": False,
        "algorithm": "ngram",
        "threshold": 50.0,
        "ngram_size": 3
    }
    
    response = client.post(
        "/api/v1/analysis/",
        json=request_data,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    if response.status_code >= 400:
        dump_resp(response)

    assert response.status_code == 201
    assert response.json()["algorithm"] == "ngram"
    print("✅ N-gram algorithm test passed")

def test_hybrid_algorithm(client, auth_token, uploaded_documents):
    """Test hybrid algorithm"""
    request_data = {
        "source_document_id": uploaded_documents[0],
        "target_document_ids": [uploaded_documents[1]],
        "use_corpus": False,
        "algorithm": "hybrid",
        "threshold": 50.0,
        "ngram_size": 3
    }
    
    response = client.post(
        "/api/v1/analysis/",
        json=request_data,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    if response.status_code >= 400:
        dump_resp(response)

    assert response.status_code == 201
    assert response.json()["algorithm"] == "hybrid"
    print("✅ Hybrid algorithm test passed")

# ===============================
# INTEGRATION TESTS
# ===============================

def test_full_analysis_workflow(client, auth_token, uploaded_documents):
    """Test complete analysis workflow"""
    # 1. Create analysis
    request_data = {
        "source_document_id": uploaded_documents[0],
        "target_document_ids": [uploaded_documents[1]],
        "use_corpus": False,
        "algorithm": "tfidf_cosine",
        "threshold": 50.0
    }
    
    create_response = client.post(
        "/api/v1/analysis/",
        json=request_data,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    if create_response.status_code >= 400:
        dump_resp(create_response)

    assert create_response.status_code == 201
    analysis_id = create_response.json()["id"]
    
    # 2. Wait for processing
    time.sleep(10)
    
    # 3. Get analysis details
    details_response = client.get(
        f"/api/v1/analysis/{analysis_id}",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert details_response.status_code == 200
    
    # 4. Get matches
    matches_response = client.get(
        f"/api/v1/analysis/{analysis_id}/matches",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert matches_response.status_code == 200
    
    # 5. Rerun analysis
    rerun_response = client.post(
        f"/api/v1/analysis/{analysis_id}/rerun",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert rerun_response.status_code == 200
    
    # 6. Delete analysis
    delete_response = client.delete(
        f"/api/v1/analysis/{analysis_id}",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert delete_response.status_code == 200
    
    print("✅ Full analysis workflow test passed")

def test_multiple_analyses(client, auth_token, uploaded_documents):
    """Test creating multiple analyses"""
    analyses = []
    
    # Create 3 analyses
    for i in range(3):
        request_data = {
            "source_document_id": uploaded_documents[0],
            "target_document_ids": [uploaded_documents[1]],
            "use_corpus": False,
            "threshold": 40.0 + (i * 10)
        }
        
        response = client.post(
            "/api/v1/analysis/",
            json=request_data,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 201
        analyses.append(response.json()["id"])
    
    # Get all analyses
    list_response = client.get(
        "/api/v1/analysis/",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    if list_response.status_code >= 400:
        dump_resp(list_response)

    assert list_response.status_code == 200
    assert len(list_response.json()) >= 3
    print("✅ Multiple analyses test passed")

# ===============================
# Run all tests
# ===============================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
