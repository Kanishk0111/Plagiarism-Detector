from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from typing import Generator
import os


# Database URL from environment variable
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://plagiarism_user:plagiarism_pass@localhost:5432/plagiarism_db"
)

# Create engine with connection pooling
engine = create_engine(
    DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,  # Verify connections before using
    echo=False  # Set to True for SQL query logging
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db() -> Generator[Session, None, None]:
    """
    Dependency function to get database session
    Usage: db: Session = Depends(get_db)
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

#def init_db():
   # """Initialize database - create all tables"""
 #   from app.models.base import Base
  #  import app.models  # Import all models
   # from app.models.base import Base
    #Base.metadata.create_all(bind=engine)
    #print("Database tables created successfully!")

#def drop_db():
 #   """Drop all database tables - USE WITH CAUTION"""
  #  from app.models.base import Base
   # import app.models
    #from app.models.base import Base
    #Base.metadata.drop_all(bind=engine)
  #  print("Database tables dropped!")