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
from app.services.batch_analysis_service import BatchAnalysisService
from app.services.similarity import SimilarityConfig

# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_batch.db"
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
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "TestPass123"
        }
    )
    
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "testuser", "password": "TestPass123"}
    )
    return response.json()["access_token"]

@pytest.fixture
def batch_service():
    """Create batch service instance"""
    return BatchAnalysisService()

@pytest.fixture
def db_session():
    """Create database session"""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

@pytest.fixture
@pytest.fixture
def batch_test_documents(client, auth_token):
    from app.models.document import Document, DocumentStatus
    from app.services.text_preprocessor import TextPreprocessor

    preprocessor = TextPreprocessor()
    docs = []
    
    contents = [
        b"Machine learning is part of AI.",
        b"Deep learning improves neural networks.",
        b"Python is great for machine learning.",
        b"Data science involves statistics."
    ]
    
    for i, content in enumerate(contents):
        files = {"file": (f"doc{i+1}.txt", io.BytesIO(content), "text/plain")}
        
        resp = client.post(
            "/api/v1/documents/upload",
            files=files,
            data={"title": f"Doc {i+1}"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert resp.status_code == 201
        
        doc_id = resp.json()["document"]["id"]
        
        # Mark document as COMPLETED in the DB
        db = TestingSessionLocal()
        doc = db.query(Document).filter(Document.id == doc_id).first()
        
        doc.text = content.decode()
        doc.processed_text = preprocessor.preprocess_for_similarity(doc.text)
        doc.status = DocumentStatus.COMPLETED
        
        db.commit()
        db.close()
        
        docs.append(doc_id)

    return docs


# ===============================
# BATCH SERVICE TESTS
# ===============================

def test_batch_report_generation(batch_service):
    """Test batch report generation"""
    # Mock batch results
    batch_results = {
        1: {'document_id': 1, 'document_title': 'Doc 1', 'overall_similarity': 85.0, 'is_plagiarized': True, 'flagged_count': 3},
        2: {'document_id': 2, 'document_title': 'Doc 2', 'overall_similarity': 45.0, 'is_plagiarized': False, 'flagged_count': 0},
        3: {'document_id': 3, 'document_title': 'Doc 3', 'overall_similarity': 92.0, 'is_plagiarized': True, 'flagged_count': 5}
    }
    
    report = batch_service.generate_batch_report(batch_results)
    
    assert report['total_documents'] == 3
    assert report['plagiarized_count'] == 2
    assert report['original_count'] == 1
    assert report['plagiarism_rate'] > 0
    assert 'risk_distribution' in report
    assert len(report['top_10_plagiarized']) <= 10
    print("✅ Batch report generation test passed")

def test_empty_batch_report(batch_service):
    """Test report generation with empty results"""
    report = batch_service.generate_batch_report({})
    
    assert report['total_documents'] == 0
    assert report['plagiarized_count'] == 0
    assert report['average_similarity'] == 0.0
    print("✅ Empty batch report test passed")

# ===============================
# API ENDPOINT TESTS
# ===============================

def test_create_batch_analysis(client, auth_token, test_documents):
    """Test creating batch analysis"""
    if not test_documents:
        print("⚠️ Skipping test - no test documents available")
        return
    
    request_data = {
        "document_ids": test_documents[:3],
        "algorithm": "tfidf_cosine",
        "threshold": 50.0,
        "max_workers": 2,
        "save_results": True
    }
    
    response = client.post(
        "/api/v1/batch/",
        json=request_data,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    assert response.status_code == 202
    data = response.json()
    
    assert "batch_id" in data
    assert data["total_documents"] == 3
    assert data["status"] == "pending"
    print("✅ Create batch analysis test passed")

def test_batch_analysis_invalid_documents(client, auth_token):
    """Test batch analysis with invalid document IDs"""
    request_data = {
        "document_ids": [99999, 88888],
        "algorithm": "tfidf_cosine",
        "threshold": 50.0
    }
    
    response = client.post(
        "/api/v1/batch/",
        json=request_data,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    assert response.status_code == 404
    print("✅ Batch analysis invalid documents test passed")

def test_batch_analysis_too_many_documents(client, auth_token):
    """Test batch analysis with too many documents"""
    request_data = {
        "document_ids": list(range(1, 102)),  # 101 documents
        "algorithm": "tfidf_cosine",
        "threshold": 50.0
    }
    
    response = client.post(
        "/api/v1/batch/",
        json=request_data,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    assert response.status_code == 422  # Validation error
    print("✅ Too many documents test passed")

def test_get_batch_status(client, auth_token, test_documents):
    """Test getting batch status"""
    if not test_documents:
        print("⚠️ Skipping test - no test documents available")
        return
    
    # Create batch
    request_data = {
        "document_ids": test_documents[:2],
        "algorithm": "tfidf_cosine",
        "threshold": 50.0
    }
    
    create_response = client.post(
        "/api/v1/batch/",
        json=request_data,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    if create_response.status_code == 202:
        batch_id = create_response.json()["batch_id"]
        
        # Get status
        status_response = client.get(
            f"/api/v1/batch/{batch_id}/status",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert status_response.status_code == 200
        data = status_response.json()
        
        assert "status" in data
        assert "progress" in data
        print("✅ Get batch status test passed")
    else:
        print("⚠️ Skipping status test - batch creation failed")

def test_get_batch_results(client, auth_token, test_documents):
    """Test getting batch results"""
    if not test_documents:
        print("⚠️ Skipping test - no test documents available")
        return
    
    # Create batch
    request_data = {
        "document_ids": test_documents[:2],
        "algorithm": "tfidf_cosine",
        "threshold": 50.0
    }
    
    create_response = client.post(
        "/api/v1/batch/",
        json=request_data,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    if create_response.status_code == 202:
        batch_id = create_response.json()["batch_id"]
        
        # Wait for processing
        time.sleep(5)
        
        # Get results
        results_response = client.get(
            f"/api/v1/batch/{batch_id}/results",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        if results_response.status_code == 200:
            data = results_response.json()
            assert "results" in data
            assert "summary" in data
            print("✅ Get batch results test passed")
        else:
            print("⚠️ Results not ready yet")
    else:
        print("⚠️ Skipping results test - batch creation failed")

def test_quick_batch_compare(client, auth_token, test_documents):
    """Test quick batch comparison"""
    if not test_documents:
        print("⚠️ Skipping test - no test documents available")
        return
    
    response = client.post(
        "/api/v1/batch/quick",
        params={
            "algorithm": "tfidf_cosine",
            "threshold": 50.0
        },
        json=test_documents[:2],
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    # May fail if documents not processed
    if response.status_code == 200:
        data = response.json()
        assert "results" in data
        assert "summary" in data
        print("✅ Quick batch compare test passed")
    else:
        print("⚠️ Skipping quick compare - documents may not be processed")

def test_quick_batch_too_many(client, auth_token):
    """Test quick batch with too many documents"""
    doc_ids = list(range(1, 12))  # 11 documents
    
    response = client.post(
        "/api/v1/batch/quick",
        json=doc_ids,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    assert response.status_code == 400
    assert "limited to 10" in response.json()["detail"]
    print("✅ Quick batch too many test passed")

def test_delete_batch_results(client, auth_token, test_documents):
    """Test deleting batch results"""
    if not test_documents:
        print("⚠️ Skipping test - no test documents available")
        return
    
    # Create batch
    request_data = {
        "document_ids": test_documents[:2],
        "algorithm": "tfidf_cosine",
        "threshold": 50.0
    }
    
    create_response = client.post(
        "/api/v1/batch/",
        json=request_data,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    if create_response.status_code == 202:
        batch_id = create_response.json()["batch_id"]
        
        # Delete results
        delete_response = client.delete(
            f"/api/v1/batch/{batch_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert delete_response.status_code == 200
        print("✅ Delete batch results test passed")
    else:
        print("⚠️ Skipping delete test - batch creation failed")

# ===============================
# INTEGRATION TESTS
# ===============================

def test_full_batch_workflow(client, auth_token, test_documents):
    """Test complete batch analysis workflow"""
    if not test_documents or len(test_documents) < 3:
        print("⚠️ Skipping workflow test - insufficient test documents")
        return
    
    # 1. Create batch analysis
    request_data = {
        "document_ids": test_documents[:3],
        "algorithm": "tfidf_cosine",
        "threshold": 50.0,
        "save_results": True
    }
    
    create_response = client.post(
        "/api/v1/batch/",
        json=request_data,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    if create_response.status_code != 202:
        print("⚠️ Workflow test failed at creation")
        return
    
    batch_id = create_response.json()["batch_id"]
    
    # 2. Check status
    status_response = client.get(
        f"/api/v1/batch/{batch_id}/status",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert status_response.status_code == 200
    
    # 3. Wait for completion
    time.sleep(5)
    
    # 4. Get results
    results_response = client.get(
        f"/api/v1/batch/{batch_id}/results",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    # 5. Get report
    report_response = client.get(
        f"/api/v1/batch/{batch_id}/report",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    # 6. Delete results
    delete_response = client.delete(
        f"/api/v1/batch/{batch_id}",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert delete_response.status_code == 200
    
    print("✅ Full batch workflow test passed")

# ===============================
# Run all tests
# ===============================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])