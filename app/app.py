"""FastAPI application with RAG integration."""

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.config import settings
from app.exceptions import (
    PineconeIndexEmptyError,
    OllamaServiceUnavailableError,
    EmbeddingError,
    RetrievalError,
    GenerationError,
    RAGException,
)
from app.services import RAGService


app = FastAPI(
    title="RAG Python API",
    description="Retrieval-Augmented Generation API with FastAPI and Ollama",
    version="1.0.0"
)


class QueryRequest(BaseModel):
    """Request body for /query endpoint."""

    question: str = Field(..., min_length=1, description="The question to ask the RAG system")


class QueryResponse(BaseModel):
    """Response body for /query endpoint."""

    answer: str
    sources: list[dict]


# Initialize RAG service (lazy initialization on first query)
_rag_service: RAGService | None = None


def get_rag_service() -> RAGService:
    """Get or create the RAG service singleton."""
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service


@app.get("/")
def read_root():
    """Health check endpoint."""
    return {
        "message": "RAG Python API is running",
        "version": "1.0.0",
        "embedding_model": settings.embedding_model,
        "llm_model": settings.llm_model,
    }


@app.post("/query", response_model=QueryResponse)
def query_rag(request: QueryRequest):
    """
    Query the RAG system.
    
    Accepts a question, retrieves relevant documents from Pinecone,
    generates a response using the LLM, and returns the answer with sources.
    
    Args:
        request: QueryRequest with the question field.
        
    Returns:
        QueryResponse with answer and sources.
        
    Raises:
        HTTPException: For various RAG-related errors.
    """
    try:
        service = get_rag_service()
        result = service.query(request.question)
        
        return QueryResponse(
            answer=result.answer,
            sources=result.sources
        )
        
    except PineconeIndexEmptyError as e:
        raise HTTPException(
            status_code=404,
            detail={
                "error": "INDEX_EMPTY",
                "message": str(e),
                "hint": "Please index documents before querying the RAG system."
            }
        )
        
    except OllamaServiceUnavailableError as e:
        raise HTTPException(
            status_code=503,
            detail={
                "error": "OLLAMA_UNAVAILABLE",
                "message": str(e),
                "hint": "Ensure Ollama is running and accessible."
            }
        )
        
    except EmbeddingError as e:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "EMBEDDING_ERROR",
                "message": str(e)
            }
        )
        
    except RetrievalError as e:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "RETRIEVAL_ERROR",
                "message": str(e)
            }
        )
        
    except GenerationError as e:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "GENERATION_ERROR",
                "message": str(e)
            }
        )
        
    except RAGException as e:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "RAG_ERROR",
                "message": str(e)
            }
        )


# Exception handlers for custom exceptions
@app.exception_handler(PineconeIndexEmptyError)
async def pinecone_empty_handler(request, exc: PineconeIndexEmptyError):
    """Handle PineconeIndexEmptyError."""
    return JSONResponse(
        status_code=404,
        content={
            "error": "INDEX_EMPTY",
            "message": str(exc)
        }
    )


@app.exception_handler(OllamaServiceUnavailableError)
async def ollama_unavailable_handler(request, exc: OllamaServiceUnavailableError):
    """Handle OllamaServiceUnavailableError."""
    return JSONResponse(
        status_code=503,
        content={
            "error": "OLLAMA_UNAVAILABLE",
            "message": str(exc)
        }
    )


# Include authentication routes
from app.auth import auth_router
from app.db import init_db
from app.payments import payments_router
from app.services import rag_router
from app.storage import storage_router
from app.widget import widget_router

app.include_router(auth_router)
app.include_router(storage_router)
app.include_router(rag_router)
app.include_router(payments_router)
app.include_router(widget_router)


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    init_db()
