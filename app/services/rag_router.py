"""RAG router with user isolation for authenticated queries."""

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.auth.dependencies import get_current_user, get_db_session
from app.db.models import User
from app.services.rag_isolated_service import user_isolated_rag_service


# Create router with prefix
router = APIRouter(prefix="/rag", tags=["rag"])


class RAGQueryRequest(BaseModel):
    """Request body for RAG query endpoint."""

    question: str = Field(..., min_length=1, description="The question to ask")
    k: Optional[int] = Field(None, description="Number of documents to retrieve")


class RAGQueryResponse(BaseModel):
    """Response body for RAG query endpoint."""

    answer: str
    sources: list[dict]
    namespace: str


class DocumentAddRequest(BaseModel):
    """Request to add a document to user's namespace."""

    content: str = Field(..., min_length=1, description="Text content to add")
    metadata: Optional[dict] = Field(None, description="Optional metadata")
    chunk_size: int = Field(1000, description="Chunk size for text splitting")
    chunk_overlap: int = Field(200, description="Chunk overlap")


class DocumentAddResponse(BaseModel):
    """Response after adding document to RAG."""

    message: str
    chunks_created: int
    vectors_stored: int
    namespace: str


class NamespaceStatsResponse(BaseModel):
    """Response with namespace statistics."""

    namespace: str
    vector_count: int
    dimension: Optional[int]


@router.post("/query", response_model=RAGQueryResponse)
async def query_rag(
    request: RAGQueryRequest,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Query the RAG system with user isolation.
    
    Retrieves documents from the user's namespace only.
    
    Args:
        request: RAGQueryRequest with question and optional k parameter
        
    Returns:
        RAGQueryResponse with answer and sources
    """
    from app.exceptions import (
        PineconeIndexEmptyError,
        OllamaServiceUnavailableError,
        EmbeddingError,
        RetrievalError,
        GenerationError,
    )

    try:
        result = user_isolated_rag_service.query(
            question=request.question,
            user_id=current_user.id,
            k=request.k
        )

        return RAGQueryResponse(
            answer=result.answer,
            sources=result.sources,
            namespace=f"user_{current_user.id}"
        )

    except PineconeIndexEmptyError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "INDEX_EMPTY",
                "message": str(e),
                "hint": "Please upload and process documents before querying."
            }
        )

    except OllamaServiceUnavailableError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": "OLLAMA_UNAVAILABLE",
                "message": str(e),
                "hint": "Ensure Ollama is running and accessible."
            }
        )

    except EmbeddingError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "EMBEDDING_ERROR",
                "message": str(e)
            }
        )

    except RetrievalError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "RETRIEVAL_ERROR",
                "message": str(e)
            }
        )

    except GenerationError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "GENERATION_ERROR",
                "message": str(e)
            }
        )


@router.post("/documents", response_model=DocumentAddResponse)
async def add_document(
    request: DocumentAddRequest,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Add a document to the user's RAG namespace.
    
    Text is split into chunks and stored in Pinecone under user_{user_id} namespace.
    
    Args:
        request: DocumentAddRequest with content and optional metadata
        
    Returns:
        DocumentAddResponse with processing details
    """
    from app.exceptions import EmbeddingError, GenerationError

    try:
        result = user_isolated_rag_service.add_document(
            user_id=current_user.id,
            content=request.content,
            metadata=request.metadata,
            chunk_size=request.chunk_size,
            chunk_overlap=request.chunk_overlap
        )

        return DocumentAddResponse(
            message="Document added successfully",
            chunks_created=result["chunks_created"],
            vectors_stored=result["vectors_stored"],
            namespace=result["namespace"]
        )

    except EmbeddingError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "EMBEDDING_ERROR",
                "message": str(e)
            }
        )

    except GenerationError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "GENERATION_ERROR",
                "message": str(e)
            }
        )


@router.get("/stats", response_model=NamespaceStatsResponse)
async def get_namespace_stats(
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Get statistics for the user's RAG namespace.
    
    Returns:
        NamespaceStatsResponse with vector count and dimension
    """
    stats = user_isolated_rag_service.get_namespace_stats(current_user.id)

    return NamespaceStatsResponse(
        namespace=stats["namespace"],
        vector_count=stats["vector_count"],
        dimension=stats.get("dimension")
    )


@router.delete("/documents", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user_documents(
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Delete all documents in the user's namespace.
    
    This permanently removes all vectors for the authenticated user.
    """
    user_isolated_rag_service.delete_user_namespace(current_user.id)
