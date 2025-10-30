#User, Document, Analysis models with all relationships
# Test the models
from app.models import User, Document, Analysis
from app.database import SessionLocal

db = SessionLocal()

# Create user
user = User(username="test", email="test@example.com", hashed_password="hashed")
db.add(user)
db.commit()

# Create document
doc = Document(
    filename="test.txt",
    original_filename="test.txt",
    file_path="/uploads/test.txt",
    file_size=1024,
    file_type="txt",
    user_id=user.id
)
db.add(doc)
db.commit()

# Access relationships
print(f"User has {user.documents.count()} documents")
print(f"Document owner: {doc.owner.username}")