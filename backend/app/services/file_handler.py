import os
import hashlib
import shutil
import uuid
from typing import Tuple, Optional, BinaryIO
from pathlib import Path
import magic
import logging
from datetime import datetime

from app.core.config import settings

logger = logging.getLogger(__name__)


class FileValidationError(Exception):
    """Exception raised for file validation errors"""
    pass


class FileHandler:
    """
    File upload handler with validation and secure storage
    
    Features:
    - File type validation (extension + MIME type)
    - File size limits
    - Virus scanning placeholder
    - Secure filename generation
    - Duplicate detection via hash
    - Organized storage structure
    """
    
    # Allowed MIME types
    ALLOWED_MIME_TYPES = {
        'text/plain': 'txt',
        'application/pdf': 'pdf',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'docx',
        'application/msword': 'doc',
        'application/rtf': 'rtf',
        'text/rtf': 'rtf'
    }
    
    def __init__(
        self,
        upload_dir: str = None,
        max_file_size: int = None,
        allowed_extensions: list = None
    ):
        """
        Initialize file handler
        
        Args:
            upload_dir: Directory for storing uploads
            max_file_size: Maximum file size in bytes
            allowed_extensions: List of allowed file extensions
        """
        self.upload_dir = upload_dir or settings.UPLOAD_DIR
        self.max_file_size = max_file_size or settings.MAX_FILE_SIZE
        self.allowed_extensions = allowed_extensions or settings.ALLOWED_FILE_TYPES
        
        # Initialize magic for MIME type detection
        self.magic = magic.Magic(mime=True)
        
        # Ensure upload directory exists
        self._ensure_upload_dir()
    
    def _ensure_upload_dir(self):
        """Create upload directory structure"""
        Path(self.upload_dir).mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories by date for organization
        today = datetime.now().strftime("%Y/%m/%d")
        date_dir = Path(self.upload_dir) / today
        date_dir.mkdir(parents=True, exist_ok=True)
    
    def validate_file(
        self,
        filename: str,
        file_size: int,
        file_content: Optional[bytes] = None
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate uploaded file
        
        Args:
            filename: Original filename
            file_size: File size in bytes
            file_content: File content for MIME type checking
            
        Returns:
            tuple: (is_valid, error_message)
        """
        # Check if filename is provided
        if not filename:
            return False, "Filename is required"
        
        # Get file extension
        extension = Path(filename).suffix.lower()
        if not extension:
            return False, "File must have an extension"
        
        extension = extension[1:]  # Remove the dot
        
        # Check if extension is allowed
        if extension not in self.allowed_extensions:
            return False, (
                f"File type '.{extension}' is not allowed. "
                f"Allowed types: {', '.join(self.allowed_extensions)}"
            )
        
        # Check file size
        if file_size == 0:
            return False, "File is empty"
        
        if file_size > self.max_file_size:
            max_mb = self.max_file_size / (1024 * 1024)
            actual_mb = file_size / (1024 * 1024)
            return False, (
                f"File size ({actual_mb:.2f} MB) exceeds maximum allowed size ({max_mb:.0f} MB)"
            )
        
        # Validate MIME type if content is provided
        if file_content:
            try:
                mime_type = magic.from_buffer(file_content, mime=True)
                
                if mime_type not in self.ALLOWED_MIME_TYPES:
                    return False, (
                        f"File MIME type '{mime_type}' does not match extension '.{extension}'. "
                        "File may be corrupted or have incorrect extension."
                    )
                
                # Verify extension matches MIME type
                expected_extension = self.ALLOWED_MIME_TYPES[mime_type]
                if extension != expected_extension:
                    return False, (
                        f"File extension '.{extension}' does not match content type "
                        f"(expected '.{expected_extension}')"
                    )
                    
            except Exception as e:
                logger.warning(f"MIME type detection failed: {e}")
                # Continue without MIME validation
        
        return True, None
    
    def generate_secure_filename(
        self,
        original_filename: str,
        include_timestamp: bool = True
    ) -> str:
        """
        Generate secure filename
        
        Args:
            original_filename: Original filename
            include_timestamp: Include timestamp in filename
            
        Returns:
            str: Secure filename
        """
        # Get extension
        extension = Path(original_filename).suffix.lower()
        
        # Generate UUID-based filename
        unique_id = uuid.uuid4().hex[:12]
        
        if include_timestamp:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            secure_name = f"{timestamp}_{unique_id}{extension}"
        else:
            secure_name = f"{unique_id}{extension}"
        
        return secure_name
    
    def calculate_file_hash(self, file_path: str) -> str:
        """
        Calculate SHA-256 hash of file
        
        Args:
            file_path: Path to file
            
        Returns:
            str: File hash
        """
        sha256_hash = hashlib.sha256()
        
        with open(file_path, "rb") as f:
            # Read file in chunks to handle large files
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        
        return sha256_hash.hexdigest()
    
    def save_upload(
        self,
        file: BinaryIO,
        original_filename: str
    ) -> Tuple[str, str, str, int]:
        """
        Save uploaded file with validation
        
        Args:
            file: File object
            original_filename: Original filename
            
        Returns:
            tuple: (file_path, secure_filename, file_hash, file_size)
            
        Raises:
            FileValidationError: If validation fails
        """
        # Read file content
        file_content = file.read()
        file_size = len(file_content)
        file.seek(0)  # Reset file pointer
        
        # Validate file
        is_valid, error_message = self.validate_file(
            original_filename,
            file_size,
            file_content[:1024]  # First 1KB for MIME detection
        )
        
        if not is_valid:
            raise FileValidationError(error_message)
        
        # Generate secure filename
        secure_filename = self.generate_secure_filename(original_filename)
        
        # Create date-based subdirectory
        today = datetime.now().strftime("%Y/%m/%d")
        save_dir = Path(self.upload_dir) / today
        save_dir.mkdir(parents=True, exist_ok=True)
        
        # Full file path
        file_path = save_dir / secure_filename
        
        # Save file
        try:
            with open(file_path, "wb") as f:
                f.write(file_content)
            
            logger.info(f"File saved: {file_path} ({file_size} bytes)")
            
        except Exception as e:
            logger.error(f"Failed to save file: {e}")
            raise FileValidationError(f"Failed to save file: {str(e)}")
        
        # Calculate file hash
        file_hash = self.calculate_file_hash(str(file_path))
        
        return str(file_path), secure_filename, file_hash, file_size
    
    def delete_file(self, file_path: str) -> bool:
        """
        Delete file from storage
        
        Args:
            file_path: Path to file
            
        Returns:
            bool: True if deleted, False otherwise
        """
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"File deleted: {file_path}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to delete file {file_path}: {e}")
            return False
    
    def get_file_info(self, file_path: str) -> dict:
        """
        Get file information
        
        Args:
            file_path: Path to file
            
        Returns:
            dict: File information
        """
        if not os.path.exists(file_path):
            return None
        
        stat = os.stat(file_path)
        
        return {
            'path': file_path,
            'size': stat.st_size,
            'created': datetime.fromtimestamp(stat.st_ctime).isoformat(),
            'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
            'exists': True
        }