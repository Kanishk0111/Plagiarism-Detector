import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from app.main import app
from app.database import get_db
from app.models.base import Base

# Test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_api.db"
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
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)

# ===============================
# HEALTH & ROOT TESTS
# ===============================

def test_health_check(client):
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    print("✅ Health check test passed")

def test_root(client):
    """Test root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    assert "message" in response.json()
    print("✅ Root endpoint test passed")

# ===============================
# AUTHENTICATION TESTS
# ===============================

def test_register_user(client):
    """Test user registration"""
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "Testpass123",
            "full_name": "Test User"
        }
    )
    print("DEBUG:", response.json())  # 👈 add this line

    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert "user" in data
    assert data["user"]["email"] == "test@example.com"
    print("✅ User registration test passed")

def test_register_duplicate_email(client):
    """Test registering with duplicate email"""
    # Register first user
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser1",
            "password": "Testpass123"
        }
    )
    
    # Try to register with same email
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser2",
            "password": "Testpass123"
        }
    )
    print("DEBUG:", response.json())

    assert response.status_code == 400
    print("✅ Duplicate email test passed")

def test_login(client):
    """Test user login"""
    # Register user first
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "Testpass123"
        }
    )
    
    # Login
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "testuser",
            "password": "Testpass123"
        }
    )
    assert response.status_code == 200
    assert "access_token" in response.json()
    print("✅ User login test passed")

# ===============================
# USER TESTS
# ===============================

def test_get_users(client):
    """Test getting all users"""
    # Create a user first
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "Testpass123"
        }
    )
    
    response = client.get("/api/v1/users/")
    assert response.status_code == 200
    assert len(response.json()) > 0
    print("✅ Get users test passed")

def test_get_user_by_id(client):
    """Test getting user by ID"""
    # Create user
    reg_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "Testpass123"
        }
    )
    user_id = reg_response.json()["user"]["id"]
    
    response = client.get(f"/api/v1/users/{user_id}")
    assert response.status_code == 200
    assert response.json()["id"] == user_id
    print("✅ Get user by ID test passed")

def test_update_user(client):
    """Test updating user"""
    # Create user
    reg_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "Testpass123"
        }
    )
    user_id = reg_response.json()["user"]["id"]
    
    # Update user
    response = client.put(
        f"/api/v1/users/{user_id}",
        json={
            "email": "newemail@example.com",
            "full_name": "Updated Name"
        }
    )
    assert response.status_code == 200
    print("✅ Update user test passed")

def test_delete_user(client):
    """Test deleting user"""
    # Create user
    reg_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "Testpass123"
        }
    )
    user_id = reg_response.json()["user"]["id"]
    
    # Delete user
    response = client.delete(f"/api/v1/users/{user_id}")
    assert response.status_code == 200
    print("✅ Delete user test passed")

# ===============================
# DOCUMENT TESTS
# ===============================

def test_get_documents(client):
    """Test getting documents"""
    response = client.get("/api/v1/documents/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    print("✅ Get documents test passed")

def test_upload_document(client):
    """Test document upload"""
    # Create test file
    file_content = b"This is a test document content"
    files = {"file": ("test.txt", file_content, "text/plain")}
    
    response = client.post(
        "/api/v1/documents/upload",
        files=files,
        data={"title": "Test Document", "user_id": 1}
    )
    assert response.status_code == 201
    assert "document" in response.json()
    print("✅ Document upload test passed")

def test_upload_invalid_file_type(client):
    """Test uploading invalid file type"""
    file_content = b"Test content"
    files = {"file": ("test.exe", file_content, "application/exe")}
    
    response = client.post(
        "/api/v1/documents/upload",
        files=files
    )
    assert response.status_code == 400
    print("✅ Invalid file type test passed")

def test_get_document_by_id(client):
    """Test getting document by ID"""
    # Upload a document first
    file_content = b"Test content"
    files = {"file": ("test.txt", file_content, "text/plain")}
    upload_response = client.post(
        "/api/v1/documents/upload",
        files=files
    )
    document_id = upload_response.json()["document"]["id"]
    
    # Get document
    response = client.get(f"/api/v1/documents/{document_id}")
    assert response.status_code == 200
    assert response.json()["id"] == document_id
    print("✅ Get document by ID test passed")

# ===============================
# ANALYSIS TESTS
# ===============================

def test_create_analysis(client):
    """Test creating analysis"""
    # Upload document first
    file_content = b"Test content"
    files = {"file": ("test.txt", file_content, "text/plain")}
    upload_response = client.post(
        "/api/v1/documents/upload",
        files=files
    )
    document_id = upload_response.json()["document"]["id"]
    
    # Create analysis
    response = client.post(
        "/api/v1/analysis/",
        json={
            "source_document_id": document_id,
            "analysis_type": "document_to_corpus",
            "threshold": 50.0
        }
    )
    assert response.status_code == 201
    assert "analysis" in response.json()
    print("✅ Create analysis test passed")

def test_get_analyses(client):
    """Test getting analyses"""
    response = client.get("/api/v1/analysis/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    print("✅ Get analyses test passed")

def test_get_analysis_by_id(client):
    """Test getting analysis by ID"""
    # Create analysis first
    file_content = b"Test content"
    files = {"file": ("test.txt", file_content, "text/plain")}
    upload_response = client.post("/api/v1/documents/upload", files=files)
    document_id = upload_response.json()["document"]["id"]
    
    analysis_response = client.post(
        "/api/v1/analysis/",
        json={"source_document_id": document_id}
    )
    analysis_id = analysis_response.json()["analysis"]["id"]
    
    # Get analysis
    response = client.get(f"/api/v1/analysis/{analysis_id}")
    assert response.status_code == 200
    assert response.json()["id"] == analysis_id
    print("✅ Get analysis by ID test passed")

# ===============================
# CORPUS TESTS
# ===============================

def test_add_corpus_document(client):
    """Test adding corpus document"""
    response = client.post(
        "/api/v1/corpus/",
        json={
            "title": "Sample Corpus Document",
            "content": "This is a sample corpus document for testing.",
            "author": "Test Author",
            "category": "academic"
        }
    )
    assert response.status_code == 201
    assert "document" in response.json()
    print("✅ Add corpus document test passed")

def test_get_corpus_documents(client):
    """Test getting corpus documents"""
    # Add corpus document first
    client.post(
        "/api/v1/corpus/",
        json={
            "title": "Test Corpus",
            "content": "Test content"
        }
    )
    
    response = client.get("/api/v1/corpus/")
    assert response.status_code == 200
    assert len(response.json()) > 0
    print("✅ Get corpus documents test passed")

# ===============================
# REPORT TESTS
# ===============================

def test_get_analysis_summary(client):
    """Test getting analysis summary"""
    # Create analysis
    file_content = b"Test content"
    files = {"file": ("test.txt", file_content, "text/plain")}
    upload_response = client.post("/api/v1/documents/upload", files=files)
    document_id = upload_response.json()["document"]["id"]
    
    analysis_response = client.post(
        "/api/v1/analysis/",
        json={"source_document_id": document_id}
    )
    analysis_id = analysis_response.json()["analysis"]["id"]
    
    # Get summary
    response = client.get(f"/api/v1/reports/{analysis_id}/summary")
    assert response.status_code == 200
    assert "analysis_id" in response.json()
    print("✅ Get analysis summary test passed")

def test_get_detailed_report(client):
    """Test getting detailed report"""
    # Create analysis
    file_content = b"Test content"
    files = {"file": ("test.txt", file_content, "text/plain")}
    upload_response = client.post("/api/v1/documents/upload", files=files)
    document_id = upload_response.json()["document"]["id"]
    
    analysis_response = client.post(
        "/api/v1/analysis/",
        json={"source_document_id": document_id}
    )
    analysis_id = analysis_response.json()["analysis"]["id"]
    
    # Get detailed report
    response = client.get(f"/api/v1/reports/{analysis_id}/detailed")
    assert response.status_code == 200
    assert "scores" in response.json()
    assert "statistics" in response.json()
    print("✅ Get detailed report test passed")