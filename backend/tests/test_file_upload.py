import pytest
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
import tempfile
import io
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import get_db
from app.models.base import Base
from app.services.file_handler import FileHandler, FileValidationError

# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_upload.db"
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
def temp_upload_dir():
    """Create temporary upload directory"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir

@pytest.fixture
def file_handler(temp_upload_dir):
    """Create file handler with temp directory"""
    return FileHandler(upload_dir=temp_upload_dir, max_file_size=5*1024*1024)

@pytest.fixture
def auth_token(client):
    """Get authentication token"""
    # Register user
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "username": "testuser",
            "password": "TestPass123",
            "full_name": "Test User"
        }
    )
    
    # Login
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "testuser", "password": "TestPass123"}
    )
    return response.json()["access_token"]

# ===============================
# FILE HANDLER TESTS
# ===============================

def test_file_handler_initialization(temp_upload_dir):
    """Test file handler initialization"""
    handler = FileHandler(upload_dir=temp_upload_dir)
    
    assert handler.upload_dir == temp_upload_dir
    assert os.path.exists(temp_upload_dir)
    print("✅ File handler initialization test passed")

def test_validate_file_valid(file_handler):
    """Test file validation with valid file"""
    is_valid, error = file_handler.validate_file(
        filename="test.txt",
        file_size=1024,
        file_content=b"Test content"
    )
    
    assert is_valid
    assert error is None
    print("✅ Valid file validation test passed")

def test_validate_file_no_extension(file_handler):
    """Test validation with no extension"""
    is_valid, error = file_handler.validate_file(
        filename="testfile",
        file_size=1024
    )
    
    assert not is_valid
    assert "extension" in error.lower()
    print("✅ No extension validation test passed")

def test_validate_file_invalid_extension(file_handler):
    """Test validation with invalid extension"""
    is_valid, error = file_handler.validate_file(
        filename="test.xyz",
        file_size=1024
    )
    
    assert not is_valid
    assert "not allowed" in error.lower()
    print("✅ Invalid extension validation test passed")

def test_validate_file_empty(file_handler):
    """Test validation with empty file"""
    is_valid, error = file_handler.validate_file(
        filename="test.txt",
        file_size=0
    )
    
    assert not is_valid
    assert "empty" in error.lower()
    print("✅ Empty file validation test passed")

def test_validate_file_too_large(file_handler):
    """Test validation with file too large"""
    is_valid, error = file_handler.validate_file(
        filename="test.txt",
        file_size=10 * 1024 * 1024  # 10 MB
    )
    
    assert not is_valid
    assert "exceeds" in error.lower()
    print("✅ File too large validation test passed")

def test_generate_secure_filename(file_handler):
    """Test secure filename generation"""
    filename = file_handler.generate_secure_filename("test document.txt")
    
    assert filename.endswith(".txt")
    assert " " not in filename
    assert len(filename) > 10
    print("✅ Secure filename generation test passed")

def test_calculate_file_hash(file_handler, temp_upload_dir):
    """Test file hash calculation"""
    # Create test file
    test_file = os.path.join(temp_upload_dir, "test.txt")
    with open(test_file, "w") as f:
        f.write("Test content for hashing")
    
    file_hash = file_handler.calculate_file_hash(test_file)
    
    assert len(file_hash) == 64  # SHA-256 produces 64 hex characters
    assert file_hash.isalnum()
    print("✅ File hash calculation test passed")

def test_save_upload_success(file_handler):
    """Test successful file upload"""
    # Create file-like object
    content = b"Test file content for upload"
    file_obj = io.BytesIO(content)
    
    file_path, secure_filename, file_hash, file_size = file_handler.save_upload(
        file_obj,
        "test.txt"
    )
    
    assert os.path.exists(file_path)
    assert file_size == len(content)
    assert len(file_hash) == 64
    assert secure_filename.endswith(".txt")
    
    # Verify content
    with open(file_path, "rb") as f:
        assert f.read() == content
    
    print("✅ Save upload success test passed")

def test_save_upload_invalid_type(file_handler):
    """Test upload with invalid file type"""
    file_obj = io.BytesIO(b"Content")
    
    with pytest.raises(FileValidationError) as exc_info:
        file_handler.save_upload(file_obj, "test.exe")
    
    assert "not allowed" in str(exc_info.value).lower()
    print("✅ Save upload invalid type test passed")

def test_delete_file(file_handler, temp_upload_dir):
    """Test file deletion"""
    # Create test file
    test_file = os.path.join(temp_upload_dir, "test.txt")
    with open(test_file, "w") as f:
        f.write("Test content")
    
    assert os.path.exists(test_file)
    
    # Delete file
    result = file_handler.delete_file(test_file)
    
    assert result
    assert not os.path.exists(test_file)
    print("✅ File deletion test passed")

def test_get_file_info(file_handler, temp_upload_dir):
    """Test getting file information"""
    # Create test file
    test_file = os.path.join(temp_upload_dir, "test.txt")
    with open(test_file, "w") as f:
        f.write("Test content")
    
    info = file_handler.get_file_info(test_file)
    
    assert info is not None
    assert info['exists']
    assert info['size'] > 0
    assert 'created' in info
    assert 'modified' in info
    print("✅ Get file info test passed")

# ===============================
# API ENDPOINT TESTS
# ===============================

def test_upload_endpoint_success(client, auth_token):
    """Test successful document upload via API"""
    # Create test file
    content = b"This is a test document for upload testing"
    files = {"file": ("test.txt", io.BytesIO(content), "text/plain")}
    
    response = client.post(
        "/api/v1/documents/upload",
        files=files,
        data={"title": "Test Document", "description": "Test description"},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    assert response.status_code == 201
    data = response.json()
    
    assert "document" in data
    assert data["document"]["filename"] == "test.txt"
    assert data["document"]["status"] == "uploaded"
    assert data["document"]["title"] == "Test Document"
    print("✅ Upload endpoint success test passed")

def test_upload_endpoint_no_auth(client):
    """Test upload without authentication"""
    files = {"file": ("test.txt", io.BytesIO(b"Content"), "text/plain")}
    
    response = client.post("/api/v1/documents/upload", files=files)
    
    assert response.status_code == 401
    print("✅ Upload no auth test passed")

def test_upload_endpoint_invalid_type(client, auth_token):
    """Test upload with invalid file type"""
    files = {"file": ("test.exe", io.BytesIO(b"Content"), "application/exe")}
    
    response = client.post(
        "/api/v1/documents/upload",
        files=files,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    assert response.status_code == 400
    assert "not allowed" in response.json()["detail"].lower()
    print("✅ Upload invalid type test passed")

def test_upload_endpoint_empty_file(client, auth_token):
    """Test upload with empty file"""
    files = {"file": ("test.txt", io.BytesIO(b""), "text/plain")}
    
    response = client.post(
        "/api/v1/documents/upload",
        files=files,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    assert response.status_code == 400
    print("✅ Upload empty file test passed")

def test_upload_multiple_documents(client, auth_token):
    """Test uploading multiple documents"""
    files = [
        ("files", ("test1.txt", io.BytesIO(b"Content 1"), "text/plain")),
        ("files", ("test2.txt", io.BytesIO(b"Content 2"), "text/plain")),
        ("files", ("test3.txt", io.BytesIO(b"Content 3"), "text/plain"))
    ]
    
    response = client.post(
        "/api/v1/documents/upload-multiple",
        files=files,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    assert response.status_code == 201
    data = response.json()
    
    assert data["successful"] == 3
    assert data["failed"] == 0
    assert len(data["uploaded"]) == 3
    print("✅ Upload multiple documents test passed")

def test_get_documents(client, auth_token):
    """Test getting user's documents"""
    # Upload a document first
    files = {"file": ("test.txt", io.BytesIO(b"Content"), "text/plain")}
    client.post(
        "/api/v1/documents/upload",
        files=files,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    # Get documents
    response = client.get(
        "/api/v1/documents/",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert "documents" in data
    assert len(data["documents"]) > 0
    print("✅ Get documents test passed")

def test_get_document_by_id(client, auth_token):
    """Test getting document by ID"""
    # Upload a document
    files = {"file": ("test.txt", io.BytesIO(b"Content"), "text/plain")}
    upload_response = client.post(
        "/api/v1/documents/upload",
        files=files,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    document_id = upload_response.json()["document"]["id"]
    
    # Get document by ID
    response = client.get(
        f"/api/v1/documents/{document_id}",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["id"] == document_id
    assert data["filename"] == "test.txt"
    print("✅ Get document by ID test passed")

def test_delete_document(client, auth_token):
    """Test soft deleting document"""
    # Upload a document
    files = {"file": ("test.txt", io.BytesIO(b"Content"), "text/plain")}
    upload_response = client.post(
        "/api/v1/documents/upload",
        files=files,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    document_id = upload_response.json()["document"]["id"]

    # Delete document
    response = client.delete(
        f"/api/v1/documents/{document_id}",
        headers={"Authorization": f"Bearer {auth_token}"}
    )

    assert response.status_code == 200
    assert "deleted successfully" in response.json()["message"]

    # Verify it's now inactive (soft-deleted)
    get_response = client.get(
        f"/api/v1/documents/{document_id}",
        headers={"Authorization": f"Bearer {auth_token}"}
    )

    assert get_response.status_code == 200
    print("DEBUG GET RESPONSE:", get_response.json())

    data = get_response.json()  # ✅ API returns document directly, not wrapped
    assert data["status"] == "deleted"  # ✅ match your actual field name
    print("✅ Soft delete document test passed")




def test_reprocess_document(client, auth_token):
    """Test reprocessing document"""
    # Upload a document
    files = {"file": ("test.txt", io.BytesIO(b"Content"), "text/plain")}
    upload_response = client.post(
        "/api/v1/documents/upload",
        files=files,
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    document_id = upload_response.json()["document"]["id"]
    
    # Reprocess document
    response = client.post(
        f"/api/v1/documents/{document_id}/reprocess",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    assert response.status_code == 200
    assert "reprocessing scheduled" in response.json()["message"].lower()
    print("✅ Reprocess document test passed")

# ===============================
# INTEGRATION TESTS
# ===============================

def test_full_upload_workflow(client, auth_token):
    """Test complete upload workflow"""
    # 1. Upload document
    content = b"This is a comprehensive test document for full workflow testing"
    files = {"file": ("workflow_test.txt", io.BytesIO(content), "text/plain")}
    
    upload_response = client.post(
        "/api/v1/documents/upload",
        files=files,
        data={"title": "Workflow Test", "description": "Integration test"},
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    
    assert upload_response.status_code == 201
    document_id = upload_response.json()["document"]["id"]
    
    # 2. Get document details
    details_response = client.get(
        f"/api/v1/documents/{document_id}",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert details_response.status_code == 200
    
    # 3. Get all documents (should include our document)
    list_response = client.get(
        "/api/v1/documents/",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert list_response.status_code == 200
    assert any(doc["id"] == document_id for doc in list_response.json()["documents"])
    
    # 4. Delete document
    delete_response = client.delete(
        f"/api/v1/documents/{document_id}",
        headers={"Authorization": f"Bearer {auth_token}"}
    )
    assert delete_response.status_code == 200
    
    print("✅ Full upload workflow test passed")

def test_concurrent_uploads(client, auth_token):
    """Test multiple concurrent uploads"""
    import concurrent.futures
    
    def upload_file(filename):
        files = {"file": (filename, io.BytesIO(b"Content"), "text/plain")}
        return client.post(
            "/api/v1/documents/upload",
            files=files,
            headers={"Authorization": f"Bearer {auth_token}"}
        )
    
    # Upload 5 files concurrently
    filenames = [f"concurrent_{i}.txt" for i in range(5)]
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(upload_file, name) for name in filenames]
        results = [future.result() for future in concurrent.futures.as_completed(futures)]
    
    # All should succeed
    assert all(r.status_code == 201 for r in results)
    print("✅ Concurrent uploads test passed")

# ===============================
# Run all tests
# ===============================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])