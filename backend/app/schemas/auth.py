from pydantic import BaseModel, EmailStr, field_validator, Field, ConfigDict
from typing import Optional
import re

from fastapi import HTTPException

from app.core.config import settings

class UserRegister(BaseModel):
    """Schema for user registration"""
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=settings.MIN_PASSWORD_LENGTH)
    full_name: Optional[str] = Field(None, max_length=200)
    organization: Optional[str] = Field(None, max_length=200)
    
    @field_validator('username')
    def username_alphanumeric(cls, v):
        """ Validate username is alphanumeric with underscores """
        if not re.match(r'^[a-zA-Z0-9_]+$', v):
            # Raise a ValueError so FastAPI can serialize it correctly
            raise ValueError("Username can only contain letters, numbers, and underscores")

        return v

    @field_validator('password')
    def password_strength(cls, v):
        """Validate password strength"""
        errors = []
        
        if len(v) < settings.MIN_PASSWORD_LENGTH:
            errors.append(f"at least {settings.MIN_PASSWORD_LENGTH} characters")
        
        if settings.REQUIRE_UPPERCASE and not re.search(r'[A-Z]', v):
            errors.append("at least one uppercase letter")
        
        if settings.REQUIRE_LOWERCASE and not re.search(r'[a-z]', v):
            errors.append("at least one lowercase letter")
        
        if settings.REQUIRE_DIGIT and not re.search(r'\d', v):
            errors.append("at least one digit")
        
        if settings.REQUIRE_SPECIAL_CHAR and not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            errors.append("at least one special character")
        
        if errors:
            raise ValueError(f"Password must contain: {', '.join(errors)}")
        
        return v

class UserLogin(BaseModel):
    """Schema for user login"""
    username: str
    password: str

class Token(BaseModel):
    """Schema for token response"""
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"
    expires_in: int  # seconds

class TokenData(BaseModel):
    """Schema for decoded token data"""
    user_id: Optional[int] = None
    username: Optional[str] = None

class UserResponse(BaseModel):
    """Schema for user response"""
    id: int
    email: EmailStr
    username: str
    full_name: Optional[str]
    organization: Optional[str]
    is_active: bool
    is_admin: bool
    is_verified: bool
    document_count: int
    analysis_count: int
    
    model_config = ConfigDict(from_attributes=True)

class LoginResponse(BaseModel):
    """Schema for login response"""
    access_token: str
    refresh_token: str
    token_type: str
    expires_in: int
    user: UserResponse

class RefreshTokenRequest(BaseModel):
    """Schema for refresh token request"""
    refresh_token: str