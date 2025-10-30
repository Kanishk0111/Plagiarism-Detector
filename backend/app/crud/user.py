from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.user import User
from app.crud.base import CRUDBase

class CRUDUser(CRUDBase[User, dict, dict]):
    """CRUD operations for User model"""
    
    def get_by_email(self, db: Session, email: str) -> Optional[User]:
        """Get user by email"""
        return db.query(User).filter(User.email == email).first()
    
    def get_by_username(self, db: Session, username: str) -> Optional[User]:
        """Get user by username"""
        return db.query(User).filter(User.username == username).first()
    
    def create_user(
        self, 
        db: Session, 
        email: str, 
        username: str, 
        hashed_password: str,
        full_name: Optional[str] = None
    ) -> User:
        """Create a new user"""
        db_user = User(
            email=email,
            username=username,
            hashed_password=hashed_password,
            full_name=full_name
        )
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return db_user
    
    def get_active_users(self, db: Session, skip: int = 0, limit: int = 100) -> List[User]:
        """Get all active users"""
        return db.query(User).filter(User.is_active == True).offset(skip).limit(limit).all()
    
    def authenticate(self, db: Session, username: str, password: str) -> Optional[User]:
        """Authenticate user (password check needs to be implemented separately)"""
        user = self.get_by_username(db, username)
        if not user:
            return None
        # In real implementation, verify password hash here
        return user
    
    def update_user(
        self,
        db: Session,
        user: User,
        email: Optional[str] = None,
        full_name: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> User:
        """Update user information"""
        if email:
            user.email = email
        if full_name:
            user.full_name = full_name
        if is_active is not None:
            user.is_active = is_active
        
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

user_crud = CRUDUser(User)