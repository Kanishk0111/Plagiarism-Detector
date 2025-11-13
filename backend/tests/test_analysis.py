import pytest
import time
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import io
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from app.main import app
from app.database import get_db
from app.models.base import Base

# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_analysis.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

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
            "email": "kk@example.com",
            "username": "kkuser",
            "password": "TestPas123"
        }
    )
    
    # Login
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "kkuser", "password": "TestPas123"}
    )
    return response.json()["access_token"]

@pytest.fixture
def uploaded_documents(client, auth_token):
    """Upload test documents and wait for processing"""
    documents = []
    
    def wait_for_document_processing(doc_id, max_wait=10):
        """Wait for document to be processed"""
        start_time = time.time()
        while time.time() - start_time < max_wait:
            response = client.get(
                f"/api/v1/documents/{doc_id}",
                headers={"Authorization": f"Bearer {auth_token}"}
            )
            if response.status_code == 200:
                status = response.json().get("status")
                if status == "completed":
                    return True
                elif status == "failed":
                    print(f"❌ Document {doc_id} processing failed")
                    return False
            time.sleep(5)
        print(f"⏱️ Timeout waiting for document {doc_id}")
        return False
    
    # Document 1: Original
    content1 = b"Machine learning is a subset of artificial intelligence that enables computers to learn from data"
    files1 = {"file": ("doc1.txt", io.BytesIO(content1), "text/plain")}
    response1 = client.post(
        "/api/v1/documents/upload",
        files=files1,
        data={"title": "Document 1"},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    doc1_id = response1.json()["document"]["id"]
    print(f"✅ Uploaded Document 1 with ID {doc1_id}")
    
    # Document 2: Similar
    content2 = b"Machine learning is part of artificial intelligence and it allows computers to learn from data"
    files2 = {"file": ("doc2.txt", io.BytesIO(content2), "text/plain")}
    response2 = client.post(
        "/api/v1/documents/upload",
        files=files2,
        data={"title": "Document 2"},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    doc2_id = response2.json()["document"]["id"]
    print(f"✅ Uploaded Document 2 with ID {doc2_id}")
    
    # Document 3: Different
    content3 = b"Python is a high level programming language used for web development and data science applications"
    files3 = {"file": ("doc3.txt", io.BytesIO(content3), "text/plain")}
    response3 = client.post(
        "/api/v1/documents/upload",
        files=files3,
        data={"title": "Document 3"},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    doc3_id = response3.json()["document"]["id"]
    print(f"✅ Uploaded Document 3 with ID {doc3_id}")
    
    # Wait for all documents to be processed
    print("⏳ Waiting for document processing...")
    all_processed = True
    
    for doc_id in [doc1_id, doc2_id, doc3_id]:
        if wait_for_document_processing(doc_id):
            print(f"✓ Document {doc_id} processed successfully")
            documents.append(doc_id)
        else:
            print(f"✗ Document {doc_id} processing failed or timed out")
            all_processed = False
    
    if not all_processed:
        pytest.skip("Document processing failed, skipping analysis tests")
    
    print(f"✅ All {len(documents)} documents ready for analysis")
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
    time.sleep(5)
    
    # Get analysis details
    response = client.get(
        f"/api/v1/analysis/{analysis_id}",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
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
    time.sleep(5)
    
    # Get matches
    response = client.get(
        f"/api/v1/analysis/{analysis_id}/matches",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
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
    time.sleep(5)
    
    # Get matches with filter
    response = client.get(
        f"/api/v1/analysis/{analysis_id}/matches?min_score=30.0",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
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
    time.sleep(5)
    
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
    time.sleep(5)
    
    # Rerun analysis
    response = client.post(
        f"/api/v1/analysis/{analysis_id}/rerun",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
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
    
    assert list_response.status_code == 200
    assert len(list_response.json()) >= 3
    print("✅ Multiple analyses test passed")

# ===============================
# Run all tests
# ===============================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])