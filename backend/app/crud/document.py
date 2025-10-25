from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.document import Document, DocumentStatus, DocumentType
from app.crud.base import CRUDBase

class CRUDDocument(CRUDBase[Document, dict, dict]):
    """CRUD operations for Document model"""
    
    def get_by_user(self, db: Session, user_id: int, skip: int = 0, limit: int = 100) -> List[Document]:
        """Get all documents for a user"""
        return db.query(Document).filter(
            Document.user_id == user_id,
            Document.is_deleted == False
        ).offset(skip).limit(limit).all()
    
    def get_by_status(self, db: Session, status: DocumentStatus, skip: int = 0, limit: int = 100) -> List[Document]:
        """Get documents by status"""
        return db.query(Document).filter(Document.status == status).offset(skip).limit(limit).all()
    
    def create_document(
        self,
        db: Session,
        user_id: int,
        filename: str,
        original_filename: str,
        file_path: str,
        file_size: int,
        file_type: DocumentType,
        title: Optional[str] = None,
        description: Optional[str] = None
    ) -> Document:
        """Create a new document"""
        db_document = Document(
            user_id=user_id,
            filename=filename,
            original_filename=original_filename,
            file_path=file_path,
            file_size=file_size,
            file_type=file_type,
            title=title or original_filename,
            description=description,
            status=DocumentStatus.UPLOADED
        )
        db.add(db_document)
        db.commit()
        db.refresh(db_document)
        return db_document
    
    def update_status(
        self,
        db: Session,
        document: Document,
        status: DocumentStatus,
        error_message: Optional[str] = None
    ) -> Document:
        """Update document status"""
        document.status = status
        if error_message:
            document.error_message = error_message
        db.add(document)
        db.commit()
        db.refresh(document)
        return document
    
    def update_content(
        self,
        db: Session,
        document: Document,
        raw_text: str,
        processed_text: str
    ) -> Document:
        """Update document content"""
        document.raw_text = raw_text
        document.processed_text = processed_text
        document.calculate_statistics(raw_text)
        document.preview_text = raw_text[:500]
        db.add(document)
        db.commit()
        db.refresh(document)
        return document
    
    def soft_delete(self, db: Session, document_id: int) -> Optional[Document]:
        """Soft delete a document"""
        document = self.get(db, document_id)
        if document:
            document.is_deleted = True
            document.status = DocumentStatus.DELETED
            db.add(document)
            db.commit()
            db.refresh(document)
        return document

document_crud = CRUDDocument(Document)