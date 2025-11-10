from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ===============================
# PASSWORD OPERATIONS
# ===============================

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain password against a hashed password
    """
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """
    Hash a password safely, ensuring it does not exceed bcrypt's 72-byte limit.
    """
    return pwd_context.hash(password[:72])
    # Truncate password bytes if longer than 72 bytes (bcrypt limit)
    password_bytes = password.encode("utf-8")
    if len(password_bytes) > 72:
        password_bytes = password_bytes[:72]
         # Decode safely (ignore invalid trailing bytes)
        truncated_password = password_bytes.decode("utf-8", errors="ignore")

       # password = password_bytes.decode("utf-8", errors="ignore")

    #return pwd_context.hash(password)
    return pwd_context.hash(truncated_password)

# ===============================
# JWT TOKEN OPERATIONS
# ===============================

def create_access_token(
    subject: str | int,
    expires_delta: Optional[timedelta] = None,
    additional_claims: Optional[dict] = None
) -> str:
    """
    Create JWT access token
    """
    if expires_delta:
        expire = datetime.now() + expires_delta
    else:
        expire = datetime.now() + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    
    expire = datetime.utcnow() + (expires_delta or timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    ))
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "iat": datetime.now(),
        "type": "access"
    }
    if additional_claims:
        to_encode.update(additional_claims)
    encoded_jwt = jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )
    return encoded_jwt


def create_refresh_token(
    subject: str | int,
    expires_delta: Optional[timedelta] = None
) -> str:
    """
    Create JWT refresh token (longer-lived)
    """
    if expires_delta:
        expire = datetime.now() + expires_delta
    else:
        expire = datetime.now() + timedelta(
            days=settings.REFRESH_TOKEN_EXPIRE_DAYS
        )
    
    expire = datetime.utcnow() + (expires_delta or timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    ))
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "iat": datetime.now(),
        "type": "refresh"
    }
    encoded_jwt = jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )
    return encoded_jwt


def decode_token(token: str) -> dict:
    """
    Decode and verify JWT token
    """
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        return payload
    except JWTError as e:
        raise JWTError(f"Token decode error: {str(e)}")


def verify_token(token: str, token_type: str = "access") -> Optional[str]:
    """
    Verify token and return subject (user_id)
    """
    try:
        payload = decode_token(token)

        # Verify token type
        if payload.get("type") != token_type:
            return None

        user_id: str = payload.get("sub")
        return user_id if user_id else None

    except JWTError:
        return None
