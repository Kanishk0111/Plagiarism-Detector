import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from app.main import app
from app.database import get_db
from app.models.base import Base
from app.core.security import get_password_hash

# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_auth.db"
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
def test_user_data():
    """Test user data"""
    return {
        "email": "test@example.com",
        "username": "testuser",
        "password": "TestPass123",
        "full_name": "Test User"
    }

# ===============================
# REGISTRATION TESTS
# ===============================

def test_register_success(client, test_user_data):
    """Test successful user registration"""
    response = client.post("/api/v1/auth/register", json=test_user_data)
    
    assert response.status_code == 201
    data = response.json()
    
    # Check tokens
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"
    assert data["expires_in"] > 0
    
    # Check user data
    assert "user" in data
    assert data["user"]["email"] == test_user_data["email"]
    assert data["user"]["username"] == test_user_data["username"]
    assert data["user"]["full_name"] == test_user_data["full_name"]
    assert data["user"]["is_active"] == True
    assert "hashed_password" not in data["user"]  # Password should not be exposed
    
    print("✅ User registration test passed")

def test_register_duplicate_email(client, test_user_data):
    """Test registration with duplicate email"""
    # Register first user
    client.post("/api/v1/auth/register", json=test_user_data)
    
    # Try to register with same email but different username
    duplicate_data = test_user_data.copy()
    duplicate_data["username"] = "different_user"
    
    response = client.post("/api/v1/auth/register", json=duplicate_data)
    
    assert response.status_code == 400
    assert "Email already registered" in response.json()["detail"]
    print("✅ Duplicate email test passed")

def test_register_duplicate_username(client, test_user_data):
    """Test registration with duplicate username"""
    # Register first user
    client.post("/api/v1/auth/register", json=test_user_data)
    
    # Try to register with same username but different email
    duplicate_data = test_user_data.copy()
    duplicate_data["email"] = "different@example.com"
    
    response = client.post("/api/v1/auth/register", json=duplicate_data)
    
    assert response.status_code == 400
    assert "Username already taken" in response.json()["detail"]
    print("✅ Duplicate username test passed")

def test_register_weak_password(client, test_user_data):
    """Test registration with weak password"""
    weak_data = test_user_data.copy()
    weak_data["password"] = "weak"  # Too short
    
    response = client.post("/api/v1/auth/register", json=weak_data)
    
    assert response.status_code == 422  # Validation error
    print("✅ Weak password test passed")

def test_register_invalid_email(client, test_user_data):
    """Test registration with invalid email"""
    invalid_data = test_user_data.copy()
    invalid_data["email"] = "not-an-email"
    
    response = client.post("/api/v1/auth/register", json=invalid_data)
    
    assert response.status_code == 422  # Validation error
    print("✅ Invalid email test passed")

def test_register_invalid_username(client, test_user_data):
    """Test registration with invalid username (special characters)"""
    invalid_data = test_user_data.copy()
    invalid_data["username"] = "test@user!"  # Special chars not allowed
    
    response = client.post("/api/v1/auth/register", json=invalid_data)
    
    assert response.status_code == 422  # Validation error
    print("✅ Invalid username test passed")

# ===============================
# LOGIN TESTS
# ===============================

def test_login_success(client, test_user_data):
    """Test successful login"""
    # Register user first
    client.post("/api/v1/auth/register", json=test_user_data)
    
    # Login
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # Check tokens
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"
    
    # Check user data
    assert data["user"]["username"] == test_user_data["username"]
    print("✅ Login success test passed")

def test_login_wrong_password(client, test_user_data):
    """Test login with wrong password"""
    # Register user first
    client.post("/api/v1/auth/register", json=test_user_data)
    
    # Try to login with wrong password
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": test_user_data["username"],
            "password": "WrongPassword123"
        }
    )
    
    assert response.status_code == 401
    assert "Incorrect username or password" in response.json()["detail"]
    print("✅ Wrong password test passed")

def test_login_nonexistent_user(client):
    """Test login with non-existent user"""
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "nonexistent",
            "password": "SomePass123"
        }
    )
    
    assert response.status_code == 401
    assert "Incorrect username or password" in response.json()["detail"]
    print("✅ Non-existent user test passed")

# ===============================
# TOKEN TESTS
# ===============================

def test_get_current_user(client, test_user_data):
    """Test getting current user with valid token"""
    # Register and get token
    reg_response = client.post("/api/v1/auth/register", json=test_user_data)
    token = reg_response.json()["access_token"]
    
    # Get current user
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == test_user_data["username"]
    assert data["email"] == test_user_data["email"]
    print("✅ Get current user test passed")

def test_get_current_user_invalid_token(client):
    """Test getting current user with invalid token"""
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid_token_here"}
    )
    
    assert response.status_code == 401
    print("✅ Invalid token test passed")

def test_get_current_user_no_token(client):
    """Test accessing protected route without token"""
    response = client.get("/api/v1/auth/me")
    
    assert response.status_code == 401
    print("✅ No token test passed")

def test_refresh_token(client, test_user_data):
    """Test refreshing access token"""
    # Register and get tokens
    reg_response = client.post("/api/v1/auth/register", json=test_user_data)
    refresh_token = reg_response.json()["refresh_token"]
    
    # Refresh token
    response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    print("✅ Refresh token test passed")

def test_refresh_token_invalid(client):
    """Test refresh with invalid token"""
    response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "invalid_refresh_token"}
    )
    
    assert response.status_code == 401
    print("✅ Invalid refresh token test passed")

# ===============================
# PASSWORD CHANGE TESTS
# ===============================

def test_change_password_success(client, test_user_data):
    """Test successful password change"""
    # Register and get token
    reg_response = client.post("/api/v1/auth/register", json=test_user_data)
    token = reg_response.json()["access_token"]
    
    # Change password
    response = client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {token}"},
        data={
            "old_password": test_user_data["password"],
            "new_password": "NewSecurePass456"
        }
    )
    
    assert response.status_code == 200
    assert "Password changed successfully" in response.json()["message"]
    
    # Verify can login with new password
    login_response = client.post(
        "/api/v1/auth/login",
        data={
            "username": test_user_data["username"],
            "password": "NewSecurePass456"
        }
    )
    assert login_response.status_code == 200
    print("✅ Password change test passed")

def test_change_password_wrong_old_password(client, test_user_data):
    """Test password change with wrong old password"""
    # Register and get token
    reg_response = client.post("/api/v1/auth/register", json=test_user_data)
    token = reg_response.json()["access_token"]
    
    # Try to change password with wrong old password
    response = client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {token}"},
        data={
            "old_password": "WrongOldPass123",
            "new_password": "NewSecurePass456"
        }
    )
    
    assert response.status_code == 400
    assert "Incorrect current password" in response.json()["detail"]
    print("✅ Wrong old password test passed")

# ===============================
# LOGOUT TESTS
# ===============================

def test_logout(client, test_user_data):
    """Test logout"""
    # Register and get token
    reg_response = client.post("/api/v1/auth/register", json=test_user_data)
    token = reg_response.json()["access_token"]
    
    # Logout
    response = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 200
    assert "Successfully logged out" in response.json()["message"]
    print("✅ Logout test passed")

# ===============================
# INTEGRATION TESTS
# ===============================

def test_full_authentication_flow(client, test_user_data):
    """Test complete authentication flow"""
    # 1. Register
    reg_response = client.post("/api/v1/auth/register", json=test_user_data)
    assert reg_response.status_code == 201
    access_token = reg_response.json()["access_token"]
    refresh_token = reg_response.json()["refresh_token"]
    
    # 2. Access protected route
    me_response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"}
    )
    assert me_response.status_code == 200
    
    # 3. Logout
    logout_response = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {access_token}"}
    )
    assert logout_response.status_code == 200
    
    # 4. Login again
    login_response = client.post(
        "/api/v1/auth/login",
        data={
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        }
    )
    assert login_response.status_code == 200
    new_access_token = login_response.json()["access_token"]
    
    # 5. Access with new token
    me_response2 = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {new_access_token}"}
    )
    assert me_response2.status_code == 200
    
    # 6. Refresh token
    refresh_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token}
    )
    assert refresh_response.status_code == 200
    
    print("✅ Full authentication flow test passed")

# ===============================
# Run all tests
# ===============================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])