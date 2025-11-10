from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
from pydantic import BaseModel, EmailStr
from app.database import get_db
from app.crud import user_crud
from app.core.config import settings

router = APIRouter()



class UserRegisterRequest(BaseModel):
    email: EmailStr
    username: str
    password: str
    full_name: str | None = None

@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    user: UserRegisterRequest,
    db: Session = Depends(get_db)
):
    """Register a new user"""
    # Access via user.email, user.username, etc.
    if user_crud.get_by_email(db, user.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    if user_crud.get_by_username(db, user.username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )

    user_obj = user_crud.create_user(
        db=db,
        email=user.email,
        username=user.username,
        hashed_password=f"hashed_{user.password}",
        full_name=user.full_name
    )

    return {
        "message": "User registered successfully",
        "user": {
            "id": user_obj.id,
            "username": user_obj.username,
            "email": user_obj.email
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
    return {"message": "Current user info"}