"""Storage router for file upload and management endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user, get_db_session
from app.db.models import Document, User
from app.storage.config import get_user_upload_dir
from app.storage.schemas import (
    DeleteResponse,
    FileContentRequest,
    FileInfo,
    FileListResponse,
    ProcessResponse,
    UploadResponse,
)
from app.storage.service import storage_service

# Create router with prefix
router = APIRouter(prefix="/storage", tags=["storage"])


@router.post("/upload", response_model=UploadResponse)
async def upload_file(
    current_user: Annotated[User, Depends(get_current_user)],
    file: UploadFile = File(...),
    db: Annotated[Session, Depends(get_db_session)] = None
):
    """
    Upload a file for the authenticated user.
    
    The file will be stored in uploads/{user_id}/ directory.
    
    Args:
        file: The file to upload
        
    Returns:
        UploadResponse with file details and database record ID
    """
    # Save file to storage
    file_info = await storage_service.save_file(
        user_id=current_user.id,
        file=file
    )
    
    # Create database record
    pinecone_namespace = f"user_{current_user.id}"
    
    document = Document(
        user_id=current_user.id,
        filename=file_info["filename"],
        original_filename=file_info["original_filename"],
        file_path=file_info["file_path"],
        file_size=file_info["file_size"],
        content_type=file_info["content_type"],
        pinecone_namespace=pinecone_namespace
    )
    
    db.add(document)
    db.commit()
    db.refresh(document)
    
    return UploadResponse(
        id=document.id,
        filename=document.filename,
        original_filename=document.original_filename,
        file_path=document.file_path,
        file_size=document.file_size,
        content_type=document.content_type,
        pinecone_namespace=document.pinecone_namespace,
        message="File uploaded successfully",
        created_at=document.created_at
    )


@router.get("/files", response_model=FileListResponse)
async def list_files(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db_session)]
):
    """
    List all files for the authenticated user.
    
    Returns:
        FileListResponse with list of files
    """
    # Get files from storage
    files = storage_service.list_files(current_user.id)
    
    # Get documents from database to link with Pinecone namespace
    documents = db.query(Document).filter(
        Document.user_id == current_user.id
    ).all()
    
    # Build response
    file_infos = []
    for doc in documents:
        file_infos.append(FileInfo(
            filename=doc.filename,
            file_path=doc.file_path,
            file_size=doc.file_size,
            content_type=doc.content_type,
            created_at=doc.created_at,
            updated_at=doc.updated_at
        ))
    
    return FileListResponse(
        files=file_infos,
        total=len(file_infos)
    )


@router.delete("/files/{filename}", response_model=DeleteResponse)
async def delete_file(
    filename: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db_session)]
):
    """
    Delete a file for the authenticated user.
    
    Args:
        filename: The filename to delete
        
    Returns:
        DeleteResponse with confirmation
    """
    # Find document in database
    document = db.query(Document).filter(
        Document.user_id == current_user.id,
        Document.filename == filename
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File not found: {filename}"
        )
    
    # Delete from storage
    storage_service.delete_file(current_user.id, filename)
    
    # Delete from database
    db.delete(document)
    db.commit()
    
    return DeleteResponse(
        message="File deleted successfully",
        filename=filename
    )


@router.get("/files/{filename}/info", response_model=FileInfo)
async def get_file_info(
    filename: str,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Get information about a specific file.
    
    Args:
        filename: The filename to get info for
        
    Returns:
        FileInfo with file details
    """
    file_info = storage_service.get_file_info(current_user.id, filename)
    
    return FileInfo(
        filename=filename,
        file_path=file_info["file_path"],
        file_size=file_info["file_size"],
        content_type=file_info.get("content_type"),
        created_at=file_info["created_at"],
        updated_at=file_info["updated_at"]
    )


@router.post("/files/{filename}/process", response_model=ProcessResponse)
async def process_file_to_rag(
    filename: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db_session)],
    request: FileContentRequest = FileContentRequest(filename="")
):
    """
    Process a file and add it to the RAG vector store.
    
    Extracts text from the file and creates embeddings in Pinecone
    under the user's namespace.
    
    Args:
        filename: The filename to process
        request: Request with processing options
        
    Returns:
        ProcessResponse with processing details
    """
    from app.services.rag_service import RAGService
    
    # Find document in database
    document = db.query(Document).filter(
        Document.user_id == current_user.id,
        Document.filename == filename
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File not found: {filename}"
        )
    
    # Read file content
    from pathlib import Path
    file_path = Path(document.file_path)
    
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found on disk"
        )
    
    # Extract text based on content type
    content = ""
    if document.content_type == "text/plain" or document.content_type == "text/markdown":
        content = file_path.read_text(encoding="utf-8")
    elif document.content_type == "application/json":
        import json
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        content = json.dumps(data, indent=2)
    else:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type for processing: {document.content_type}"
        )
    
    # Split into chunks
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=request.chunk_size,
        chunk_overlap=request.chunk_overlap,
        add_start_index=True
    )
    
    chunks = text_splitter.split_text(content)
    chunks_created = len(chunks)
    
    # Initialize RAG service and add to Pinecone
    rag_service = RAGService()
    namespace = f"user_{current_user.id}"
    
    try:
        # Get embeddings
        from langchain_ollama import OllamaEmbeddings
        from app.config import settings
        
        embeddings = OllamaEmbeddings(
            model=settings.embedding_model,
            base_url=settings.ollama_base_url
        )
        
        # Create embeddings and store in Pinecone
        import pinecone
        from pinecone import ServerlessSpec
        
        pc = pinecone.Pinecone(api_key=settings.pinecone_api_key)
        index = pc.Index(settings.pinecone_index_name)
        
        # Upsert vectors with user namespace
        vectors = []
        for i, chunk in enumerate(chunks):
            embedding = embeddings.embed_query(chunk)
            vectors.append({
                "id": f"{document.id}_chunk_{i}",
                "values": embedding,
                "metadata": {
                    "text": chunk,
                    "document_id": document.id,
                    "filename": document.filename,
                    "chunk_index": i
                }
            })
        
        index.upsert(
            vectors=vectors,
            namespace=namespace
        )
        
        vectors_stored = len(vectors)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process document: {str(e)}"
        )
    
    return ProcessResponse(
        message="Document processed successfully",
        filename=filename,
        chunks_created=chunks_created,
        vectors_stored=vectors_stored,
        namespace=namespace
    )
