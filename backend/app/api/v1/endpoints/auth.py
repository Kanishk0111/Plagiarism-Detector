from fastapi import APIRouter, Depends, HTTPException, status, Form
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
from typing import Optional
from pydantic import EmailStr
from app.database import get_db
from app.crud import user_crud
from app.core.config import settings
from app.core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    create_refresh_token,
    verify_token
)
from app.schemas.auth import (
    UserRegister,
    UserLogin,
    Token,
    LoginResponse,
    UserResponse,
    RefreshTokenRequest
)
from app.api.dependencies import get_current_user, get_current_active_user

router = APIRouter()

# ===============================
# REGISTRATION
# ===============================

@router.post("/register", response_model=LoginResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserRegister,
    db: Session = Depends(get_db)
):
    """
    Register a new user
    
    - **email**: Valid email address (required)
    - **username**: Alphanumeric username, 3-50 characters (required)
    - **password**: Strong password meeting requirements (required)
    - **full_name**: User's full name (optional)
    - **organization**: User's organization (optional)
    
    Returns user data and authentication tokens
    """
    # Check if email already exists
    if user_crud.get_by_email(db, user_data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered. Please use a different email or login."
        )
    
    # Check if username already exists
    if user_crud.get_by_username(db, user_data.username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken. Please choose a different username."
        )
    
    # Hash password
    hashed_password = get_password_hash(user_data.password)
    
    # Create user
    user = user_crud.create_user(
        db=db,
        email=user_data.email,
        username=user_data.username,
        hashed_password=hashed_password,
        full_name=user_data.full_name
    )
    
    # Update organization if provided
    if user_data.organization:
        user.organization = user_data.organization
        db.commit()
        db.refresh(user)
    
    # Create tokens
    access_token = create_access_token(
        subject=user.id,
        additional_claims={"username": user.username}
    )
    refresh_token = create_refresh_token(subject=user.id)
    
    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user)
    )

# ===============================
# LOGIN
# ===============================

@router.post("/login", response_model=LoginResponse)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """
    Login user with username and password
    
    Returns authentication tokens and user information
    """
    # Get user by username
    user = user_crud.get_by_username(db, form_data.username)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Verify password
    if not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user account. Please contact support."
        )
    
    # Create tokens
    access_token = create_access_token(
        subject=user.id,
        additional_claims={"username": user.username}
    )
    refresh_token = create_refresh_token(subject=user.id)
    
    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user)
    )

# ===============================
# TOKEN REFRESH
# ===============================

@router.post("/refresh", response_model=Token)
async def refresh_token(
    refresh_data: RefreshTokenRequest,
    db: Session = Depends(get_db)
):
    """
    Refresh access token using refresh token
    
    Returns new access token
    """
    # Verify refresh token
    user_id = verify_token(refresh_data.refresh_token, token_type="refresh")
    
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Get user
    user = user_crud.get(db, int(user_id))
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create new access token
    access_token = create_access_token(
        subject=user.id,
        additional_claims={"username": user.username}
    )
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )

# ===============================
# GET CURRENT USER
# ===============================

@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user = Depends(get_current_active_user)
):
    """
    Get current authenticated user information
    
    Requires valid access token
    """
    return UserResponse.model_validate(current_user)

# ===============================
# LOGOUT
# ===============================

@router.post("/logout")
async def logout(
    current_user = Depends(get_current_active_user)
):
    """
    Logout current user
    
    Note: JWT tokens are stateless, so actual logout should be handled
    client-side by removing the token. This endpoint is for logging purposes.
    """
    # In a production system with token blacklisting via Redis:
    # - Add token to blacklist
    # - Set expiration to match token expiration
    
    return {
        "message": "Successfully logged out",
        "user_id": current_user.id
    }

# ===============================
# PASSWORD CHANGE
# ===============================

@router.post("/change-password")
async def change_password(
    old_password: str = Form(...),
    new_password: str = Form(...),
    current_user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Change user password
    
    Requires current password for verification
    """
    # Verify old password
    if not verify_password(old_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect current password"
        )
    
    # Validate new password strength (same as registration)
    if len(new_password) < settings.MIN_PASSWORD_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Password must be at least {settings.MIN_PASSWORD_LENGTH} characters"
        )
    
    # Hash and update password
    current_user.hashed_password = get_password_hash(new_password)
    db.commit()
    
    return {"message": "Password changed successfully"}

# ===============================
# EMAIL VERIFICATION (Placeholder)
# ===============================

@router.post("/verify-email/{token}")
async def verify_email(
    token: str,
    db: Session = Depends(get_db)
):
    """
    Verify user email with verification token
    
    TODO: Implement email verification logic
    """
    # Verify token and get user_id
    user_id = verify_token(token, token_type="email_verification")
    
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification token"
        )
    
    # Get user and mark as verified
    user = user_crud.get(db, int(user_id))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    user.is_verified = True
    db.commit()
    
    return {"message": "Email verified successfully"}

# ===============================
# PASSWORD RESET REQUEST (Placeholder)
# ===============================

@router.post("/password-reset-request")
async def password_reset_request(
    email: EmailStr = Form(...),
    db: Session = Depends(get_db)
):
    """
    Request password reset
    
    Sends password reset email
    TODO: Implement email sending
    """
    user = user_crud.get_by_email(db, email)
    
    # Don't reveal if user exists for security
    if user:
        # Generate reset token
        reset_token = create_access_token(
            subject=user.id,
            expires_delta=timedelta(hours=1),
            additional_claims={"type": "password_reset"}
        )
        
        # TODO: Send email with reset link
        # send_password_reset_email(user.email, reset_token)
    
    return {
        "message": "If the email exists, a password reset link has been sent"
    }

# ===============================
# PASSWORD RESET (Placeholder)
# ===============================

@router.post("/password-reset")
async def password_reset(
    token: str = Form(...),
    new_password: str = Form(...),
    db: Session = Depends(get_db)
):
    """
    Reset password with reset token
    """
    user_id = verify_token(token, token_type="access")
    
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token"
        )
    
    user = user_crud.get(db, int(user_id))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Hash and update password
    user.hashed_password = get_password_hash(new_password)
    db.commit()
    
    return {"message": "Password reset successfully"}
'''#old code
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta

from app.database import get_db
from app.crud import user_crud
from app.core.config import settings

router = APIRouter()

@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    email: str,
    username: str,
    password: str,
    full_name: str = None,
    db: Session = Depends(get_db)
):
    """Register a new user"""
    # Check if user exists
    if user_crud.get_by_email(db, email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    if user_crud.get_by_username(db, username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )
    
    # Create user (password hashing should be implemented)
    user = user_crud.create_user(
        db=db,
        email=email,
        username=username,
        hashed_password=f"hashed_{password}",  # TODO: Implement proper hashing
        full_name=full_name
    )
    
    return {
        "message": "User registered successfully",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email
        }
    }

@router.post("/login")
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """Login user and return access token"""
    user = user_crud.get_by_username(db, form_data.username)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )
    
    # TODO: Implement password verification
    # if not verify_password(form_data.password, user.hashed_password):
    #     raise HTTPException(...)
    
    # TODO: Create access token
    access_token = f"token_{user.username}"  # Placeholder
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email
        }
    }

@router.post("/logout")
async def logout():
    """Logout user"""
    return {"message": "Logged out successfully"}

@router.get("/me")
async def get_current_user():
    """Get current authenticated user"""
    # TODO: Implement authentication
    return {"message": "Current user info"}'''