from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from datetime import timedelta
from app.models.user import UserCreate, UserResponse, Token
from app.core.security import (
    verify_password, 
    get_password_hash, 
    create_access_token, 
    ACCESS_TOKEN_EXPIRE_MINUTES)
from fastapi import APIRouter, HTTPException, status, Depends
from datetime import datetime, timedelta
from pydantic import BaseModel, EmailStr
from app.schemas.auth import UserRegister

router = APIRouter(prefix="/auth", tags=["authentication"])

# Temporary in-memory storage (replace with PostgreSQL later)
fake_users_db = {}

# --------------------- Schemas -----------------------
class UserRegister(BaseModel):
    email: EmailStr
    username: str
    password: str
    full_name: Optional[str] = None
    role: Optional[str] = "user"
    organization: Optional[str] = None

class UserResponse(BaseModel):
    id: str
    username: str
    email: EmailStr
    full_name: str | None
    is_active: bool
    created_at: datetime

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

# --------------------- Routes -----------------------
@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user: UserCreate):
    """Register a new user"""
    if user.username in fake_users_db:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    user_id = f"user_{len(fake_users_db) + 1}"
    user_dict = {
        "id": user_id,
        "username": user.username,
        "email": user.email,
        "full_name": user.full_name,
        "hashed_password": get_password_hash(user.password),
        "is_active": True,
        "created_at": datetime.utcnow(),
    }
    
    fake_users_db[user.username] = user_dict
    return UserResponse(**user_dict)


@router.post("/login", response_model=Token)
async def login(form_data: dict):
    """Login user and return access token"""
    username = form_data.get("username")
    password = form_data.get("password")

    user = fake_users_db.get(username)
    if not user or not verify_password(password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["username"]}, expires_delta=access_token_expires
    )

    return {"access_token": access_token, "token_type": "bearer"}
