from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, validator
from typing import Optional, List

from app.database import get_db
from app.crud import user_crud
from app.core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    create_refresh_token,
    get_current_user_from_token,  # You need a function to decode token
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

    @validator("password")
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError("Password too short")
        return v

    @validator("username")
    def username_valid(cls, v):
        if not v.isalnum():
            raise ValueError("Username must be alphanumeric")
        return v

class CorpusDocument(BaseModel):
    title: str
    content: str
    author: Optional[str] = None
    category: Optional[str] = None

# In-memory store for testing corpus documents
corpus_store: List[dict] = []

# =================================
# USER ROUTES
# =================================

@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(user: UserRegisterRequest, db: Session = Depends(get_db)):
    if user_crud.get_by_email(db, user.email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    if user_crud.get_by_username(db, user.username):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username already taken")

    hashed_password = get_password_hash(user.password)
    user_obj = user_crud.create_user(
        db=db,
        email=user.email,
        username=user.username,
        hashed_password=hashed_password,
        full_name=user.full_name
    )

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

@router.post("/login")
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = user_crud.get_by_username(db, form_data.username)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect username or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user account")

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

@router.post("/logout")
async def logout():
    return {"message": "Logged out successfully"}

@router.get("/me")
async def get_current_user_route(current_user=Depends(get_current_user_from_token)):
    """Return the authenticated user's info"""
    return current_user

@router.post("/refresh")
async def refresh_token_route(refresh_token: str):
    """Generate new access token from refresh token"""
    try:
        user_id = decode_refresh_token(refresh_token)  # implement decode_refresh_token
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    new_access_token = create_access_token(data={"sub": str(user_id)})
    return {"access_token": new_access_token, "token_type": "bearer"}

# =================================
# CORPUS DOCUMENT ROUTES
# =================================

@router.post("/", status_code=status.HTTP_201_CREATED)
def add_corpus_document(doc: CorpusDocument):
    corpus_store.append(doc.dict())
    return {"message": "Document added", "document": doc}

@router.get("/", response_model=List[CorpusDocument])
def get_corpus_documents():
    return corpus_store
