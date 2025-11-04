'''import os
import re
import magic
from typing import Optional, Dict, Any, Tuple
from pathlib import Path
import logging

# PDF parsing
from PyPDF2 import PdfReader
import pdfplumber

# DOCX parsing
from docx import Document as DocxDocument

# RTF parsing (optional)
try:
    from striprtf.striprtf import rtf_to_text
    RTF_AVAILABLE = True
except ImportError:
    RTF_AVAILABLE = False

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DocumentParserError(Exception):
    """Base exception for document parsing errors"""
    pass


class UnsupportedFileTypeError(DocumentParserError):
    """Exception raised when file type is not supported"""
    pass


class FileReadError(DocumentParserError):
    """Exception raised when file cannot be read"""
    pass


class CorruptedFileError(DocumentParserError):
    """Exception raised when file is corrupted"""
    pass


class EmptyDocumentError(DocumentParserError):
    """Exception raised when document is empty"""
    pass


class DocumentParser:
    """
    Universal document parser supporting PDF, DOCX, TXT, and RTF formats
    
    Features:
    - Multiple format support
    - Automatic file type detection
    - Robust error handling
    - Text cleaning and normalization
    - Metadata extraction
    """
    
    # Supported file types
    SUPPORTED_EXTENSIONS = {'.txt', '.pdf', '.docx', '.rtf'}
    
    # MIME type mappings
    MIME_TYPES = {
        'text/plain': 'txt',
        'application/pdf': 'pdf',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'docx',
        'application/msword': 'doc',
        'application/rtf': 'rtf',
        'text/rtf': 'rtf'
    }
    
    def __init__(self, max_file_size: int = 10 * 1024 * 1024):
        """
        Initialize document parser
        
        Args:
            max_file_size: Maximum file size in bytes (default: 10MB)
        """
        self.max_file_size = max_file_size
        self.magic = magic.Magic(mime=True)
    
    def parse(self, file_path: str) -> Dict[str, Any]:
        """
        Parse document and extract text with metadata
        
        Args:
            file_path: Path to the document file
            
        Returns:
            dict: Parsed document data with text and metadata
            
        Raises:
            DocumentParserError: If parsing fails
        """
        try:
            # Validate file
            self._validate_file(file_path)
            
            # Detect file type
            file_type = self._detect_file_type(file_path)
            
            # Parse based on file type
            if file_type == 'txt':
                result = self._parse_txt(file_path)
            elif file_type == 'pdf':
                result = self._parse_pdf(file_path)
            elif file_type == 'docx':
                result = self._parse_docx(file_path)
            elif file_type == 'rtf':
                result = self._parse_rtf(file_path)
            else:
                raise UnsupportedFileTypeError(f"Unsupported file type: {file_type}")
            
            # Add common metadata
            result['file_type'] = file_type
            result['file_size'] = os.path.getsize(file_path)
            result['file_name'] = os.path.basename(file_path)
            
            # Validate extracted text
            if not result['text'] or len(result['text'].strip()) == 0:
                raise EmptyDocumentError("Document contains no extractable text")
            
            logger.info(f"Successfully parsed {file_type.upper()} file: {file_path}")
            return result
            
        except DocumentParserError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error parsing {file_path}: {str(e)}")
            raise DocumentParserError(f"Failed to parse document: {str(e)}")
    
    def _validate_file(self, file_path: str) -> None:
        """
        Validate file exists and is within size limits
        
        Args:
            file_path: Path to file
            
        Raises:
            FileReadError: If file doesn't exist or is too large
        """
        if not os.path.exists(file_path):
            raise FileReadError(f"File not found: {file_path}")
        
        if not os.path.isfile(file_path):
            raise FileReadError(f"Path is not a file: {file_path}")
        
        file_size = os.path.getsize(file_path)
        if file_size == 0:
            raise EmptyDocumentError("File is empty")
        
        if file_size > self.max_file_size:
            max_mb = self.max_file_size / (1024 * 1024)
            raise FileReadError(f"File size exceeds maximum allowed size of {max_mb}MB")
    
    """def _detect_file_type(self, file_path: str) -> str:
        """
        Detect file type using extension and MIME type
        
        Args:
            file_path: Path to file
            
        Returns:
            str: Detected file type (txt, pdf, docx, rtf)
            
        Raises:
            UnsupportedFileTypeError: If file type is not supported
        """
        # Get extension
        extension = Path(file_path).suffix.lower()
        
        # Check if extension is supported
        if extension not in self.SUPPORTED_EXTENSIONS:
            # Try MIME type detection
            try:
                mime_type = self.magic.from_file(file_path)
                if mime_type in self.MIME_TYPES:
                    return self.MIME_TYPES[mime_type]
            except Exception as e:
                logger.warning(f"MIME type detection failed: {e}")
            
            raise UnsupportedFileTypeError(
                f"Unsupported file extension: {extension}. "
                f"Supported formats: {', '.join(self.SUPPORTED_EXTENSIONS)}"
            )
        
        # Return extension without dot
        return extension[1:]
    '''

import os
import re
import magic
from typing import Optional, Dict, Any, Tuple
from pathlib import Path
import logging

# PDF parsing
from PyPDF2 import PdfReader
import pdfplumber

# DOCX parsing
from docx import Document as DocxDocument

# RTF parsing (optional)
try:
    from striprtf.striprtf import rtf_to_text
    RTF_AVAILABLE = True
except ImportError:
    RTF_AVAILABLE = False

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DocumentParserError(Exception):
    """Base exception for document parsing errors"""
    pass


class UnsupportedFileTypeError(DocumentParserError):
    """Exception raised when file type is not supported"""
    pass


class FileReadError(DocumentParserError):
    """Exception raised when file cannot be read"""
    pass


class CorruptedFileError(DocumentParserError):
    """Exception raised when file is corrupted"""
    pass


class EmptyDocumentError(DocumentParserError):
    """Exception raised when document is empty"""
    pass


class DocumentParser:
    """
    Universal document parser supporting PDF, DOCX, TXT, and RTF formats
    
    Features:
    - Multiple format support
    - Automatic file type detection
    - Robust error handling
    - Text cleaning and normalization
    - Metadata extraction
    """
    
    # Supported file types
    SUPPORTED_EXTENSIONS = {'.txt', '.pdf', '.docx', '.rtf'}
    
    # MIME type mappings
    MIME_TYPES = {
        'text/plain': 'txt',
        'application/pdf': 'pdf',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'docx',
        'application/msword': 'doc',
        'application/rtf': 'rtf',
        'text/rtf': 'rtf'
    }
    
    def __init__(self, max_file_size: int = 10 * 1024 * 1024):
        """
        Initialize document parser
        
        Args:
            max_file_size: Maximum file size in bytes (default: 10MB)
        """
        self.max_file_size = max_file_size
        self.magic = magic.Magic(mime=True)
    
    def parse(self, file_path: str) -> Dict[str, Any]:
        """
        Parse document and extract text with metadata
        
        Args:
            file_path: Path to the document file
            
        Returns:
            dict: Parsed document data with text and metadata
            
        Raises:
            DocumentParserError: If parsing fails
        """
        try:
            # Validate file
            self._validate_file(file_path)
            
            # Detect file type
            file_type = self._detect_file_type(file_path)
            
            # Parse based on file type
            if file_type == 'txt':
                result = self._parse_txt(file_path)
            elif file_type == 'pdf':
                result = self._parse_pdf(file_path)
            elif file_type == 'docx':
                result = self._parse_docx(file_path)
            elif file_type == 'rtf':
                result = self._parse_rtf(file_path)
            else:
                raise UnsupportedFileTypeError(f"Unsupported file type: {file_type}")
            
            # Add common metadata
            result['file_type'] = file_type
            result['file_size'] = os.path.getsize(file_path)
            result['file_name'] = os.path.basename(file_path)
            
            # Validate extracted text
            if not result['text'] or len(result['text'].strip()) == 0:
                raise EmptyDocumentError("Document contains no extractable text")
            
            logger.info(f"Successfully parsed {file_type.upper()} file: {file_path}")
            return result
            
        except DocumentParserError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error parsing {file_path}: {str(e)}")
            raise DocumentParserError(f"Failed to parse document: {str(e)}")
    
    def _validate_file(self, file_path: str) -> None:
        """
        Validate file exists and is within size limits
        
        Args:
            file_path: Path to file
            
        Raises:
            FileReadError: If file doesn't exist or is too large
        """
        if not os.path.exists(file_path):
            raise FileReadError(f"File not found: {file_path}")
        
        if not os.path.isfile(file_path):
            raise FileReadError(f"Path is not a file: {file_path}")
        
        file_size = os.path.getsize(file_path)
        if file_size == 0:
            raise EmptyDocumentError("File is empty")
        
        if file_size > self.max_file_size:
            max_mb = self.max_file_size / (1024 * 1024)
            raise FileReadError(f"File size exceeds maximum allowed size of {max_mb}MB")
    
    def _detect_file_type(self, file_path: str) -> str:
        """
        Detect file type using extension and MIME type
        
        Args:
            file_path: Path to file
            
        Returns:
            str: Detected file type (txt, pdf, docx, rtf)
            
        Raises:
            UnsupportedFileTypeError: If file type is not supported
        """
        # Get extension
        extension = Path(file_path).suffix.lower()
        
        # Check if extension is supported
        if extension not in self.SUPPORTED_EXTENSIONS:
    # Don't try to override unsupported extensions with MIME detection
            raise UnsupportedFileTypeError(
                f"Unsupported file extension: {extension}. "
                f"Supported formats: {', '.join(self.SUPPORTED_EXTENSIONS)}"
            )
        
        # Return extension without dot
        return extension[1:]
    
    def _parse_txt(self, file_path: str) -> Dict[str, Any]:
        """
        Parse plain text file
        
        Args:
            file_path: Path to TXT file
            
        Returns:
            dict: Parsed text and metadata
        """
        try:
            # Try different encodings
            encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
            
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        text = f.read()
                    if text.endswith('\n'):
                        line_count = text.count('\n')
                    else:
                        line_count = text.count('\n') + (1 if text else 0)
                    return {
                        'text': text,
                        'raw_text': text,
                        'encoding': encoding,
                        'line_count': line_count,
                        'metadata': {
                            'encoding': encoding
                        }
                    }
                except UnicodeDecodeError:
                    continue
            
            raise FileReadError("Unable to decode text file with any supported encoding")
            
        except Exception as e:
            raise FileReadError(f"Failed to read TXT file: {str(e)}")
    
    def _parse_pdf(self, file_path: str) -> Dict[str, Any]:
        """
        Parse PDF file using multiple methods for robustness
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            dict: Parsed text and metadata
        """
        try:
            # Method 1: Try PyPDF2 first (faster)
            text = ""
            metadata = {}
            
            try:
                with open(file_path, 'rb') as f:
                    pdf_reader = PdfReader(f)
                    
                    # Extract metadata
                    if pdf_reader.metadata:
                        metadata = {
                            'title': pdf_reader.metadata.get('/Title', ''),
                            'author': pdf_reader.metadata.get('/Author', ''),
                            'subject': pdf_reader.metadata.get('/Subject', ''),
                            'creator': pdf_reader.metadata.get('/Creator', ''),
                            'producer': pdf_reader.metadata.get('/Producer', ''),
                            'page_count': len(pdf_reader.pages)
                        }
                    
                    # Extract text from all pages
                    for page_num, page in enumerate(pdf_reader.pages):
                        try:
                            page_text = page.extract_text()
                            if page_text:
                                text += page_text + "\n"
                        except Exception as e:
                            logger.warning(f"Failed to extract text from page {page_num}: {e}")
                
                # If PyPDF2 got good text, return it
                if len(text.strip()) > 100:  # Reasonable amount of text
                    return {
                        'text': text,
                        'raw_text': text,
                        'page_count': len(pdf_reader.pages),
                        'metadata': metadata
                    }
            except Exception as e:
                logger.warning(f"PyPDF2 extraction failed: {e}")
            
            # Method 2: Try pdfplumber (more reliable for complex PDFs)
            try:
                with pdfplumber.open(file_path) as pdf:
                    text = ""
                    metadata['page_count'] = len(pdf.pages)
                    
                    for page in pdf.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
                    
                    if text.strip():
                        return {
                            'text': text,
                            'raw_text': text,
                            'page_count': len(pdf.pages),
                            'metadata': metadata
                        }
            except Exception as e:
                logger.warning(f"pdfplumber extraction failed: {e}")
            
            # If we got here, both methods failed
            if not text.strip():
                raise EmptyDocumentError(
                    "PDF appears to contain no extractable text. "
                    "It may be an image-based PDF requiring OCR."
                )
            
            return {
                'text': text,
                'raw_text': text,
                'page_count': metadata.get('page_count', 0),
                'metadata': metadata
            }
            
        except EmptyDocumentError:
            raise
        except Exception as e:
            raise FileReadError(f"Failed to parse PDF: {str(e)}")
    
    def _parse_docx(self, file_path: str) -> Dict[str, Any]:
        """
        Parse DOCX file
        
        Args:
            file_path: Path to DOCX file
            
        Returns:
            dict: Parsed text and metadata
        """
        try:
            doc = DocxDocument(file_path)
            
            # Extract text from paragraphs
            paragraphs = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    paragraphs.append(paragraph.text)
            
            text = "\n".join(paragraphs)
            
            # Extract text from tables
            table_text = []
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text)
                    if row_text:
                        table_text.append(" | ".join(row_text))
            
            if table_text:
                text += "\n\n" + "\n".join(table_text)
            
            # Extract metadata
            core_properties = doc.core_properties
            metadata = {
                'title': core_properties.title or '',
                'author': core_properties.author or '',
                'subject': core_properties.subject or '',
                'keywords': core_properties.keywords or '',
                'created': str(core_properties.created) if core_properties.created else '',
                'modified': str(core_properties.modified) if core_properties.modified else '',
                'paragraph_count': len(paragraphs),
                'table_count': len(doc.tables)
            }
            
            return {
                'text': text,
                'raw_text': text,
                'paragraph_count': len(paragraphs),
                'metadata': metadata
            }
            
        except Exception as e:
            raise FileReadError(f"Failed to parse DOCX: {str(e)}")
    
    def _parse_rtf(self, file_path: str) -> Dict[str, Any]:
        """
        Parse RTF file
        
        Args:
            file_path: Path to RTF file
            
        Returns:
            dict: Parsed text and metadata
        """
        if not RTF_AVAILABLE:
            raise UnsupportedFileTypeError(
                "RTF parsing not available. Install with: pip install striprtf"
            )
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                rtf_content = f.read()
            
            text = rtf_to_text(rtf_content)
            
            return {
                'text': text,
                'raw_text': rtf_content,
                'metadata': {}
            }
            
        except Exception as e:
            raise FileReadError(f"Failed to parse RTF: {str(e)}")

    def _parse_txt(self, file_path: str) -> Dict[str, Any]:
        """
        Parse plain text file
        
        Args:
            file_path: Path to TXT file
            
        Returns:
            dict: Parsed text and metadata
        """
        try:
            # Try different encodings
            encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
            
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        text = f.read()
                    line_count = text.count('\n')
                    if not text.endswith('\n') and text:
                        line_count += 1
                    return {
                        'text': text,
                        'raw_text': text,
                        'encoding': encoding,
                        'line_count': line_count,
                        'metadata': {
                            'encoding': encoding
                        }
                    }
                except UnicodeDecodeError:
                    continue
            
            raise FileReadError("Unable to decode text file with any supported encoding")
            
        except Exception as e:
            raise FileReadError(f"Failed to read TXT file: {str(e)}")
    
    def _parse_pdf(self, file_path: str) -> Dict[str, Any]:
        """
        Parse PDF file using multiple methods for robustness
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            dict: Parsed text and metadata
        """
        try:
            # Method 1: Try PyPDF2 first (faster)
            text = ""
            metadata = {}
            
            try:
                with open(file_path, 'rb') as f:
                    pdf_reader = PdfReader(f)
                    
                    # Extract metadata
                    if pdf_reader.metadata:
                        metadata = {
                            'title': pdf_reader.metadata.get('/Title', ''),
                            'author': pdf_reader.metadata.get('/Author', ''),
                            'subject': pdf_reader.metadata.get('/Subject', ''),
                            'creator': pdf_reader.metadata.get('/Creator', ''),
                            'producer': pdf_reader.metadata.get('/Producer', ''),
                            'page_count': len(pdf_reader.pages)
                        }
                    
                    # Extract text from all pages
                    for page_num, page in enumerate(pdf_reader.pages):
                        try:
                            page_text = page.extract_text()
                            if page_text:
                                text += page_text + "\n"
                        except Exception as e:
                            logger.warning(f"Failed to extract text from page {page_num}: {e}")
                
                # If PyPDF2 got good text, return it
                if len(text.strip()) > 100:  # Reasonable amount of text
                    return {
                        'text': text,
                        'raw_text': text,
                        'page_count': len(pdf_reader.pages),
                        'metadata': metadata
                    }
            except Exception as e:
                logger.warning(f"PyPDF2 extraction failed: {e}")
            
            # Method 2: Try pdfplumber (more reliable for complex PDFs)
            try:
                with pdfplumber.open(file_path) as pdf:
                    text = ""
                    metadata['page_count'] = len(pdf.pages)
                    
                    for page in pdf.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
                    
                    if text.strip():
                        return {
                            'text': text,
                            'raw_text': text,
                            'page_count': len(pdf.pages),
                            'metadata': metadata
                        }
            except Exception as e:
                logger.warning(f"pdfplumber extraction failed: {e}")
            
            # If we got here, both methods failed
            if not text.strip():
                raise EmptyDocumentError(
                    "PDF appears to contain no extractable text. "
                    "It may be an image-based PDF requiring OCR."
                )
            
            return {
                'text': text,
                'raw_text': text,
                'page_count': metadata.get('page_count', 0),
                'metadata': metadata
            }
            
        except EmptyDocumentError:
            raise
        except Exception as e:
            raise FileReadError(f"Failed to parse PDF: {str(e)}")
    
    def _parse_docx(self, file_path: str) -> Dict[str, Any]:
        """
        Parse DOCX file
        
        Args:
            file_path: Path to DOCX file
            
        Returns:
            dict: Parsed text and metadata
        """
        try:
            doc = DocxDocument(file_path)
            
            # Extract text from paragraphs
            paragraphs = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    paragraphs.append(paragraph.text)
            
            text = "\n".join(paragraphs)
            
            # Extract text from tables
            table_text = []
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text)
                    if row_text:
                        table_text.append(" | ".join(row_text))
            
            if table_text:
                text += "\n\n" + "\n".join(table_text)
            
            # Extract metadata
            core_properties = doc.core_properties
            metadata = {
                'title': core_properties.title or '',
                'author': core_properties.author or '',
                'subject': core_properties.subject or '',
                'keywords': core_properties.keywords or '',
                'created': str(core_properties.created) if core_properties.created else '',
                'modified': str(core_properties.modified) if core_properties.modified else '',
                'paragraph_count': len(paragraphs),
                'table_count': len(doc.tables)
            }
            
            return {
                'text': text,
                'raw_text': text,
                'paragraph_count': len(paragraphs),
                'metadata': metadata
            }
            
        except Exception as e:
            raise FileReadError(f"Failed to parse DOCX: {str(e)}")
    
    def _parse_rtf(self, file_path: str) -> Dict[str, Any]:
        """
        Parse RTF file
        
        Args:
            file_path: Path to RTF file
            
        Returns:
            dict: Parsed text and metadata
        """
        if not RTF_AVAILABLE:
            raise UnsupportedFileTypeError(
                "RTF parsing not available. Install with: pip install striprtf"
            )
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                rtf_content = f.read()
            
            text = rtf_to_text(rtf_content)
            
            return {
                'text': text,
                'raw_text': rtf_content,
                'metadata': {}
            }
            
        except Exception as e:
            raise FileReadError(f"Failed to parse RTF: {str(e)}")
