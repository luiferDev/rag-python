"""Pydantic schemas for storage endpoints."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    """Response after successful file upload."""
    
    id: int = Field(..., description="Document ID in database")
    filename: str = Field(..., description="Unique filename in storage")
    original_filename: str = Field(..., description="Original filename")
    file_path: str = Field(..., description="Full path to file")
    file_size: int = Field(..., description="File size in bytes")
    content_type: str = Field(..., description="File content type")
    pinecone_namespace: str = Field(..., description="Pinecone namespace for this document")
    message: str = Field(default="File uploaded successfully")
    created_at: datetime = Field(..., description="Upload timestamp")


class FileInfo(BaseModel):
    """File information response."""
    
    filename: str
    file_path: str
    file_size: int
    content_type: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class FileListResponse(BaseModel):
    """Response for listing user's files."""
    
    files: list[FileInfo]
    total: int


class DeleteResponse(BaseModel):
    """Response after file deletion."""
    
    message: str = Field(default="File deleted successfully")
    filename: str


class FileContentRequest(BaseModel):
    """Request to extract content from a file."""
    
    filename: str = Field(..., description="Filename to process")
    chunk_size: int = Field(default=1000, description="Chunk size for text splitting")
    chunk_overlap: int = Field(default=200, description="Chunk overlap")


class ProcessResponse(BaseModel):
    """Response after processing document to RAG."""
    
    message: str = Field(default="Document processed successfully")
    filename: str
    chunks_created: int = Field(..., description="Number of text chunks created")
    vectors_stored: int = Field(..., description="Number of vectors stored in Pinecone")
    namespace: str = Field(..., description="Pinecone namespace used")
