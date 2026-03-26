"""Storage service for file uploads."""

import hashlib
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import BinaryIO, Optional

from fastapi import HTTPException, UploadFile, status

from app.storage.config import get_file_path, get_user_upload_dir, storage_settings


class StorageService:
    """
    Service for handling file uploads and storage.
    
    Stores files in user-specific directories: uploads/{user_id}/
    """

    def __init__(self) -> None:
        """Initialize the storage service."""
        self._base_dir = Path(storage_settings.upload_base_dir)
        self._base_dir.mkdir(parents=True, exist_ok=True)

    async def save_file(
        self,
        user_id: int,
        file: UploadFile,
        original_filename: Optional[str] = None
    ) -> dict:
        """
        Save an uploaded file to the user's directory.
        
        Args:
            user_id: The authenticated user's ID
            file: The uploaded file from FastAPI
            original_filename: Optional original filename (defaults to file.filename)
            
        Returns:
            dict with file info (filename, path, size, content_type)
            
        Raises:
            HTTPException: If file validation fails or storage error occurs
        """
        # Validate file
        if not file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No filename provided"
            )

        # Check file size
        file.file.seek(0, os.SEEK_END)
        file_size = file.file.tell()
        file.file.seek(0)
        
        if file_size > storage_settings.max_file_size:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File too large. Maximum size: {storage_settings.max_file_size} bytes"
            )

        # Check content type
        content_type = file.content_type or "application/octet-stream"
        if (storage_settings.allowed_content_types and 
            content_type not in storage_settings.allowed_content_types and
            not content_type.startswith("text/")):
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail=f"Unsupported file type: {content_type}"
            )

        # Generate unique filename to prevent collisions
        original_name = original_filename or file.filename
        file_ext = Path(original_name).suffix.lower()
        
        # Create unique filename with timestamp hash
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        file_hash = hashlib.md5(
            f"{user_id}_{original_name}_{timestamp}".encode()
        ).hexdigest()[:8]
        unique_filename = f"{timestamp}_{file_hash}{file_ext}"
        
        # Get user directory and save file
        user_dir = get_user_upload_dir(user_id)
        file_path = user_dir / unique_filename
        
        try:
            with file_path.open("wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to save file: {str(e)}"
            )
        finally:
            await file.close()

        return {
            "filename": unique_filename,
            "original_filename": original_name,
            "file_path": str(file_path),
            "file_size": file_size,
            "content_type": content_type,
            "created_at": datetime.utcnow().isoformat()
        }

    def delete_file(self, user_id: int, filename: str) -> bool:
        """
        Delete a file from the user's directory.
        
        Args:
            user_id: The authenticated user's ID
            filename: The filename to delete
            
        Returns:
            True if deleted successfully
            
        Raises:
            HTTPException: If file not found or deletion fails
        """
        file_path = get_file_path(user_id, filename)
        
        if not file_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"File not found: {filename}"
            )
        
        # Security check: ensure file is within user's directory
        if not str(file_path).startswith(str(get_user_upload_dir(user_id))):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        
        try:
            file_path.unlink()
            return True
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to delete file: {str(e)}"
            )

    def get_file_info(self, user_id: int, filename: str) -> dict:
        """
        Get information about a file.
        
        Args:
            user_id: The authenticated user's ID
            filename: The filename to get info for
            
        Returns:
            dict with file information
            
        Raises:
            HTTPException: If file not found
        """
        file_path = get_file_path(user_id, filename)
        
        if not file_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"File not found: {filename}"
            )
        
        # Security check
        if not str(file_path).startswith(str(get_user_upload_dir(user_id))):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
        
        stat = file_path.stat()
        
        return {
            "filename": filename,
            "file_path": str(file_path),
            "file_size": stat.st_size,
            "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat(),
            "updated_at": datetime.fromtimestamp(stat.st_mtime).isoformat()
        }

    def list_files(self, user_id: int) -> list[dict]:
        """
        List all files in the user's directory.
        
        Args:
            user_id: The authenticated user's ID
            
        Returns:
            list of dicts with file information
        """
        user_dir = get_user_upload_dir(user_id)
        
        if not user_dir.exists():
            return []
        
        files = []
        for file_path in user_dir.iterdir():
            if file_path.is_file():
                stat = file_path.stat()
                files.append({
                    "filename": file_path.name,
                    "file_size": stat.st_size,
                    "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat(),
                    "updated_at": datetime.fromtimestamp(stat.st_mtime).isoformat()
                })
        
        return sorted(files, key=lambda x: x["created_at"], reverse=True)


# Singleton instance
storage_service = StorageService()
