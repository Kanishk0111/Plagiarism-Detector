import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
import hashlib
import json

from app.crud import corpus_crud
from app.models.corpus import CorpusDocument
from app.services.text_preprocessor import TextPreprocessor
from app.services.similarity import TFIDFVectorizer

logger = logging.getLogger(__name__)


class CorpusService:
    """
    Service for managing corpus documents
    
    Features:
    - Document storage and indexing
    - TF-IDF vectorization caching
    - Duplicate detection
    - Category management
    - Search and filtering
    - Bulk operations
    """
    
    def __init__(self):
        self.preprocessor = TextPreprocessor()
        self.vectorizer = TFIDFVectorizer()
    
    def add_document(
        self,
        db: Session,
        title: str,
        content: str,
        author: Optional[str] = None,
        source: Optional[str] = None,
        category: Optional[str] = None,
        publication_date: Optional[str] = None,
        tags: Optional[List[str]] = None,
        preprocess: bool = True
    ) -> CorpusDocument:
        """
        Add a document to the corpus
        
        Args:
            db: Database session
            title: Document title
            content: Document content
            author: Author name
            source: Source (URL, book, journal, etc.)
            category: Category (academic, web, literature, etc.)
            publication_date: Publication date
            tags: List of tags
            preprocess: Whether to preprocess text
            
        Returns:
            CorpusDocument: Created corpus document
        """
        # Preprocess content if requested
        processed_content = None
        if preprocess:
            processed_content = self.preprocessor.preprocess_for_similarity(content)
        
        # Calculate word count
        word_count = len(content.split())
        
        # Create corpus document
        corpus_doc = corpus_crud.create_corpus_document(
            db=db,
            title=title,
            content=content,
            author=author,
            source=source,
            category=category
        )
        
        # Set additional fields
        corpus_doc.processed_content = processed_content
        corpus_doc.word_count = word_count
        corpus_doc.character_count = len(content)
        corpus_doc.publication_date = publication_date
        corpus_doc.tags = tags or []
        
        # Generate vector hash for quick lookup
        corpus_doc.vector_hash = self._generate_content_hash(content)
        
        db.commit()
        db.refresh(corpus_doc)
        
        logger.info(f"Added corpus document: {corpus_doc.id} - {title}")
        return corpus_doc
    
    def index_corpus(
        self,
        db: Session,
        corpus_ids: Optional[List[int]] = None,
        force: bool = False
    ) -> Dict[str, int]:
        """
        Index corpus documents with TF-IDF vectors
        
        Args:
            db: Database session
            corpus_ids: Optional list of specific corpus IDs to index
            force: Force re-indexing even if already indexed
            
        Returns:
            dict: Statistics about indexing
        """
        # Get documents to index
        if corpus_ids:
            corpus_docs = [corpus_crud.get(db, doc_id) for doc_id in corpus_ids]
            corpus_docs = [doc for doc in corpus_docs if doc]
        else:
            corpus_docs = corpus_crud.get_active(db, limit=10000)
        
        # Filter out already indexed documents if not forcing
        if not force:
            corpus_docs = [doc for doc in corpus_docs if not doc.is_indexed]
        
        if not corpus_docs:
            logger.info("No documents to index")
            return {"indexed": 0, "skipped": 0, "failed": 0}
        
        # Collect processed texts
        texts = []
        valid_docs = []
        
        for doc in corpus_docs:
            if doc.processed_content:
                texts.append(doc.processed_content)
                valid_docs.append(doc)
        
        if not texts:
            logger.warning("No valid documents with processed content")
            return {"indexed": 0, "skipped": len(corpus_docs), "failed": 0}
        
        # Fit TF-IDF vectorizer on all documents
        logger.info(f"Indexing {len(texts)} corpus documents...")
        self.vectorizer.fit(texts)
        vectors = self.vectorizer.transform(texts)
        
        # Store vectors in documents
        indexed = 0
        failed = 0
        
        for i, doc in enumerate(valid_docs):
            try:
                # Convert vector to list for JSON storage
                vector = vectors[i].tolist()
                doc.tfidf_vector = vector
                doc.is_indexed = True
                indexed += 1
            except Exception as e:
                logger.error(f"Failed to index document {doc.id}: {e}")
                failed += 1
        
        db.commit()
        
        logger.info(f"Indexed {indexed} documents, {failed} failed")
        return {
            "indexed": indexed,
            "skipped": len(corpus_docs) - len(valid_docs),
            "failed": failed
        }
    
    def search_corpus(
        self,
        db: Session,
        query: str,
        category: Optional[str] = None,
        tags: Optional[List[str]] = None,
        limit: int = 10
    ) -> List[Tuple[CorpusDocument, float]]:
        """
        Search corpus documents by similarity
        
        Args:
            db: Database session
            query: Search query
            category: Filter by category
            tags: Filter by tags
            limit: Maximum results
            
        Returns:
            list: List of (document, similarity_score) tuples
        """
        # Get corpus documents
        if category:
            corpus_docs = corpus_crud.get_by_category(db, category, limit=10000)
        else:
            corpus_docs = corpus_crud.get_active(db, limit=10000)
        
        # Filter by tags if specified
        if tags:
            corpus_docs = [
                doc for doc in corpus_docs
                if doc.tags and any(tag in doc.tags for tag in tags)
            ]
        
        if not corpus_docs:
            return []
        
        # Preprocess query
        processed_query = self.preprocessor.preprocess_for_similarity(query)
        
        # Calculate similarity with each document
        from app.services.similarity import SimilarityCalculator, SimilarityConfig
        
        config = SimilarityConfig(threshold=0.0)
        calculator = SimilarityCalculator(config)
        
        # Fit on corpus
        corpus_texts = [doc.processed_content for doc in corpus_docs if doc.processed_content]
        if not corpus_texts:
            return []
        
        calculator.fit(corpus_texts)
        
        # Calculate similarities
        results = []
        for doc in corpus_docs:
            if not doc.processed_content:
                continue
            
            result = calculator.calculate_similarity(processed_query, doc.processed_content)
            results.append((doc, result.similarity_score))
        
        # Sort by similarity score
        results.sort(key=lambda x: x[1], reverse=True)
        
        return results[:limit]
    
    def bulk_add_documents(
        self,
        db: Session,
        documents: List[Dict]
    ) -> Dict[str, int]:
        """
        Bulk add documents to corpus
        
        Args:
            db: Database session
            documents: List of document dictionaries
            
        Returns:
            dict: Statistics about bulk operation
        """
        added = 0
        skipped = 0
        failed = 0
        
        for doc_data in documents:
            try:
                # Check for duplicates by title
                existing = db.query(CorpusDocument).filter(
                    CorpusDocument.title == doc_data.get('title')
                ).first()
                
                if existing:
                    logger.info(f"Skipping duplicate: {doc_data.get('title')}")
                    skipped += 1
                    continue
                
                # Add document
                self.add_document(
                    db=db,
                    title=doc_data.get('title', 'Untitled'),
                    content=doc_data.get('content', ''),
                    author=doc_data.get('author'),
                    source=doc_data.get('source'),
                    category=doc_data.get('category'),
                    publication_date=doc_data.get('publication_date'),
                    tags=doc_data.get('tags')
                )
                added += 1
                
            except Exception as e:
                logger.error(f"Failed to add document: {e}")
                failed += 1
        
        return {
            "added": added,
            "skipped": skipped,
            "failed": failed
        }
    
    def update_document(
        self,
        db: Session,
        corpus_id: int,
        title: Optional[str] = None,
        content: Optional[str] = None,
        author: Optional[str] = None,
        category: Optional[str] = None,
        tags: Optional[List[str]] = None,
        reindex: bool = True
    ) -> Optional[CorpusDocument]:
        """Update corpus document"""
        doc = corpus_crud.get(db, corpus_id)
        if not doc:
            return None
        
        # Update fields
        if title:
            doc.title = title
        if content:
            doc.content = content
            doc.processed_content = self.preprocessor.preprocess_for_similarity(content)
            doc.word_count = len(content.split())
            doc.character_count = len(content)
        if author:
            doc.author = author
        if category:
            doc.category = category
        if tags is not None:
            doc.tags = tags
        
        # Reindex if content changed and reindex requested
        if content and reindex:
            doc.is_indexed = False
        
        db.commit()
        db.refresh(doc)
        
        return doc
    
    def delete_document(
        self,
        db: Session,
        corpus_id: int
    ) -> bool:
        """Delete (deactivate) corpus document"""
        return corpus_crud.deactivate(db, corpus_id) is not None
    
    def get_statistics(self, db: Session) -> Dict:
        """Get corpus statistics"""
        all_docs = corpus_crud.get_active(db, limit=100000)
        
        # Category distribution
        categories = {}
        for doc in all_docs:
            cat = doc.category or "Uncategorized"
            categories[cat] = categories.get(cat, 0) + 1
        
        # Calculate total metrics
        total_words = sum(doc.word_count for doc in all_docs)
        total_chars = sum(doc.character_count for doc in all_docs)
        indexed_count = sum(1 for doc in all_docs if doc.is_indexed)
        
        return {
            "total_documents": len(all_docs),
            "indexed_documents": indexed_count,
            "total_words": total_words,
            "total_characters": total_chars,
            "average_words": total_words // len(all_docs) if all_docs else 0,
            "categories": categories,
            "most_used": sorted(
                [(doc.title, doc.usage_count) for doc in all_docs],
                key=lambda x: x[1],
                reverse=True
            )[:10]
        }
    
    def _generate_content_hash(self, content: str) -> str:
        """Generate SHA-256 hash of content"""
        return hashlib.sha256(content.encode()).hexdigest()
