from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
from pydantic import BaseModel, EmailStr
from typing import Optional
from app.database import get_db
from app.crud import user_crud
from app.core.config import settings
from app.core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    create_refresh_token,
)

router = APIRouter()

# =================================
# MODELS
# =================================

class UserRegisterRequest(BaseModel):
    email: EmailStr
    username: str
    password: str
    full_name: Optional[str] = None


# =================================
# REGISTER
# =================================

@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    user: UserRegisterRequest,
    db: Session = Depends(get_db)
):
    """Register a new user"""

    # Check if email exists
    if user_crud.get_by_email(db, user.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    # Check if username exists
    if user_crud.get_by_username(db, user.username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )

    hashed_password = get_password_hash(user.password)

    user_obj = user_crud.create_user(
        db=db,
        email=user.email,
        username=user.username,
        hashed_password=hashed_password,
        full_name=user.full_name
    )

    # Create tokens (no 'subject' keyword)
    access_token = create_access_token(data={"sub": str(user_obj.id)})
    refresh_token = create_refresh_token(data={"sub": str(user_obj.id)})

    return {
        "message": "User registered successfully",
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": {
            "id": user_obj.id,
            "username": user_obj.username,
            "email": user_obj.email,
            "full_name": user_obj.full_name
        }
    }


# =================================
# LOGIN
# =================================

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

    # Verify password
    if not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user account"
        )

    # Create tokens
    access_token = create_access_token(data={"sub": str(user.id)})
    refresh_token = create_refresh_token(data={"sub": str(user.id)})

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email
        }
    }


# =================================
# LOGOUT
# =================================

@router.post("/logout")
async def logout():
    """Logout user"""
    return {"message": "Logged out successfully"}


# =================================
# GET CURRENT USER
# =================================

@router.get("/me")
async def get_current_user():
    """Get current authenticated user"""
    # Placeholder until token decoding is implemented
    return {"message": "Current user info"}
