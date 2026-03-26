"""Storage configuration for file uploads."""

import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class StorageSettings(BaseSettings):
    """Storage configuration settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # Base upload directory (per-user subdirectories created dynamically)
    upload_base_dir: str = "uploads"
    
    # Max file size in bytes (default: 10MB)
    max_file_size: int = 10 * 1024 * 1024
    
    # Allowed content types for file uploads
    allowed_content_types: list[str] = [
        "text/plain",
        "text/markdown",
        "application/pdf",
        "application/json",
        "text/csv",
        "application/xml",
        "text/html",
    ]
    
    # Allowed extensions
    allowed_extensions: list[str] = [
        ".txt",
        ".md",
        ".pdf",
        ".json",
        ".csv",
        ".xml",
        ".html",
    ]


# Singleton instance
storage_settings = StorageSettings()


def get_user_upload_dir(user_id: int) -> Path:
    """
    Get the upload directory for a specific user.
    
    Args:
        user_id: The user's ID
        
    Returns:
        Path to the user's upload directory
    """
    upload_dir = Path(storage_settings.upload_base_dir) / str(user_id)
    upload_dir.mkdir(parents=True, exist_ok=True)
    return upload_dir


def get_file_path(user_id: int, filename: str) -> Path:
    """
    Get the full file path for a user's file.
    
    Args:
        user_id: The user's ID
        filename: The filename
        
    Returns:
        Full path to the file
    """
    user_dir = get_user_upload_dir(user_id)
    return user_dir / filename
